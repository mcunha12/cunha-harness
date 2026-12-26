#!/usr/bin/env python3
"""Taste Vault pessoal compartilhado (~/.cunha-harness/taste-vault/) para a /produto (0 tokens).

Guarda componentes, layouts e referências já aprovados pelo usuário (estilo 21st.dev local),
permitindo consultar antes de buscar referências genéricas na web.

Uso:
  taste_vault.py save --name <slug> --tags <t1,t2> --source <arquivo> [--shot <png>] [--notes <texto>]
  taste_vault.py search <termo>
  taste_vault.py list
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import shutil
import sys

DEFAULT_VAULT = pathlib.Path(os.environ.get("TASTE_VAULT_DIR") or (pathlib.Path.home() / ".cunha-harness/taste-vault"))


def slugify(s: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "-", s.strip().lower()).strip("-")[:60] or "item"


def load_index(vault: pathlib.Path) -> list[dict]:
    idx = vault / "index.json"
    if not idx.is_file():
        return []
    try:
        return json.loads(idx.read_text(encoding="utf-8"))
    except Exception:
        return []


def save_index(vault: pathlib.Path, items: list[dict]):
    vault.mkdir(parents=True, exist_ok=True)
    idx = vault / "index.json"
    tmp = idx.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, idx)


def cmd_save(args, vault: pathlib.Path) -> int:
    src = pathlib.Path(os.path.expanduser(args.source))
    if not src.is_file():
        print(json.dumps({"error": f"arquivo fonte não encontrado: {src}"}, ensure_ascii=False), file=sys.stderr)
        return 1
    slug = slugify(args.name)
    item_dir = vault / "items" / slug
    item_dir.mkdir(parents=True, exist_ok=True)
    dst_src = item_dir / src.name
    shutil.copy2(src, dst_src)

    dst_shot = ""
    if args.shot:
        sp = pathlib.Path(os.path.expanduser(args.shot))
        if sp.is_file():
            dst_shot_path = item_dir / sp.name
            shutil.copy2(sp, dst_shot_path)
            dst_shot = str(dst_shot_path)

    tags = sorted({t.strip().lower() for t in (args.tags or "").split(",") if t.strip()})
    entry = {
        "name": slug,
        "tags": tags,
        "source": str(dst_src),
        "shot": dst_shot,
        "notes": (args.notes or "").strip(),
        "saved_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    items = [i for i in load_index(vault) if i.get("name") != slug] + [entry]
    save_index(vault, items)
    print(json.dumps(entry, ensure_ascii=False, indent=2))
    return 0


def cmd_search(query: str, vault: pathlib.Path) -> int:
    terms = [t.lower() for t in re.split(r"[\s,]+", query.strip()) if t]
    items = load_index(vault)
    matches = []
    for it in items:
        hay = " ".join([it.get("name", ""), " ".join(it.get("tags", [])), it.get("notes", "")]).lower()
        score = sum(1 for t in terms if t in hay)
        if score > 0:
            matches.append((score, it))
    matches.sort(key=lambda x: (-x[0], x[1].get("saved_at", "")), reverse=False)
    print(json.dumps([m[1] for m in matches], ensure_ascii=False, indent=2))
    return 0


def main():
    parser = argparse.ArgumentParser(description="Taste Vault pessoal da /produto")
    parser.add_argument("--vault", default=str(DEFAULT_VAULT))
    sub = parser.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("save")
    ps.add_argument("--name", required=True)
    ps.add_argument("--tags", default="")
    ps.add_argument("--source", required=True)
    ps.add_argument("--shot", default="")
    ps.add_argument("--notes", default="")

    pq = sub.add_parser("search")
    pq.add_argument("query")

    sub.add_parser("list")

    args = parser.parse_args()
    vault = pathlib.Path(os.path.expanduser(args.vault))
    if args.cmd == "save":
        return cmd_save(args, vault)
    if args.cmd == "search":
        return cmd_search(args.query, vault)
    print(json.dumps(load_index(vault), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
