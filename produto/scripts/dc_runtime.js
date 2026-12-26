/* dc_runtime.js — Runtime open-source (MIT) compatível com arquivos .dc.html da skill /produto.
 * Suporta <x-dc>, <helmet>, <sc-if>, <sc-for>, <dc-import>, interpolação {{a.b}}, DCLogic e Tweaks ao vivo.
 * Funciona tanto via fetch() (servidor local / QA Playwright) quanto via window.__DC_FILES__ (HTML standalone).
 */
(function () {
  "use strict";

  class DCLogic {
    constructor(props) {
      this.props = props || {};
    }
    renderVals() {
      return {};
    }
  }
  window.DCLogic = DCLogic;

  const fileCache = new Map();
  const parsedCache = new Map();
  const injectedHelmets = new Set();

  function lookup(ctx, expr) {
    const key = expr.trim();
    if (!key) return "";
    const parts = key.split(".");
    let cur = ctx;
    for (let i = 0; i < parts.length; i++) {
      if (cur == null) return "";
      cur = cur[parts[i]];
    }
    return cur == null ? "" : cur;
  }

  function interpolateString(str, ctx) {
    if (!str || str.indexOf("{{") === -1) return str;
    return str.replace(/\{\{([^}]+)\}\}/g, function (_, expr) {
      const v = lookup(ctx, expr);
      return v == null ? "" : String(v);
    });
  }

  function resolveValue(str, ctx) {
    if (!str || str.indexOf("{{") === -1) return str;
    const m = str.match(/^\s*\{\{([^}]+)\}\}\s*$/);
    if (m) return lookup(ctx, m[1]);
    return interpolateString(str, ctx);
  }

  function parseComponentHtml(html) {
    const parser = new DOMParser();
    const doc = parser.parseFromString(html, "text/html");
    const xdc = doc.querySelector("x-dc");
    const scriptEl = doc.querySelector('script[type="text/x-dc"], script[data-dc-script]');
    let defaultProps = {};
    if (scriptEl && scriptEl.getAttribute("data-props")) {
      try {
        const rawProps = JSON.parse(scriptEl.getAttribute("data-props"));
        for (const k of Object.keys(rawProps)) {
          if (k === "$preview") continue;
          const spec = rawProps[k];
          if (spec && typeof spec === "object" && "default" in spec) {
            defaultProps[k] = spec.default;
          } else {
            defaultProps[k] = spec;
          }
        }
      } catch (e) {
        console.warn("[dc_runtime] data-props inválido:", e);
      }
    }
    let LogicClass = DCLogic;
    if (scriptEl && scriptEl.textContent.trim()) {
      try {
        const factory = new Function("DCLogic", scriptEl.textContent + "\nreturn typeof Component !== 'undefined' ? Component : DCLogic;");
        LogicClass = factory(DCLogic) || DCLogic;
      } catch (e) {
        console.error("[dc_runtime] Erro ao compilar DCLogic:", e);
      }
    }
    const helmet = xdc ? xdc.querySelector("helmet") : null;
    const helmetHtml = helmet ? helmet.innerHTML : "";
    const templateNodes = [];
    if (xdc) {
      for (const child of Array.from(xdc.childNodes)) {
        if (child.nodeType === 1 && child.tagName.toLowerCase() === "helmet") continue;
        templateNodes.push(child.cloneNode(true));
      }
    }
    return { defaultProps, LogicClass, helmetHtml, templateNodes };
  }

  async function loadComponent(name) {
    const fname = name.endsWith(".dc.html") ? name : name + ".dc.html";
    if (parsedCache.has(fname)) return parsedCache.get(fname);
    let html = null;
    if (window.__DC_FILES__ && window.__DC_FILES__[fname]) {
      html = window.__DC_FILES__[fname];
    } else if (fileCache.has(fname)) {
      html = fileCache.get(fname);
    } else {
      const resp = await fetch("./" + fname, { cache: "no-store" });
      if (!resp.ok) throw new Error("Componente não encontrado: " + fname);
      html = await resp.text();
      fileCache.set(fname, html);
    }
    const parsed = parseComponentHtml(html);
    parsedCache.set(fname, parsed);
    return parsed;
  }

  function applyHelmet(helmetHtml) {
    if (!helmetHtml) return;
    const tmp = document.createElement("div");
    tmp.innerHTML = helmetHtml;
    for (const el of Array.from(tmp.children)) {
      const key = el.outerHTML.trim();
      if (injectedHelmets.has(key)) continue;
      injectedHelmets.add(key);
      document.head.appendChild(el.cloneNode(true));
    }
  }

  async function renderNodes(nodes, ctx) {
    const frag = document.createDocumentFragment();
    for (const node of nodes) {
      if (node.nodeType === 3) {
        frag.appendChild(document.createTextNode(interpolateString(node.textContent, ctx)));
        continue;
      }
      if (node.nodeType !== 1) continue;
      const tag = node.tagName.toLowerCase();

      if (tag === "sc-if") {
        const val = resolveValue(node.getAttribute("value") || "", ctx);
        const truthy = val && val !== "false" && val !== "0";
        if (truthy) {
          frag.appendChild(await renderNodes(Array.from(node.childNodes), ctx));
        }
        continue;
      }

      if (tag === "sc-for") {
        const list = resolveValue(node.getAttribute("list") || "", ctx);
        const asName = node.getAttribute("as") || "item";
        if (Array.isArray(list)) {
          for (let i = 0; i < list.length; i++) {
            const childCtx = Object.assign({}, ctx, { [asName]: list[i], $index: i });
            frag.appendChild(await renderNodes(Array.from(node.childNodes), childCtx));
          }
        }
        continue;
      }

      if (tag === "dc-import") {
        const compName = resolveValue(node.getAttribute("name") || "", ctx);
        const passProps = {};
        for (const attr of Array.from(node.attributes)) {
          if (attr.name === "name" || attr.name === "hint-size") continue;
          passProps[attr.name] = resolveValue(attr.value, ctx);
        }
        try {
          const parsed = await loadComponent(String(compName));
          applyHelmet(parsed.helmetHtml);
          const merged = Object.assign({}, parsed.defaultProps, passProps);
          const inst = new parsed.LogicClass(merged);
          const vals = Object.assign({}, merged, inst.renderVals() || {});
          frag.appendChild(await renderNodes(parsed.templateNodes, vals));
        } catch (err) {
          const box = document.createElement("div");
          box.style.cssText = "padding:8px;background:#fee2e2;color:#991b1b;font:12px monospace;border:1px solid #ef4444";
          box.textContent = "[dc-import erro] " + compName + ": " + err.message;
          frag.appendChild(box);
        }
        continue;
      }

      const el = document.createElement(tag);
      for (const attr of Array.from(node.attributes)) {
        if (attr.name.startsWith("hint-")) continue;
        const val = resolveValue(attr.value, ctx);
        if (val === false || val === null || val === undefined) continue;
        if (val === true) {
          el.setAttribute(attr.name, "");
        } else {
          el.setAttribute(attr.name, String(val));
        }
      }
      el.appendChild(await renderNodes(Array.from(node.childNodes), ctx));
      frag.appendChild(el);
    }
    return frag;
  }

  let rootParsed = null;
  let mountNode = null;

  async function renderRoot(overrideProps) {
    if (!rootParsed) {
      const xdc = document.querySelector("x-dc");
      const scriptEl = document.querySelector('script[type="text/x-dc"], script[data-dc-script]');
      if (!xdc) return;
      const html = "<!doctype html><html><body>" + xdc.outerHTML + (scriptEl ? scriptEl.outerHTML : "") + "</body></html>";
      rootParsed = parseComponentHtml(html);
      applyHelmet(rootParsed.helmetHtml);
      mountNode = document.createElement("div");
      mountNode.id = "dc-root";
      xdc.replaceWith(mountNode);
    }
    const urlProps = {};
    const params = new URLSearchParams(window.location.search);
    for (const [k, v] of params.entries()) {
      urlProps[k] = v;
    }
    const merged = Object.assign({}, rootParsed.defaultProps, urlProps, overrideProps || {});
    const inst = new rootParsed.LogicClass(merged);
    const vals = Object.assign({}, merged, inst.renderVals() || {});
    const rendered = await renderNodes(rootParsed.templateNodes, vals);
    mountNode.innerHTML = "";
    mountNode.appendChild(rendered);
  }

  window.__DC_RENDER__ = renderRoot;

  window.addEventListener("message", function (ev) {
    if (ev.data && ev.data.type === "dc-tweaks") {
      renderRoot(ev.data.props || {});
    }
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () { renderRoot(); });
  } else {
    renderRoot();
  }
})();
