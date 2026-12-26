#!/usr/bin/env python3
"""Validador estático de SEO e GEO (Generative Engine Optimization) para páginas públicas (0 tokens).

Uso:
  geo_seo_check.py <arquivo.html | pasta_site>
Sai 0 se todos os checks críticos passarem; sai 1 se houver falha crítica.
"""
import json
import pathlib
import re
import sys


def check_html(html_text: str, site_dir: pathlib.Path | None) -> dict:
    checks = []

    def add(name: str, ok: bool, detail: str, required: bool = True):
        checks.append({"check": name, "ok": ok, "required": required, "detail": detail})

    title = re.findall(r"<title[^>]*>(.*?)</title>", html_text, re.I | re.S)
    title_txt = title[0].strip() if title else ""
    add("title", 10 <= len(title_txt) <= 70, f"len={len(title_txt)} ('{title_txt[:60]}')")

    desc = re.findall(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)["\']', html_text, re.I)
    if not desc:
        desc = re.findall(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+name=["\']description["\']', html_text, re.I)
    desc_txt = desc[0].strip() if desc else ""
    add("meta_description", 50 <= len(desc_txt) <= 170, f"len={len(desc_txt)}")

    h1s = re.findall(r"<h1\b[^>]*>(.*?)</h1>", html_text, re.I | re.S)
    add("single_h1", len(h1s) == 1, f"encontrados={len(h1s)}")

    og_title = bool(re.search(r'property=["\']og:title["\']', html_text, re.I))
    og_desc = bool(re.search(r'property=["\']og:description["\']', html_text, re.I))
    add("og_tags", og_title and og_desc, f"og:title={og_title}, og:description={og_desc}")

    canonical = bool(re.search(r'<link[^>]+rel=["\']canonical["\']', html_text, re.I))
    add("canonical", canonical, f"present={canonical}", required=False)

    json_ld = bool(re.search(r'<script[^>]+type=["\']application/ld\+json["\']', html_text, re.I))
    add("geo_json_ld", json_ld, f"present={json_ld}")

    imgs = re.findall(r"<img\b[^>]*>", html_text, re.I)
    no_alt = [i for i in imgs if not re.search(r"\balt=", i, re.I)]
    add("imgs_alt", len(no_alt) == 0, f"total_imgs={len(imgs)}, sem_alt={len(no_alt)}")

    if site_dir is not None:
        llms = (site_dir / "llms.txt").is_file()
        add("geo_llms_txt", llms, f"present={llms}")

    failed_req = [c for c in checks if c["required"] and not c["ok"]]
    score = round(100 * sum(1 for c in checks if c["ok"]) / max(1, len(checks)))
    return {
        "ok": len(failed_req) == 0,
        "score": score,
        "failed_required": [c["check"] for c in failed_req],
        "checks": checks,
    }


def main():
    if len(sys.argv) < 2:
        print("uso: geo_seo_check.py <arquivo.html | pasta_site>", file=sys.stderr)
        return 2
    target = pathlib.Path(sys.argv[1])
    if target.is_dir():
        html_file = target / "index.html"
        site_dir = target
    else:
        html_file = target
        site_dir = None
    if not html_file.is_file():
        print(json.dumps({"error": f"HTML não encontrado: {html_file}"}, ensure_ascii=False), file=sys.stderr)
        return 2
    res = check_html(html_file.read_text(encoding="utf-8", errors="ignore"), site_dir)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
