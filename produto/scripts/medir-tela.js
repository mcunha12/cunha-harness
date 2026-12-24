// Mede texto cortado, fonte < 11px, alvo < 44px (só celular), contraste < 4,5:1 e imagem sem espaço reservado em cada tela de uma prancha.
(celular) => {
  const LIM = 12;
  const raiz = [...document.body.querySelectorAll("div")].find(d => getComputedStyle(d).display === "grid");
  const telas = raiz
    ? [...raiz.children].map(c => ({ passo: (c.children[0]?.innerText || "").split("\n").slice(0, 2).join(" "), el: c.children[1] })).filter(t => t.el)
    : [{ passo: "componente", el: document.body }];
  const visivel = e => { const s = getComputedStyle(e), r = e.getBoundingClientRect(); return s.display !== "none" && s.visibility !== "hidden" && +s.opacity > 0 && r.width > 1 && r.height > 1 && s.clip === "auto" && s.clipPath === "none"; };
  const proprioTexto = e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
  const rgba = c => { const m = c.match(/[\d.]+/g) || [0, 0, 0, 0]; return [+m[0], +m[1], +m[2], m[3] === undefined ? 1 : +m[3]]; };
  const lum = ([r, g, b]) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const fundo = e => {
    const camadas = [];
    for (let a = e; a && a !== document.documentElement; a = a.parentElement) {
      const s = getComputedStyle(a);
      if (s.backgroundImage !== "none") return null;
      const c = rgba(s.backgroundColor);
      if (c[3] > 0) { camadas.push(c); if (c[3] >= 1) break; }
    }
    let cor = [255, 255, 255];
    for (const [r, g, b, al] of camadas.reverse()) cor = [r * al + cor[0] * (1 - al), g * al + cor[1] * (1 - al), b * al + cor[2] * (1 - al)];
    return cor;
  };
  const rolaX = (e, ate) => { for (let a = e.parentElement; a && a !== ate; a = a.parentElement) if (/auto|scroll/.test(getComputedStyle(a).overflowX)) return true; return false; };
  const amostra = e => (e.innerText || e.value || e.getAttribute("aria-label") || e.tagName).trim().replace(/\s+/g, " ").slice(0, 50);
  const achados = { cortado: [], fonte: [], alvo: [], contraste: [], imagem_sem_reserva: [] };
  const add = (tipo, item) => { if (achados[tipo].length < LIM) achados[tipo].push(item); };
  for (const { passo, el } of telas) {
    const caixa = el.getBoundingClientRect();
    for (const e of el.querySelectorAll("*")) {
      if (!visivel(e)) continue;
      const r = e.getBoundingClientRect();
      if (r.bottom <= caixa.top || r.top >= caixa.bottom || r.right <= caixa.left || r.left >= caixa.right) continue;
      const s = getComputedStyle(e);
      if (proprioTexto(e) && !/icon|symbol/i.test(s.fontFamily)) {
        const reticencias = [e, e.parentElement].some(a => a && (getComputedStyle(a).textOverflow === "ellipsis" || getComputedStyle(a).webkitLineClamp !== "none"));
        const estoura = (e.scrollWidth > e.clientWidth + 1 && /hidden|clip/.test(s.overflowX)) || (e.scrollHeight > e.clientHeight + 1 && s.overflowY === "hidden");
        if (!reticencias && (estoura || ((r.left < caixa.left - 1 || r.right > caixa.right + 1) && !rolaX(e, el)))) add("cortado", { passo, texto: amostra(e) });
        const px = parseFloat(s.fontSize);
        if (px < 11) add("fonte", { passo, texto: amostra(e), px });
        const bg = fundo(e);
        if (bg) {
          const fg = rgba(s.color), cor = [0, 1, 2].map(i => fg[i] * fg[3] + bg[i] * (1 - fg[3]));
          const [l1, l2] = [lum(cor), lum(bg)].sort((a, b) => b - a), razao = (l1 + 0.05) / (l2 + 0.05);
          const minimo = px >= 24 || (px >= 18.66 && +s.fontWeight >= 700) ? 3 : 4.5;
          if (razao < minimo) add("contraste", { passo, texto: amostra(e), razao: +razao.toFixed(2), minimo });
        }
      }
      if (celular && e.matches("a,button,input:not([type=hidden]),select,textarea,[role=button],[role=tab],[role=checkbox],[role=radio],[role=switch],[role=link],[role=menuitem]") && (r.width < 44 || r.height < 44))
        add("alvo", { passo, texto: amostra(e), px: [Math.round(r.width), Math.round(r.height)] });
      if (e.tagName === "IMG") {
        const temAttrs = e.hasAttribute("width") && e.hasAttribute("height");
        const temAspect = s.aspectRatio && s.aspectRatio !== "auto";
        const temInline = e.style.width && e.style.height;
        if (!temAttrs && !temAspect && !temInline) add("imagem_sem_reserva", { passo, texto: e.getAttribute("alt") || e.getAttribute("src") || "img" });
      }
    }
  }
  return achados;
}
