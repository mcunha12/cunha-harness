#!/usr/bin/env python3
"""Grava vídeo demo (.webm) automático percorrendo os fluxos do Viewer 1:1 via Playwright (0 tokens).

Uso:
  record_demo.py --url <http://produto-qa-slug.localhost> --out <pasta_video> [--delay-ms 1800] [--flow 0]
"""
import argparse
import json
import pathlib
import sys


def main():
    parser = argparse.ArgumentParser(description="Grava vídeo demo automático dos fluxos no Viewer 1:1")
    parser.add_argument("--url", required=True, help="URL do Viewer 1:1 servido pelo servir.py")
    parser.add_argument("--out", required=True, help="Pasta de saída do vídeo .webm")
    parser.add_argument("--delay-ms", type=int, default=1800, help="Tempo em ms por passo")
    parser.add_argument("--flow", type=int, default=0, help="Índice do fluxo no Modo Protótipo (padrão: 0)")
    args = parser.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:
        print(json.dumps({"error": f"Playwright indisponível: {exc}"}, ensure_ascii=False), file=sys.stderr)
        return 1

    out_dir = pathlib.Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 800}, record_video_dir=str(out_dir), record_video_size={"width": 1280, "height": 800})
        page = context.new_page()
        page.goto(args.url, wait_until="networkidle")
        page.wait_for_timeout(800)

        # Abre o Modo Protótipo (tecla T) e percorre todos os passos do fluxo escolhido
        page.click("#btnPrototype")
        page.wait_for_timeout(600)
        if args.flow > 0:
            page.select_option("#protoFlowSelect", str(args.flow))
            page.wait_for_timeout(400)

        counter = page.locator("#protoCounter").inner_text()
        total = int(counter.split("/")[-1].strip()) if "/" in counter else 1
        for i in range(total):
            page.wait_for_timeout(args.delay_ms)
            if i < total - 1:
                page.click("#protoNext")
        page.wait_for_timeout(600)

        video_path = page.video.path() if page.video else ""
        context.close()
        browser.close()

    print(json.dumps({"ok": True, "steps": total, "video": video_path}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
