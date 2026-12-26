#!/usr/bin/env python3
"""Empacota um projeto canvas/ da /produto no Design Canvas Viewer 1:1.

Modos:
  export_viewer.py standalone <canvas_root> <saida.html>   # gera 1 arquivo HTML autocontido
  export_viewer.py site <canvas_root> <pasta_site>         # monta pasta servida pelo servir.py (com index.html + support.js)
"""
import argparse
import json
import pathlib
import shutil
import sys

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
VIEWER_HTML = SCRIPT_DIR / "viewer.html"
DC_RUNTIME = SCRIPT_DIR / "dc_runtime.js"


def safe_json_for_script(obj) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def cmd_standalone(canvas_root: pathlib.Path, out_file: pathlib.Path) -> int:
    proj = canvas_root / "project"
    canvas_json = proj / "canvas.json"
    if not canvas_json.exists():
        print(f"canvas.json não encontrado em {proj}", file=sys.stderr)
        return 1

    canvas = json.loads(canvas_json.read_text(encoding="utf-8"))
    files = {}
    for p in sorted(proj.glob("*.dc.html")):
        files[p.name] = p.read_text(encoding="utf-8")

    comments_path = canvas_root / "comments.json"
    comments = json.loads(comments_path.read_text(encoding="utf-8")) if comments_path.exists() else []

    fluxos_path = canvas_root / "fluxos.json"
    fluxos = json.loads(fluxos_path.read_text(encoding="utf-8")) if fluxos_path.exists() else None

    runtime_src = DC_RUNTIME.read_text(encoding="utf-8")
    viewer = VIEWER_HTML.read_text(encoding="utf-8")

    bootstrap = (
        "<script>\n"
        f"window.__DC_CANVAS__ = {safe_json_for_script(canvas)};\n"
        f"window.__DC_FILES__ = {safe_json_for_script(files)};\n"
        f"window.__DC_RUNTIME_SRC__ = {safe_json_for_script(runtime_src)};\n"
        f"window.__DC_COMMENTS__ = {safe_json_for_script(comments)};\n"
        f"window.__DC_FLUXOS__ = {safe_json_for_script(fluxos)};\n"
        "</script>\n"
    )
    out_html = viewer.replace("<script>\n(function () {", bootstrap + "<script>\n(function () {", 1)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(out_html, encoding="utf-8")
    print(json.dumps({
        "mode": "standalone",
        "output": str(out_file),
        "pages": len(canvas.get("pages", [])),
        "boards": len(canvas.get("boards", {})),
        "files": len(files),
        "bytes": out_file.stat().st_size,
    }, ensure_ascii=False))
    return 0


def cmd_site(canvas_root: pathlib.Path, site_dir: pathlib.Path) -> int:
    proj = canvas_root / "project"
    if not (proj / "canvas.json").exists():
        print(f"canvas.json não encontrado em {proj}", file=sys.stderr)
        return 1
    site_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for p in proj.glob("*.dc.html"):
        shutil.copy2(p, site_dir / p.name)
        count += 1
    shutil.copy2(proj / "canvas.json", site_dir / "canvas.json")
    shutil.copy2(DC_RUNTIME, site_dir / "support.js")
    shutil.copy2(VIEWER_HTML, site_dir / "index.html")
    comments_path = canvas_root / "comments.json"
    if comments_path.exists():
        shutil.copy2(comments_path, site_dir / "comments.json")
    fluxos_path = canvas_root / "fluxos.json"
    if fluxos_path.exists():
        shutil.copy2(fluxos_path, site_dir / "fluxos.json")
    print(json.dumps({"mode": "site", "site": str(site_dir), "pranchas": count}, ensure_ascii=False))
    return 0


def main():
    parser = argparse.ArgumentParser(description="Exporta telas da /produto para o Design Canvas Viewer 1:1")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("standalone")
    p1.add_argument("canvas_root")
    p1.add_argument("out_html")
    p2 = sub.add_parser("site")
    p2.add_argument("canvas_root")
    p2.add_argument("site_dir")
    args = parser.parse_args()
    if args.cmd == "standalone":
        return cmd_standalone(pathlib.Path(args.canvas_root), pathlib.Path(args.out_html))
    return cmd_site(pathlib.Path(args.canvas_root), pathlib.Path(args.site_dir))


if __name__ == "__main__":
    sys.exit(main())
