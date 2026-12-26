#!/usr/bin/env python3
"""Fila persistente em Markdown para prompts da /dev quando não há recurso para novo worker.

Cada item vira um arquivo .md em <queue_dir>/<YYYYMMDD-HHMMSS>-<slug>.md com frontmatter YAML simples.
Comandos:
  enqueue --slug <slug> --topic <titulo> --prompt <texto> [--context <texto>] [--repo <repo>]
  list [--status queued|running|done|cancelled]
  next
  claim <id>
  complete <id> [--note <texto>]
  cancel <id>
  ready-for-next [--recurso <path>]
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys

DEFAULT_QUEUE_DIR = pathlib.Path(os.environ.get("DEV_QUEUE_DIR") or (pathlib.Path.home() / ".claude/dev/queue"))
DEFAULT_RECURSO = pathlib.Path(os.environ.get("DEV_RECURSO_SCRIPT") or (pathlib.Path.home() / ".claude/recurso/recurso.py"))


def now_utc() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return s[:48] or "tarefa"


def parse_md(path: pathlib.Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    meta = {}
    body = raw
    if raw.startswith("---\n"):
        end = raw.find("\n---\n", 4)
        if end != -1:
            fm = raw[4:end]
            body = raw[end + 5:]
            for line in fm.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip().strip('"')
    meta["path"] = str(path)
    meta["body"] = body.strip()
    return meta


def render_md(meta: dict, body: str) -> str:
    keys = ["id", "slug", "topic", "status", "repo", "created_at", "started_at", "finished_at", "note"]
    lines = ["---"]
    for k in keys:
        if meta.get(k):
            val = str(meta[k]).replace("\n", " ").replace('"', '\\"')
            lines.append(f'{k}: "{val}"')
    lines.append("---")
    lines.append("")
    lines.append(body.strip())
    lines.append("")
    return "\n".join(lines)


def write_atomic(path: pathlib.Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".tmp.{os.getpid()}")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, path)


def load_all(qdir: pathlib.Path) -> list[dict]:
    if not qdir.exists():
        return []
    items = []
    for p in sorted(qdir.glob("*.md")):
        items.append(parse_md(p))
    return items


def find_by_id(qdir: pathlib.Path, item_id: str) -> tuple[pathlib.Path, dict] | tuple[None, None]:
    for p in sorted(qdir.glob("*.md")):
        meta = parse_md(p)
        if meta.get("id") == item_id or p.stem == item_id or meta.get("slug") == item_id:
            return p, meta
    return None, None


def cmd_enqueue(args, qdir: pathlib.Path) -> int:
    slug = slugify(args.slug or args.topic)
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")
    item_id = f"{ts}-{slug}"
    path = qdir / f"{item_id}.md"
    n = 1
    while path.exists():
        item_id = f"{ts}-{slug}-{n}"
        path = qdir / f"{item_id}.md"
        n += 1

    meta = {
        "id": item_id,
        "slug": slug,
        "topic": args.topic or slug,
        "status": "queued",
        "repo": args.repo or "",
        "created_at": now_utc(),
    }
    sections = [f"# {meta['topic']}", "", "## Prompt do usuário", "", args.prompt.strip()]
    if args.context:
        sections += ["", "## Contexto mínimo", "", args.context.strip()]
    write_atomic(path, render_md(meta, "\n".join(sections)))
    print(json.dumps({"id": item_id, "slug": slug, "status": "queued", "path": str(path)}, ensure_ascii=False))
    return 0


def cmd_list(args, qdir: pathlib.Path) -> int:
    items = load_all(qdir)
    if args.status:
        items = [i for i in items if i.get("status") == args.status]
    out = [{k: v for k, v in i.items() if k != "body"} for i in items]
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def cmd_next(qdir: pathlib.Path) -> int:
    for item in load_all(qdir):
        if item.get("status") == "queued":
            print(json.dumps(item, ensure_ascii=False))
            return 0
    print(json.dumps({"queued": None}, ensure_ascii=False))
    return 1


def cmd_transition(qdir: pathlib.Path, item_id: str, new_status: str, note: str = "") -> int:
    path, meta = find_by_id(qdir, item_id)
    if not path or not meta:
        print(json.dumps({"error": f"item não encontrado: {item_id}"}, ensure_ascii=False), file=sys.stderr)
        return 1
    body = meta.pop("body", "")
    meta.pop("path", None)
    meta["status"] = new_status
    if new_status == "running":
        meta["started_at"] = now_utc()
    elif new_status in ("done", "cancelled"):
        meta["finished_at"] = now_utc()
    if note:
        meta["note"] = note
    write_atomic(path, render_md(meta, body))
    print(json.dumps({"id": meta["id"], "status": new_status, "path": str(path)}, ensure_ascii=False))
    return 0


def cmd_ready_for_next(args, qdir: pathlib.Path) -> int:
    queued = [i for i in load_all(qdir) if i.get("status") == "queued"]
    if not queued:
        print(json.dumps({"ready": False, "reason": "fila vazia"}, ensure_ascii=False))
        return 1
    recurso_script = pathlib.Path(args.recurso) if args.recurso else DEFAULT_RECURSO
    if recurso_script.exists():
        r = subprocess.run([sys.executable, str(recurso_script), "worker"], capture_output=True, text=True)
        if r.returncode != 0:
            motivo = "sem recurso"
            try:
                motivo = json.loads(r.stdout).get("motivo", motivo)
            except Exception:
                pass
            print(json.dumps({"ready": False, "reason": motivo, "next": queued[0]["id"]}, ensure_ascii=False))
            return 1
    print(json.dumps({"ready": True, "item": queued[0]}, ensure_ascii=False))
    return 0


def main():
    parser = argparse.ArgumentParser(description="Fila em Markdown da /dev")
    parser.add_argument("--queue-dir", help="Diretório da fila (padrão: ~/.claude/dev/queue)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_enq = sub.add_parser("enqueue")
    p_enq.add_argument("--slug", default="")
    p_enq.add_argument("--topic", required=True)
    p_enq.add_argument("--prompt", required=True)
    p_enq.add_argument("--context", default="")
    p_enq.add_argument("--repo", default="")

    p_lst = sub.add_parser("list")
    p_lst.add_argument("--status", choices=["queued", "running", "done", "cancelled"])

    sub.add_parser("next")

    p_claim = sub.add_parser("claim")
    p_claim.add_argument("id")

    p_done = sub.add_parser("complete")
    p_done.add_argument("id")
    p_done.add_argument("--note", default="")

    p_cancel = sub.add_parser("cancel")
    p_cancel.add_argument("id")

    p_ready = sub.add_parser("ready-for-next")
    p_ready.add_argument("--recurso", default="")

    args = parser.parse_args()
    qdir = pathlib.Path(os.path.expanduser(args.queue_dir)) if args.queue_dir else DEFAULT_QUEUE_DIR

    if args.cmd == "enqueue":
        return cmd_enqueue(args, qdir)
    if args.cmd == "list":
        return cmd_list(args, qdir)
    if args.cmd == "next":
        return cmd_next(qdir)
    if args.cmd == "claim":
        return cmd_transition(qdir, args.id, "running")
    if args.cmd == "complete":
        return cmd_transition(qdir, args.id, "done", args.note)
    if args.cmd == "cancel":
        return cmd_transition(qdir, args.id, "cancelled")
    if args.cmd == "ready-for-next":
        return cmd_ready_for_next(args, qdir)
    return 2


if __name__ == "__main__":
    sys.exit(main())
