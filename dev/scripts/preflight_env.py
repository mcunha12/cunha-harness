#!/usr/bin/env python3
"""Preflight determinístico de variáveis de ambiente antes do build/QA (0 tokens, nunca expõe valores).

Verifica:
1. Chaves declaradas em .env.example / .env.sample que faltam no .env / .env.local
2. Chaves referenciadas no diff da branch (process.env.X, import.meta.env.X, os.environ["X"], Deno.env.get("X"))
   que não estão definidas nem no .env local nem no .env.example.

Uso: preflight_env.py [repo_dir] [--base <branch>]
Sai 0 se ok, 1 se houver chaves ausentes.
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys

ENV_KEY_RE = re.compile(r"^\s*(?:export\s+)?([A-Z][A-Z0-9_]{1,80})\s*=", re.M)
CODE_ENV_PATTERNS = [
    re.compile(r"\bprocess\.env\.([A-Z][A-Z0-9_]{1,80})\b"),
    re.compile(r"\bprocess\.env\[['\"]([A-Z][A-Z0-9_]{1,80})['\"]\]"),
    re.compile(r"\bimport\.meta\.env\.([A-Z][A-Z0-9_]{1,80})\b"),
    re.compile(r"\bos\.environ(?:\.get)?\(?\[?['\"]([A-Z][A-Z0-9_]{1,80})['\"]"),
    re.compile(r"\bos\.getenv\(['\"]([A-Z][A-Z0-9_]{1,80})['\"]"),
    re.compile(r"\bDeno\.env\.get\(['\"]([A-Z][A-Z0-9_]{1,80})['\"]"),
]
IGNORED_KEYS = {"NODE_ENV", "CI", "PORT", "HOST", "HOME", "PATH", "PWD", "TZ", "DEBUG", "DEV", "PROD", "MODE", "BASE_URL", "SSR"}


def read_keys(path: pathlib.Path) -> set[str]:
    if not path.is_file():
        return set()
    return set(ENV_KEY_RE.findall(path.read_text(encoding="utf-8", errors="ignore")))


def diff_added_env_keys(repo: pathlib.Path, base: str | None) -> set[str]:
    cmd = ["git", "-C", str(repo), "diff", "--unified=0"]
    if base:
        cmd.append(f"{base}...HEAD")
    r = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if r.returncode != 0:
        return set()
    added_lines = [line[1:] for line in r.stdout.splitlines() if line.startswith("+") and not line.startswith("+++")]
    blob = "\n".join(added_lines)
    keys = set()
    for pat in CODE_ENV_PATTERNS:
        keys.update(pat.findall(blob))
    return keys - IGNORED_KEYS


def check_repo(repo: pathlib.Path, base: str | None) -> dict:
    example_files = [repo / name for name in (".env.example", ".env.sample", ".env.template") if (repo / name).is_file()]
    local_files = [repo / name for name in (".env", ".env.local", ".env.development", ".env.development.local") if (repo / name).is_file()]

    example_keys = set()
    for f in example_files:
        example_keys |= read_keys(f)

    local_keys = set(os.environ.keys())
    for f in local_files:
        local_keys |= read_keys(f)

    diff_keys = diff_added_env_keys(repo, base)

    missing_from_local = sorted(k for k in (example_keys - local_keys) if k not in IGNORED_KEYS) if local_files else []
    diff_missing_local = sorted(k for k in (diff_keys - local_keys))
    diff_missing_example = sorted(k for k in (diff_keys - example_keys)) if example_files else []

    ok = not missing_from_local and not diff_missing_local
    return {
        "repo": str(repo.resolve()),
        "ok": ok,
        "example_files": [f.name for f in example_files],
        "local_files": [f.name for f in local_files],
        "missing_from_local": missing_from_local,
        "diff_missing_local": diff_missing_local,
        "diff_missing_example": diff_missing_example,
    }


def main():
    parser = argparse.ArgumentParser(description="Preflight de variáveis de ambiente (0 tokens)")
    parser.add_argument("repo", nargs="?", default=os.getcwd())
    parser.add_argument("--base", default=None, help="Branch base para inspecionar novas envs no diff")
    args = parser.parse_args()

    repo = pathlib.Path(args.repo)
    if not repo.is_dir():
        print(json.dumps({"error": f"diretório não encontrado: {repo}"}, ensure_ascii=False), file=sys.stderr)
        return 2
    res = check_repo(repo, args.base)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
