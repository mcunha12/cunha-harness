#!/usr/bin/env python3
"""Unifica estado e memória compartilhados entre Claude Code, Gemini/AGY e Codex em ~/.cunha-harness/.

Estilo Beacon.sh, mas local, 0 tokens e com merge seguro antes de criar symlinks:
- Deduplica arquivos JSONL (ledger.jsonl, processed.jsonl) por conteúdo
- Mescla diretórios (dev/, code-guard/, produto/, recurso/, overlays/) mantendo a versão mais recente
- Faz backup timestamped de qualquer pasta real antes de substituir por symlink

Uso:
  sync_state.py status                    # mostra estado atual dos runtimes
  sync_state.py link [--dry-run] [--targets claude,gemini,codex]
"""
import argparse
import datetime
import json
import os
import pathlib
import shutil
import sys

SHARED_ROOT = pathlib.Path(os.environ.get("HARNESS_SHARED_STATE") or (pathlib.Path.home() / ".cunha-harness"))
SHARED_DIRS = ("dev", "code-guard", "produto", "recurso", "overlays")

RUNTIME_CONFIGS = {
    "claude": pathlib.Path.home() / ".claude",
    "gemini": pathlib.Path.home() / ".gemini/config",
    "codex": pathlib.Path.home() / ".codex",
}


def merge_jsonl(src: pathlib.Path, dst: pathlib.Path):
    seen = set()
    lines = []
    for p in (dst, src):
        if not p.is_file():
            continue
        for raw in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = raw.strip()
            if not s or s in seen:
                continue
            seen.add(s)
            lines.append(s)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + f".{os.getpid()}.tmp")
    tmp.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    os.replace(tmp, dst)


def merge_tree(src: pathlib.Path, dst: pathlib.Path):
    """Mescla src em dst sem perder dados: JSONL deduplicado, outros arquivos vencem pelo mtime mais recente."""
    if not src.exists() or src.is_symlink() and src.resolve() == dst.resolve():
        return
    dst.mkdir(parents=True, exist_ok=True)
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        rel = pathlib.Path(root).relative_to(src)
        out_dir = dst / rel
        out_dir.mkdir(parents=True, exist_ok=True)
        for fname in files:
            if fname == ".DS_Store":
                continue
            sfile = pathlib.Path(root) / fname
            dfile = out_dir / fname
            if sfile.suffix == ".jsonl":
                merge_jsonl(sfile, dfile)
            elif not dfile.exists():
                shutil.copy2(sfile, dfile)
            elif sfile.stat().st_mtime > dfile.stat().st_mtime:
                shutil.copy2(sfile, dfile)


def status_report(targets: list[str], shared_root: pathlib.Path) -> dict:
    report = {"shared_root": str(shared_root), "shared_exists": shared_root.exists(), "runtimes": {}}
    for t in targets:
        cfg = RUNTIME_CONFIGS[t]
        info = {"config_dir": str(cfg), "exists": cfg.exists(), "dirs": {}}
        for d in SHARED_DIRS:
            p = cfg / d
            if p.is_symlink():
                target = str(p.resolve())
                info["dirs"][d] = {"kind": "symlink", "target": target, "linked": p.resolve() == (shared_root / d).resolve()}
            elif p.exists():
                info["dirs"][d] = {"kind": "local_dir", "linked": False}
            else:
                info["dirs"][d] = {"kind": "missing", "linked": False}
        report["runtimes"][t] = info
    return report


def link_runtimes(targets: list[str], shared_root: pathlib.Path, dry: bool) -> dict:
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    actions = []

    if not dry:
        shared_root.mkdir(parents=True, exist_ok=True)
        for d in SHARED_DIRS:
            (shared_root / d).mkdir(parents=True, exist_ok=True)

    # Passo 1: merge de todos os diretórios locais existentes para o shared_root
    for t in targets:
        cfg = RUNTIME_CONFIGS[t]
        if not cfg.exists():
            continue
        for d in SHARED_DIRS:
            src = cfg / d
            dst = shared_root / d
            if src.exists() and not (src.is_symlink() and src.resolve() == dst.resolve()):
                actions.append({"action": "merge", "runtime": t, "dir": d, "from": str(src), "to": str(dst)})
                if not dry:
                    merge_tree(src, dst)

    # Passo 2: backup e symlink em cada runtime existente
    for t in targets:
        cfg = RUNTIME_CONFIGS[t]
        if not cfg.exists():
            continue
        backup_root = cfg / "state-backup" / ts
        for d in SHARED_DIRS:
            p = cfg / d
            dst = shared_root / d
            if p.is_symlink() and p.resolve() == dst.resolve():
                actions.append({"action": "ok", "runtime": t, "dir": d})
                continue
            if p.exists() or p.is_symlink():
                bkp = backup_root / d
                actions.append({"action": "backup_and_link", "runtime": t, "dir": d, "backup": str(bkp), "target": str(dst)})
                if not dry:
                    backup_root.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(p), str(bkp))
                    os.symlink(dst, p)
            else:
                actions.append({"action": "link", "runtime": t, "dir": d, "target": str(dst)})
                if not dry:
                    os.symlink(dst, p)

    return {"shared_root": str(shared_root), "dry_run": dry, "actions": actions}


def main():
    parser = argparse.ArgumentParser(description="Sincroniza e unifica estado compartilhado entre runtimes")
    parser.add_argument("cmd", choices=["status", "link"])
    parser.add_argument("--targets", default="claude,gemini,codex", help="Runtimes separados por vírgula")
    parser.add_argument("--shared-root", default=str(SHARED_ROOT))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    targets = [t.strip() for t in args.targets.split(",") if t.strip() in RUNTIME_CONFIGS]
    shared_root = pathlib.Path(os.path.expanduser(args.shared_root))

    if args.cmd == "status":
        print(json.dumps(status_report(targets, shared_root), ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(link_runtimes(targets, shared_root, args.dry_run), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
