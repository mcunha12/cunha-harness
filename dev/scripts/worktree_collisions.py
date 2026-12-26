#!/usr/bin/env python3
"""Detecção estática de colisões de recursos (portas, containers, compose) entre worktrees paralelas (0 tokens).

Uso:
  worktree_collisions.py <dir1> [dir2 ...]
  worktree_collisions.py --git-worktrees [repo_dir]
Sai 0 sem colisão, 1 se detectar colisão potencial. Não executa containers nem lê .env com segredos.
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
from collections import defaultdict

COMPOSE_FILES = (
    "compose.yaml",
    "compose.yml",
    "docker-compose.yaml",
    "docker-compose.yml",
    "compose.override.yaml",
    "compose.override.yml",
    "docker-compose.override.yaml",
    "docker-compose.override.yml",
)

PORT_MAPPING_RE = re.compile(r'["\']?(?:127\.0\.0\.1:|0\.0\.0\.0:)?(\d{2,5}):\d{2,5}(?:/\w+)?["\']?')
CONTAINER_NAME_RE = re.compile(r"^\s*container_name:\s*['\"]?([a-zA-Z0-9_.-]+)['\"]?\s*$", re.M)
CLI_PORT_RE = re.compile(r"(?:--port|-p)\s+(\d{2,5})\b|PORT=(\d{2,5})\b")


def list_git_worktrees(repo_dir: pathlib.Path) -> list[pathlib.Path]:
    r = subprocess.run(
        ["git", "-C", str(repo_dir), "worktree", "list", "--porcelain"],
        capture_output=True, text=True, check=False,
    )
    if r.returncode != 0:
        return [repo_dir.resolve()]
    paths = []
    for line in r.stdout.splitlines():
        if line.startswith("worktree "):
            p = pathlib.Path(line[len("worktree "):].strip())
            if p.is_dir():
                paths.append(p.resolve())
    return paths


def scan_checkout(root: pathlib.Path) -> list[dict]:
    resources = []
    for fname in COMPOSE_FILES:
        fpath = root / fname
        if not fpath.is_file():
            continue
        txt = fpath.read_text(encoding="utf-8", errors="ignore")
        for port in sorted(set(PORT_MAPPING_RE.findall(txt))):
            resources.append({"kind": "host-port", "id": port, "source": fname})
        for cname in sorted(set(CONTAINER_NAME_RE.findall(txt))):
            resources.append({"kind": "container", "id": cname, "source": fname})

    pkg = root / "package.json"
    if pkg.is_file():
        try:
            scripts = json.loads(pkg.read_text(encoding="utf-8")).get("scripts", {})
            if isinstance(scripts, dict):
                for sname, scmd in scripts.items():
                    if not isinstance(scmd, str):
                        continue
                    for m in CLI_PORT_RE.finditer(scmd):
                        port = m.group(1) or m.group(2)
                        resources.append({"kind": "host-port", "id": port, "source": f"package.json:{sname}"})
        except Exception:
            pass
    return resources


def analyze(checkouts: list[pathlib.Path]) -> dict:
    unique = []
    seen = set()
    for c in checkouts:
        rp = c.resolve()
        if rp not in seen and rp.is_dir():
            seen.add(rp)
            unique.append(rp)

    by_key = defaultdict(list)
    for root in unique:
        for res in scan_checkout(root):
            by_key[(res["kind"], res["id"])].append({"checkout": str(root), "source": res["source"]})

    collisions = []
    for (kind, rid), locs in sorted(by_key.items()):
        distinct_roots = {loc["checkout"] for loc in locs}
        if len(distinct_roots) > 1:
            remediation = (
                "Defina uma porta diferente por worktree (ex.: PORT=... ou portless) ou rode em série."
                if kind == "host-port"
                else "Use COMPOSE_PROJECT_NAME único por worktree ou remova container_name fixo."
            )
            collisions.append({
                "kind": kind,
                "resource": rid,
                "checkouts": sorted(distinct_roots),
                "locations": locs,
                "remediation": remediation,
            })

    return {
        "status": "potential-collision" if collisions else "no-static-collision",
        "checkout_count": len(unique),
        "checkouts": [str(u) for u in unique],
        "collisions": collisions,
    }


def main():
    parser = argparse.ArgumentParser(description="Detecta colisões estáticas de porta/container entre worktrees")
    parser.add_argument("--git-worktrees", action="store_true", help="Descobre worktrees via git worktree list")
    parser.add_argument("dirs", nargs="*", help="Diretórios de checkouts/worktrees")
    args = parser.parse_args()

    if args.git_worktrees:
        base = pathlib.Path(args.dirs[0] if args.dirs else os.getcwd())
        roots = list_git_worktrees(base)
    else:
        roots = [pathlib.Path(d) for d in (args.dirs or [os.getcwd()])]

    result = analyze(roots)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["collisions"] else 0


if __name__ == "__main__":
    sys.exit(main())
