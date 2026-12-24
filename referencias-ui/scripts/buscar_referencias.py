#!/usr/bin/env python3
"""Busca referências gratuitas de UI (apps grandes, Mobbin, Screenlane, Refero, busca de imagens).

Sem chave de API paga, sem login e sem contornar CAPTCHA. Usa curl (respeitando certificados
do sistema no macOS) para buscar imagens públicas e montar um dossiê em Markdown.

Uso:
  python3 buscar_referencias.py "lista de cursos" --plataforma mobile --apps "Duolingo,Linear,Airbnb" --out ./refs
"""
import argparse
import html
import json
import os
import re
import subprocess
import sys
import urllib.parse

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

DEFAULT_APPS = {
    "mobile": ["Airbnb", "Duolingo", "Uber", "Spotify", "Nubank"],
    "web": ["Linear", "Stripe", "Notion", "Vercel", "Airbnb"],
    "ambos": ["Linear", "Stripe", "Airbnb", "Duolingo", "Spotify"],
}

MIN_IMAGE_BYTES = 12_000


def _curl(url, timeout=10, binary=False):
    cmd = ["curl", "-sL", "--max-time", str(timeout), "-A", UA, url]
    res = subprocess.run(cmd, capture_output=True)
    if res.returncode != 0:
        return b"" if binary else ""
    return res.stdout if binary else res.stdout.decode("utf-8", "ignore")


def detectar_extensao(data):
    """Confere magic bytes reais de imagem para descartar HTML de erro ou bloqueio."""
    if not data or len(data) < MIN_IMAGE_BYTES:
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def slugify(text, max_len=40):
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return (s or "ref")[:max_len]


def montar_links_manuais(query, plataforma):
    q_enc = urllib.parse.quote(query)
    plat_termo = "mobile app" if plataforma == "mobile" else ("web app" if plataforma == "web" else "app")
    q_full = urllib.parse.quote(f"{query} {plat_termo} UI screen")
    mobbin_plat = "web" if plataforma == "web" else "mobile"
    return [
        ("Google Imagens", f"https://www.google.com/search?tbm=isch&q={q_full}"),
        ("Mobbin (explorar)", f"https://mobbin.com/explore/{mobbin_plat}/screens"),
        ("Mobbin via busca", f"https://www.google.com/search?tbm=isch&q={urllib.parse.quote(f'mobbin {query} {plat_termo} ui')}"),
        ("Screenlane", f"https://screenlane.com/?q={q_enc}"),
        ("Refero", f"https://refero.design/search?q={q_enc}"),
    ]


def montar_consultas(query, plataforma, apps):
    plat_termo = "mobile app" if plataforma == "mobile" else ("web app" if plataforma == "web" else "app")
    consultas = [
        ("mobbin", f"mobbin {query} {plat_termo} UI screen"),
        ("geral", f"{query} {plat_termo} UI design screen"),
    ]
    for app in apps:
        app = app.strip()
        if app:
            consultas.append((app, f"{app} {query} UI screen"))
    return consultas


def extrair_resultados_bing(html_text):
    """Extrai (url_imagem, titulo, url_pagina) da página pública de imagens do Bing."""
    resultados = []
    vistos = set()
    for match in re.finditer(r'class="iusc"[^>]*\bm="([^"]+)"', html_text):
        raw = html.unescape(match.group(1))
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        murl = obj.get("murl") or ""
        if not murl.startswith(("http://", "https://")) or murl in vistos:
            continue
        vistos.add(murl)
        resultados.append({
            "img_url": murl,
            "titulo": (obj.get("t") or "").strip(),
            "pagina": (obj.get("purl") or "").strip(),
        })
    return resultados


def buscar_imagens_bing(consulta, limite=4, fetcher=_curl):
    url = f"https://www.bing.com/images/search?q={urllib.parse.quote(consulta)}&form=HDRSC2"
    body = fetcher(url, timeout=10, binary=False)
    if not body:
        return []
    return extrair_resultados_bing(body)[:limite]


def baixar_referencias(candidatos, pasta_img, max_imgs=8, fetcher=_curl):
    os.makedirs(pasta_img, exist_ok=True)
    baixados = []
    vistos = set()
    for item in candidatos:
        if len(baixados) >= max_imgs:
            break
        url = item["img_url"]
        if url in vistos:
            continue
        vistos.add(url)
        data = fetcher(url, timeout=10, binary=True)
        ext = detectar_extensao(data)
        if not ext:
            continue
        idx = len(baixados) + 1
        nome = f"{idx:02d}-{slugify(item['origem'])}-{slugify(item['titulo'], 24)}.{ext}"
        caminho = os.path.join(pasta_img, nome)
        with open(caminho, "wb") as f:
            f.write(data)
        baixados.append({
            "arquivo": f"img/{nome}",
            "caminho_abs": os.path.abspath(caminho),
            "bytes": len(data),
            **item,
        })
    return baixados


def gerar_markdown(query, plataforma, apps, links_manuais, baixados, avisos):
    linhas = [
        f"# Referências de UI — {query}",
        "",
        f"- **Plataforma**: {plataforma}",
        f"- **Apps-alvo**: {', '.join(apps)}",
        f"- **Imagens baixadas**: {len(baixados)}",
        "",
        "## Links diretos de busca",
        "",
    ]
    for nome, url in links_manuais:
        linhas.append(f"- [{nome}]({url})")
    linhas.append("")
    if avisos:
        linhas.append("## Avisos da coleta")
        linhas.append("")
        for a in avisos:
            linhas.append(f"- {a}")
        linhas.append("")
    linhas.append("## Referências coletadas")
    linhas.append("")
    if baixados:
        linhas.append("| # | Origem | Arquivo local | Título | Fonte |")
        linhas.append("|---|---|---|---|---|")
        for i, b in enumerate(baixados, 1):
            titulo = (b["titulo"] or "Sem título").replace("|", "-")[:70]
            fonte = b["pagina"] or b["img_url"]
            linhas.append(f"| {i} | {b['origem']} | `{b['arquivo']}` | {titulo} | {fonte} |")
    else:
        linhas.append("Nenhuma imagem baixada automaticamente. Use os links diretos acima ou busca web.")
    linhas.extend([
        "",
        "## Análise das referências (preencher após abrir as imagens com Read)",
        "",
        "1. **Hierarquia e primeiro olhar**: <o que chama atenção em 1 segundo; onde fica a ação principal>",
        "2. **Volume de texto**: <o que os apps grandes deixam sem explicação porque o layout já comunica>",
        "3. **Uso de badges**: <onde usam badge — só exceções — e onde usam texto comum>",
        "4. **Imagens e layout shift**: <como reservam proporção/espaço para mídia>",
        "5. **O que adotar**:",
        "   - <decisão concreta 1>",
        "   - <decisão concreta 2>",
        "6. **O que evitar**:",
        "   - <armadilha 1>",
        "",
    ])
    return "\n".join(linhas)


def executar(query, plataforma="ambos", apps=None, out_dir=".", max_imgs=8, sem_download=False, fetcher=_curl):
    apps_lista = [a.strip() for a in apps if a.strip()] if apps else list(DEFAULT_APPS.get(plataforma, DEFAULT_APPS["ambos"]))
    os.makedirs(out_dir, exist_ok=True)
    links = montar_links_manuais(query, plataforma)
    consultas = montar_consultas(query, plataforma, apps_lista)
    candidatos = []
    avisos = []
    por_consulta = max(2, (max_imgs * 2) // max(1, len(consultas)))
    for origem, c in consultas:
        hits = buscar_imagens_bing(c, limite=por_consulta, fetcher=fetcher)
        if not hits:
            avisos.append(f"Sem resultados automáticos para '{origem}' ({c}).")
            continue
        for h in hits:
            candidatos.append({"origem": origem, **h})
    baixados = [] if sem_download else baixar_referencias(candidatos, os.path.join(out_dir, "img"), max_imgs=max_imgs, fetcher=fetcher)
    md_path = os.path.join(out_dir, "referencias-ui.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(gerar_markdown(query, plataforma, apps_lista, links, baixados, avisos))
    return {
        "query": query,
        "plataforma": plataforma,
        "apps": apps_lista,
        "candidatos": len(candidatos),
        "baixadas": len(baixados),
        "markdown": os.path.abspath(md_path),
        "imagens": [b["caminho_abs"] for b in baixados],
        "avisos": avisos,
    }


def main(argv=None):
    p = argparse.ArgumentParser(description="Busca referências gratuitas de UI na internet.")
    p.add_argument("query", help="Nome da tela, padrão ou fluxo (ex.: 'onboarding cadastro', 'lista de cursos')")
    p.add_argument("--plataforma", choices=["mobile", "web", "ambos"], default="ambos")
    p.add_argument("--apps", default="", help="Apps grandes ou concorrentes separados por vírgula")
    p.add_argument("--out", default="./referencias", help="Pasta de saída para imagens e referencias-ui.md")
    p.add_argument("--max", type=int, default=8, dest="max_imgs", help="Máximo de imagens a baixar (padrão: 8)")
    p.add_argument("--sem-download", action="store_true", help="Gera só os links e o roteiro sem baixar imagens")
    args = p.parse_args(argv)
    apps = [a for a in args.apps.split(",") if a.strip()] if args.apps else None
    res = executar(
        args.query,
        plataforma=args.plataforma,
        apps=apps,
        out_dir=args.out,
        max_imgs=args.max_imgs,
        sem_download=args.sem_download,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
