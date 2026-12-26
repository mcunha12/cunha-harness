#!/usr/bin/env python3
"""Gerador reutilizável de relatório HTML qualitativo a partir de JSON/JSONL/CSV (0 tokens).

Ideal para inspecionar eventos de atrito, dismiss, mensagens editadas, feedbacks e pesquisas:
- Agrupa em abas (--tab-field, ex.: tipo/action)
- Ordena sempre do mais recente para o mais antigo com badge "hoje" / "há X dias"
- Busca em texto livre + filtro por razão (--reason-field)
- Mostra comparação lado a lado (gerada × enviada) e contexto anterior quando presentes

Uso:
  qual_report.py <entrada.jsonl|json|csv> <saida.html> [--title "Relatório"] \
    [--tab-field tipo] [--reason-field razao] [--date-field created_at]
"""
import argparse
import csv
import datetime
import html
import json
import pathlib
import sys


def load_rows(path: pathlib.Path) -> list[dict]:
    ext = path.suffix.lower()
    raw = path.read_text(encoding="utf-8", errors="ignore")
    if ext == ".csv":
        return list(csv.DictReader(raw.splitlines()))
    if ext == ".jsonl":
        out = []
        for line in raw.splitlines():
            s = line.strip()
            if s:
                out.append(json.loads(s))
        return out
    data = json.loads(raw)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in ("items", "rows", "data", "results"):
            if isinstance(data.get(k), list):
                return data[k]
        return [data]
    return []


def parse_date(val) -> datetime.datetime | None:
    if not val:
        return None
    s = str(val).strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.datetime.strptime(s, fmt)
            return dt if dt.tzinfo else dt.replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            continue
    try:
        dt = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None


def days_ago_label(dt: datetime.datetime | None, now: datetime.datetime) -> str:
    if not dt:
        return "sem data"
    days = max(0, (now - dt).days)
    if days == 0:
        return "hoje"
    if days == 1:
        return "há 1 dia"
    return f"há {days} dias"


def build_html(rows: list[dict], title: str, tab_field: str, reason_field: str, date_field: str) -> str:
    now = datetime.datetime.now(datetime.timezone.utc)
    enriched = []
    for r in rows:
        dt = parse_date(r.get(date_field) or r.get("timestamp") or r.get("date"))
        enriched.append({
            "ts": dt.timestamp() if dt else 0,
            "date_iso": dt.strftime("%Y-%m-%d %H:%M") if dt else "",
            "days_label": days_ago_label(dt, now),
            "tab": str(r.get(tab_field) or "Geral"),
            "reason": str(r.get(reason_field) or ""),
            "row": r,
        })
    enriched.sort(key=lambda x: x["ts"], reverse=True)
    payload = json.dumps(enriched, ensure_ascii=False).replace("</", "<\\/")
    safe_title = html.escape(title)

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{safe_title}</title>
<style>
  :root {{ --bg:#f8fafc; --surface:#fff; --border:#e2e8f0; --text:#0f172a; --muted:#64748b; --accent:#0f766e; --accent-soft:#ccfbf1; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Inter",sans-serif; background:var(--bg); color:var(--text); }}
  header {{ position:sticky; top:0; z-index:10; background:var(--surface); border-bottom:1px solid var(--border); padding:14px 20px; display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px; }}
  h1 {{ margin:0; font-size:16px; }}
  .controls {{ display:flex; flex-wrap:wrap; gap:8px; align-items:center; }}
  input, select {{ height:34px; padding:0 10px; border:1px solid var(--border); border-radius:8px; background:var(--surface); color:var(--text); font-size:13px; }}
  .tabs {{ display:flex; gap:6px; padding:12px 20px 0; flex-wrap:wrap; }}
  .tab {{ padding:7px 12px; border-radius:8px; border:1px solid var(--border); background:var(--surface); cursor:pointer; font-size:13px; font-weight:500; }}
  .tab.active {{ background:var(--accent-soft); border-color:var(--accent); color:var(--accent); font-weight:600; }}
  main {{ max-width:1100px; margin:0 auto; padding:16px 20px 48px; display:flex; flex-direction:column; gap:12px; }}
  .card {{ background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:14px; display:flex; flex-direction:column; gap:10px; }}
  .card-head {{ display:flex; flex-wrap:wrap; justify-content:space-between; gap:8px; font-size:12px; color:var(--muted); }}
  .pill {{ padding:2px 8px; border-radius:999px; background:#f1f5f9; color:#334155; font-weight:600; font-size:11px; }}
  .diff-grid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:10px; }}
  .box {{ background:#f8fafc; border:1px solid var(--border); border-radius:8px; padding:10px; font-size:13px; line-height:1.45; white-space:pre-wrap; }}
  .box-label {{ font-size:11px; font-weight:700; color:var(--muted); text-transform:uppercase; margin-bottom:4px; }}
  .kv {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:8px; font-size:12px; }}
</style>
</head>
<body>
<header>
  <div><h1>{safe_title}</h1><div id="stats" style="font-size:12px;color:var(--muted)"></div></div>
  <div class="controls">
    <input id="q" placeholder="Buscar texto..." />
    <select id="reasonFilter"><option value="">Todas as razões</option></select>
  </div>
</header>
<div class="tabs" id="tabs"></div>
<main id="list"></main>
<script>
const DATA = {payload};
let activeTab = "";
const tabCounts = {{}};
const reasons = new Set();
DATA.forEach(d => {{ tabCounts[d.tab] = (tabCounts[d.tab] || 0) + 1; if (d.reason) reasons.add(d.reason); }});
const tabNames = Object.keys(tabCounts);
activeTab = tabNames[0] || "";
const rf = document.getElementById("reasonFilter");
[...reasons].sort().forEach(r => {{ const o = document.createElement("option"); o.value = r; o.textContent = r; rf.appendChild(o); }});

function esc(s) {{ return String(s == null ? "" : s).replace(/[&<>"]/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;"}}[c])); }}

function renderTabs() {{
  const host = document.getElementById("tabs");
  host.innerHTML = "";
  tabNames.forEach(name => {{
    const b = document.createElement("button");
    b.className = "tab" + (name === activeTab ? " active" : "");
    b.textContent = `${{name}} (${{tabCounts[name]}})`;
    b.onclick = () => {{ activeTab = name; renderTabs(); renderList(); }};
    host.appendChild(b);
  }});
}}

function renderList() {{
  const q = document.getElementById("q").value.toLowerCase();
  const reason = rf.value;
  const filtered = DATA.filter(d => (!activeTab || d.tab === activeTab) && (!reason || d.reason === reason) && (!q || JSON.stringify(d.row).toLowerCase().includes(q)));
  document.getElementById("stats").textContent = `${{filtered.length}} itens exibidos · ${{DATA.length}} no total (mais recente → mais antigo)`;
  const host = document.getElementById("list");
  host.innerHTML = filtered.slice(0, 300).map(d => {{
    const r = d.row;
    const gen = r.gerada || r.mensagem_gerada || r.generated || "";
    const sent = r.enviada || r.mensagem_enviada || r.sent || "";
    const ctx = r.contexto || r.anteriores || r.previous_messages || "";
    let body = "";
    if (ctx) body += `<div class="box"><div class="box-label">Contexto anterior</div>${{esc(typeof ctx === "string" ? ctx : JSON.stringify(ctx, null, 2))}}</div>`;
    if (gen || sent) {{
      body += `<div class="diff-grid">${{gen ? `<div class="box"><div class="box-label">Gerada</div>${{esc(gen)}}</div>` : ""}}${{sent ? `<div class="box"><div class="box-label">Enviada</div>${{esc(sent)}}</div>` : ""}}</div>`;
    }} else {{
      const entries = Object.entries(r).map(([k, v]) => `<div><b>${{esc(k)}}:</b> ${{esc(typeof v === "string" ? v : JSON.stringify(v))}}</div>`).join("");
      body += `<div class="kv">${{entries}}</div>`;
    }}
    return `<article class="card"><div class="card-head"><div><span class="pill">${{esc(d.days_label)}}</span> ${{d.reason ? `<span class="pill">${{esc(d.reason)}}</span>` : ""}}</div><div>${{esc(d.date_iso)}}</div></div>${{body}}</article>`;
  }}).join("") || `<p style="color:var(--muted)">Nenhum item encontrado.</p>`;
}}

document.getElementById("q").oninput = renderList;
rf.onchange = renderList;
renderTabs();
renderList();
</script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Gera relatório HTML qualitativo ordenável e filtrável (0 tokens)")
    parser.add_argument("input_file")
    parser.add_argument("output_html")
    parser.add_argument("--title", default="Relatório Qualitativo")
    parser.add_argument("--tab-field", default="tipo")
    parser.add_argument("--reason-field", default="razao")
    parser.add_argument("--date-field", default="created_at")
    args = parser.parse_args()

    rows = load_rows(pathlib.Path(args.input_file))
    out = pathlib.Path(args.output_html)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_html(rows, args.title, args.tab_field, args.reason_field, args.date_field), encoding="utf-8")
    print(json.dumps({"output": str(out), "rows": len(rows)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
