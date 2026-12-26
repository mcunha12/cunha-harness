#!/usr/bin/env python3
"""Descoberta estática de comandos de build/test/lint/typecheck de um repositório (0 tokens de LLM).

Uso: discover_commands.py [repo_dir]
Imprime JSON com package_manager, comandos resolvidos por categoria e fontes lidas.
Não executa código nem lê .env/segredos.
"""
import json
import os
import pathlib
import re
import sys

LOCKFILES = [
    ("pnpm-lock.yaml", "pnpm"),
    ("bun.lock", "bun"),
    ("bun.lockb", "bun"),
    ("yarn.lock", "yarn"),
    ("package-lock.json", "npm"),
    ("npm-shrinkwrap.json", "npm"),
]

SCRIPT_GROUPS = {
    "test": ["test:unit", "test", "vitest", "jest"],
    "typecheck": ["typecheck", "type-check", "check-types", "tsc"],
    "lint": ["lint", "eslint", "biome", "check"],
    "build": ["build"],
    "dev": ["dev", "start:dev", "start"],
}


def detect_pm(repo: pathlib.Path) -> str:
    for fname, pm in LOCKFILES:
        if (repo / fname).is_file():
            return pm
    return "npm"


def discover_node(repo: pathlib.Path) -> tuple[dict, list[str]]:
    pkg_path = repo / "package.json"
    if not pkg_path.is_file():
        return {}, []
    try:
        pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
    except Exception:
        return {}, ["package.json (inválido)"]
    scripts = pkg.get("scripts") if isinstance(pkg.get("scripts"), dict) else {}
    pm = detect_pm(repo)
    run_prefix = f"{pm} run" if pm in ("npm", "pnpm", "bun") else pm

    found = {}
    for kind, candidates in SCRIPT_GROUPS.items():
        for name in candidates:
            if name in scripts:
                cmd = f"{pm} test" if (kind == "test" and name == "test" and pm in ("npm", "pnpm", "yarn", "bun")) else f"{run_prefix} {name}"
                found[kind] = {"script": name, "cmd": cmd, "source": "package.json"}
                break
    return {"package_manager": pm, "commands": found, "all_scripts": sorted(scripts.keys())}, ["package.json"]


def discover_python(repo: pathlib.Path) -> tuple[dict, list[str]]:
    cmds = {}
    sources = []
    if (repo / "pyproject.toml").is_file():
        sources.append("pyproject.toml")
        txt = (repo / "pyproject.toml").read_text(encoding="utf-8", errors="ignore")
        if "pytest" in txt:
            cmds["test"] = {"script": "pytest", "cmd": "pytest", "source": "pyproject.toml"}
        if "ruff" in txt:
            cmds["lint"] = {"script": "ruff", "cmd": "ruff check .", "source": "pyproject.toml"}
        if "mypy" in txt:
            cmds["typecheck"] = {"script": "mypy", "cmd": "mypy .", "source": "pyproject.toml"}
        elif "pyright" in txt:
            cmds["typecheck"] = {"script": "pyright", "cmd": "pyright", "source": "pyproject.toml"}
    elif (repo / "tests").is_dir():
        cmds["test"] = {"script": "unittest", "cmd": "python3 -m unittest discover", "source": "tests/"}
    return cmds, sources


def discover_go_rust(repo: pathlib.Path) -> tuple[dict, list[str]]:
    cmds, sources = {}, []
    if (repo / "go.mod").is_file():
        sources.append("go.mod")
        cmds["test"] = {"script": "go test", "cmd": "go test ./...", "source": "go.mod"}
        cmds["build"] = {"script": "go build", "cmd": "go build ./...", "source": "go.mod"}
    if (repo / "Cargo.toml").is_file():
        sources.append("Cargo.toml")
        cmds["test"] = {"script": "cargo test", "cmd": "cargo test", "source": "Cargo.toml"}
        cmds["build"] = {"script": "cargo build", "cmd": "cargo build", "source": "Cargo.toml"}
        cmds["lint"] = {"script": "cargo clippy", "cmd": "cargo clippy", "source": "Cargo.toml"}
    return cmds, sources


def discover_makefile(repo: pathlib.Path) -> tuple[dict, list[str]]:
    mf = repo / "Makefile"
    if not mf.is_file():
        return {}, []
    txt = mf.read_text(encoding="utf-8", errors="ignore")
    targets = set(re.findall(r"^([a-zA-Z0-9_.-]+):", txt, re.M))
    cmds = {}
    for kind in ("test", "lint", "typecheck", "build"):
        if kind in targets:
            cmds[kind] = {"script": kind, "cmd": f"make {kind}", "source": "Makefile"}
    return cmds, ["Makefile"]


def discover(repo: pathlib.Path) -> dict:
    sources = []
    commands = {}
    pm = None
    all_scripts = []

    node_info, node_src = discover_node(repo)
    if node_info:
        pm = node_info["package_manager"]
        commands.update(node_info["commands"])
        all_scripts = node_info["all_scripts"]
        sources.extend(node_src)

    for fn in (discover_python, discover_go_rust, discover_makefile):
        c, s = fn(repo)
        for k, v in c.items():
            commands.setdefault(k, v)
        sources.extend(s)

    return {
        "repo": str(repo.resolve()),
        "package_manager": pm,
        "commands": commands,
        "available_scripts": all_scripts,
        "sources": sources,
    }


def main():
    repo = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else os.getcwd())
    if not repo.is_dir():
        print(json.dumps({"error": f"diretório não encontrado: {repo}"}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(discover(repo), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
