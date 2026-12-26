#!/usr/bin/env python3
"""Instalador agnóstico do cunha-harness para Claude Code, Gemini (AGY) e Codex.

Suporta:
- Detecção automática de runtimes instalados
- Wizard interativo de seleção de modelos (ou --describe para IAs conduzirem o wizard)
- Modo symlink (Claude padrão) ou renderizado (traduz caminhos, ferramentas e modelos por runtime)
- Re-sync rápido com --sync a partir do harness-models.json salvo
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

REPO_DIR = pathlib.Path(__file__).resolve().parent.parent

TARGETS = {
    "claude": {
        "label": "Claude Code",
        "config_dir": "~/.claude",
        "skills_dir": "~/.claude/skills",
        "backup_dir": "~/.claude/skills-backup",
        "instructions_file": "~/.claude/CLAUDE.md",
        "subagent_tool": "Agent",
        "default_mode": "symlink",
        "presets": {
            "padrao": {
                "label": "Claude Padrão (Opus orquestra/planeja, Sonnet UI, Haiku lógica/scan)",
                "orchestrator": "opus",
                "smart": "opus",
                "balanced": "sonnet",
                "fast": "haiku",
                "effort": "medium",
            },
            "qualidade": {
                "label": "Claude Alta Qualidade (Opus + Sonnet, sem Haiku)",
                "orchestrator": "opus",
                "smart": "opus",
                "balanced": "sonnet",
                "fast": "sonnet",
                "effort": "high",
            },
            "economico": {
                "label": "Claude Econômico (Sonnet orquestra/planeja, Haiku execução)",
                "orchestrator": "sonnet",
                "smart": "sonnet",
                "balanced": "sonnet",
                "fast": "haiku",
                "effort": "medium",
            },
        },
    },
    "gemini": {
        "label": "Gemini / Antigravity (AGY)",
        "config_dir": "~/.gemini/config",
        "skills_dir": "~/.gemini/config/skills",
        "backup_dir": "~/.gemini/config/skills-backup",
        "instructions_file": "~/.gemini/GEMINI.md",
        "subagent_tool": "invoke_subagent",
        "default_mode": "render",
        "presets": {
            "padrao": {
                "label": "Gemini Neon + Helium (Neon orquestra/UI/plano, Helium scan/lógica)",
                "orchestrator": "Gemini Neon (Medium)",
                "smart": "Gemini Neon (Medium)",
                "balanced": "Gemini Neon (Medium)",
                "fast": "Gemini Helium (Medium)",
                "effort": "medium",
            },
            "flash-high": {
                "label": "Gemini 3.8 Flash (High) para tudo",
                "orchestrator": "Gemini 3.8 Flash (High)",
                "smart": "Gemini 3.8 Flash (High)",
                "balanced": "Gemini 3.8 Flash (High)",
                "fast": "Gemini 3.8 Flash (High)",
                "effort": "high",
            },
            "pro-flash": {
                "label": "Gemini Pro + Flash (pro orquestra/planeja, flash executa)",
                "orchestrator": "pro",
                "smart": "pro",
                "balanced": "flash",
                "fast": "flash",
                "effort": "medium",
            },
        },
    },
    "codex": {
        "label": "OpenAI Codex CLI",
        "config_dir": "~/.codex",
        "skills_dir": "~/.agents/skills",
        "backup_dir": "~/.codex/skills-backup",
        "instructions_file": "~/.codex/AGENTS.md",
        "subagent_tool": "spawn_agent",
        "default_mode": "render",
        "presets": {
            "padrao": {
                "label": "Codex Padrão (gpt-5.4 orquestra/planeja/UI, gpt-5.4-mini scan/lógica)",
                "orchestrator": "gpt-5.4",
                "smart": "gpt-5.4",
                "balanced": "gpt-5.4",
                "fast": "gpt-5.4-mini",
                "effort": "medium",
            },
            "qualidade": {
                "label": "Codex Alta Qualidade (gpt-5.4 high para tudo)",
                "orchestrator": "gpt-5.4",
                "smart": "gpt-5.4",
                "balanced": "gpt-5.4",
                "fast": "gpt-5.4",
                "effort": "high",
            },
        },
    },
}

TEXT_EXTENSIONS = {".md", ".py", ".sh", ".json", ".txt", ".js", ".html"}


def expand(path_str: str) -> pathlib.Path:
    return pathlib.Path(os.path.expanduser(path_str))


def detect_runtimes() -> list[str]:
    found = []
    if expand("~/.claude").exists() or shutil.which("claude"):
        found.append("claude")
    if expand("~/.gemini").exists() or shutil.which("agy") or shutil.which("gemini"):
        found.append("gemini")
    if expand("~/.codex").exists() or expand("~/.agents").exists() or shutil.which("codex"):
        found.append("codex")
    return found


def list_skills(repo_dir: pathlib.Path) -> list[pathlib.Path]:
    return sorted(
        p for p in repo_dir.iterdir()
        if p.is_dir() and (p / "SKILL.md").is_file()
    )


def describe_wizard() -> dict:
    return {
        "repo": str(REPO_DIR),
        "detected_runtimes": detect_runtimes(),
        "skills": [s.name for s in list_skills(REPO_DIR)],
        "targets": {
            name: {
                "label": cfg["label"],
                "config_dir": cfg["config_dir"],
                "skills_dir": cfg["skills_dir"],
                "subagent_tool": cfg["subagent_tool"],
                "default_mode": cfg["default_mode"],
                "presets": cfg["presets"],
            }
            for name, cfg in TARGETS.items()
        },
        "ai_install_instructions": (
            "1. Pergunte ao usuário qual(is) runtime(s) instalar (claude, gemini, codex, all) "
            "e qual preset de modelos (ou modelos customizados para orchestrator/smart/balanced/fast/effort). "
            "2. Execute: ./install.sh --target <runtime> --preset <preset> "
            "ou --models '{\"orchestrator\":\"...\",\"smart\":\"...\",\"balanced\":\"...\",\"fast\":\"...\",\"effort\":\"...\"}'."
        ),
    }


def prompt_choice(prompt: str, options: list[tuple[str, str]], default_idx: int = 0) -> str:
    print(f"\n{prompt}")
    for i, (key, label) in enumerate(options, 1):
        mark = " (padrão)" if i - 1 == default_idx else ""
        print(f"  {i}. [{key}] {label}{mark}")
    while True:
        raw = input(f"Escolha [1-{len(options)}] (Enter = {default_idx + 1}): ").strip()
        if not raw:
            return options[default_idx][0]
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return options[int(raw) - 1][0]
        for key, _ in options:
            if raw.lower() == key.lower():
                return key
        print("Opção inválida. Tente novamente.")


def run_interactive_wizard(selected_targets: list[str] | None) -> tuple[list[str], dict[str, dict]]:
    detected = detect_runtimes()
    if not selected_targets:
        print(f"Runtimes detectados nesta máquina: {', '.join(detected) if detected else 'nenhum'}")
        opts = [
            ("all", f"Todos os detectados ({', '.join(detected) or 'claude'})"),
            ("claude", TARGETS["claude"]["label"]),
            ("gemini", TARGETS["gemini"]["label"]),
            ("codex", TARGETS["codex"]["label"]),
        ]
        choice = prompt_choice("Para qual runtime deseja instalar o cunha-harness?", opts, 0)
        selected_targets = (detected or ["claude"]) if choice == "all" else [choice]

    models_by_target: dict[str, dict] = {}
    for target in selected_targets:
        cfg = TARGETS[target]
        preset_opts = [(k, v["label"]) for k, v in cfg["presets"].items()]
        preset_opts.append(("custom", "Personalizar manualmente cada papel de modelo"))
        pchoice = prompt_choice(f"Seleção de modelos para {cfg['label']}:", preset_opts, 0)
        if pchoice == "custom":
            base = cfg["presets"]["padrao"]
            custom = {}
            for role in ("orchestrator", "smart", "balanced", "fast", "effort"):
                val = input(f"  Modelo para {role} [{base[role]}]: ").strip()
                custom[role] = val or base[role]
            models_by_target[target] = custom
        else:
            p = dict(cfg["presets"][pchoice])
            p.pop("label", None)
            models_by_target[target] = p
    return selected_targets, models_by_target


def translate_content(text: str, rel_path: str, target: str, models: dict) -> str:
    if target == "claude":
        # Só ajusta modelos se forem diferentes do padrão Claude
        if (
            models.get("orchestrator") == "opus"
            and models.get("smart") == "opus"
            and models.get("balanced") == "sonnet"
            and models.get("fast") == "haiku"
            and models.get("effort") == "medium"
        ):
            return text

    cfg = TARGETS[target]
    out = text

    # 1. Caminhos de config e arquivo de instruções
    if target != "claude":
        out = out.replace("~/.claude/CLAUDE.md", cfg["instructions_file"])
        out = out.replace("~/.claude/", f"{cfg['config_dir']}/")
        out = out.replace("$HOME/.claude/", f"$HOME/{cfg['config_dir'].lstrip('~/')}/")
        out = out.replace('".claude"', f'"{cfg["config_dir"].lstrip("~/")}"')

    # 2. Frontmatter model/effort em SKILL.md
    if rel_path.endswith("SKILL.md") and out.startswith("---\n"):
        end_fm = out.find("\n---", 4)
        if end_fm != -1:
            fm = out[:end_fm]
            body = out[end_fm:]
            fm = re.sub(r"(?m)^model:\s*opus\s*$", f"model: {models['orchestrator']}", fm)
            fm = re.sub(r"(?m)^model:\s*sonnet\s*$", f"model: {models['balanced']}", fm)
            fm = re.sub(r"(?m)^model:\s*haiku\s*$", f"model: {models['fast']}", fm)
            fm = re.sub(r"(?m)^effort:\s*(low|medium|high)\s*$", f"effort: {models['effort']}", fm)
            out = fm + body

    # 3. Referências de modelos em markdown/prompts
    if rel_path.endswith(".md"):
        out = re.sub(r'`opus`', f'`{models["smart"]}`', out)
        out = re.sub(r'`sonnet`', f'`{models["balanced"]}`', out)
        out = re.sub(r'`haiku`', f'`{models["fast"]}`', out)
        out = re.sub(r'model:\s*"opus"', f'model: "{models["smart"]}"', out)
        out = re.sub(r'model:\s*"sonnet"', f'model: "{models["balanced"]}"', out)
        out = re.sub(r'model:\s*"haiku"', f'model: "{models["fast"]}"', out)
        out = re.sub(r'\(Opus\)', f'({models["smart"]})', out)
        out = re.sub(r'\(Sonnet\)', f'({models["balanced"]})', out)
        out = re.sub(r'\(Haiku\)', f'({models["fast"]})', out)

        if target == "gemini":
            out = out.replace(
                '`subagent_type: "general-purpose"` e `run_in_background: true`',
                '`invoke_subagent` com `TypeName: "self"` e `Model` explícito',
            )
            out = out.replace("Toda chamada Agent passa", "Toda chamada `invoke_subagent` passa")
        elif target == "codex":
            out = out.replace(
                '`subagent_type: "general-purpose"` e `run_in_background: true`',
                '`spawn_agent` com o modelo configurado',
            )
            out = out.replace("Toda chamada Agent passa", "Toda chamada `spawn_agent` passa")

    return out


def backup_existing(target_path: pathlib.Path, backup_root: pathlib.Path, dry: bool):
    if not (target_path.exists() or target_path.is_symlink()):
        return
    if dry:
        print(f"  [dry-run] backup {target_path} -> {backup_root}/{target_path.name}")
        return
    backup_root.mkdir(parents=True, exist_ok=True)
    dest = backup_root / target_path.name
    n = 1
    while dest.exists() or dest.is_symlink():
        dest = backup_root / f"{target_path.name}.{n}"
        n += 1
    shutil.move(str(target_path), str(dest))


def copy_and_render_skill(src_dir: pathlib.Path, dst_dir: pathlib.Path, target: str, models: dict, dry: bool):
    if dry:
        print(f"  [dry-run] render {src_dir.name} -> {dst_dir}")
        return
    if dst_dir.exists() or dst_dir.is_symlink():
        if dst_dir.is_symlink():
            dst_dir.unlink()
        else:
            shutil.rmtree(dst_dir)
    for root, dirs, files in os.walk(src_dir):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        rel_root = pathlib.Path(root).relative_to(src_dir)
        out_root = dst_dir / rel_root
        out_root.mkdir(parents=True, exist_ok=True)
        for fname in files:
            if fname == ".DS_Store":
                continue
            src_file = pathlib.Path(root) / fname
            dst_file = out_root / fname
            rel_file = str(rel_root / fname) if str(rel_root) != "." else fname
            if src_file.suffix in TEXT_EXTENSIONS:
                raw = src_file.read_text(encoding="utf-8")
                rendered = translate_content(raw, rel_file, target, models)
                dst_file.write_text(rendered, encoding="utf-8")
                shutil.copymode(src_file, dst_file)
            else:
                shutil.copy2(src_file, dst_file)


def install_target(target: str, models: dict, mode: str | None, dry: bool, no_deps: bool, no_impeccable: bool):
    cfg = TARGETS[target]
    config_dir = expand(cfg["config_dir"])
    skills_dir = expand(cfg["skills_dir"])
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_root = expand(cfg["backup_dir"]) / ts

    use_mode = mode or cfg["default_mode"]
    # Se Claude com modelos customizados diferentes do padrão, renderiza para refletir escolha
    if target == "claude" and mode is None:
        padrao = cfg["presets"]["padrao"]
        if any(models.get(k) != padrao[k] for k in ("orchestrator", "smart", "balanced", "fast", "effort")):
            use_mode = "render"

    print(f"\n==> Instalando para {cfg['label']} ({target}) | modo: {use_mode} | destino: {skills_dir}")
    if not dry:
        skills_dir.mkdir(parents=True, exist_ok=True)
        config_dir.mkdir(parents=True, exist_ok=True)

    # Grava configuração de modelos do runtime
    meta = {
        "target": target,
        "mode": use_mode,
        "repo": str(REPO_DIR),
        "config_dir": cfg["config_dir"],
        "skills_dir": cfg["skills_dir"],
        "subagent_tool": cfg["subagent_tool"],
        "models": models,
        "updated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    models_file = config_dir / "harness-models.json"
    if dry:
        print(f"  [dry-run] grava {models_file}")
    else:
        models_file.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Instala recurso.py compartilhado
    recurso_src = REPO_DIR / "scripts" / "recurso.py"
    recurso_dst = config_dir / "recurso" / "recurso.py"
    if recurso_src.exists():
        if dry:
            print(f"  [dry-run] instala {recurso_dst}")
        else:
            recurso_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(recurso_src, recurso_dst)
            os.chmod(recurso_dst, 0o755)

    # Instala cada skill
    for skill_dir in list_skills(REPO_DIR):
        name = skill_dir.name
        dst = skills_dir / name
        if use_mode == "symlink":
            if dst.is_symlink() and dst.resolve() == skill_dir.resolve():
                print(f"  ok {name}")
                continue
            if dst.exists() or dst.is_symlink():
                print(f"  substitui {name} (backup em {backup_root / name})")
                backup_existing(dst, backup_root, dry)
            else:
                print(f"  cria {name}")
            if not dry:
                os.symlink(skill_dir, dst)
        else:
            marker = dst / ".harness-sync.json"
            if (dst.exists() or dst.is_symlink()) and not marker.exists():
                print(f"  substitui {name} (backup em {backup_root / name})")
                backup_existing(dst, backup_root, dry)
            else:
                print(f"  sync {name}")
            copy_and_render_skill(skill_dir, dst, target, models, dry)
            if not dry:
                marker.write_text(json.dumps({"target": target, "source": str(skill_dir), "models": models}, indent=2) + "\n")

    # Hooks de anonimização no repo
    if not dry and (REPO_DIR / ".githooks").is_dir() and (REPO_DIR / ".git").exists():
        subprocess.run(["git", "-C", str(REPO_DIR), "config", "core.hooksPath", ".githooks"], check=False)

    # Dependências opcionais
    if no_deps:
        print("  dependências puladas (--sem-deps)")
        return
    if not shutil.which("node"):
        print("  AVISO: Node.js não encontrado. Instale para usar Impeccable e agent-browser.")
        return
    if not no_impeccable:
        if (skills_dir / "impeccable").exists():
            print("  ok impeccable")
        else:
            print("  instala impeccable")
            if not dry:
                subprocess.run(["npx", "-y", "impeccable", "install"], check=False)
    if target == "claude":
        if shutil.which("claude"):
            r = subprocess.run(["claude", "plugin", "list"], capture_output=True, text=True, check=False)
            if "superpowers@" in (r.stdout or ""):
                print("  ok superpowers")
            else:
                print("  instala superpowers")
                if not dry:
                    subprocess.run(["claude", "plugin", "install", "superpowers@claude-plugins-official"], check=False)
    if shutil.which("agent-browser"):
        print("  ok agent-browser")
    else:
        print("  instala agent-browser")
        if not dry:
            subprocess.run(["npm", "i", "-g", "agent-browser"], check=False)


def main():
    parser = argparse.ArgumentParser(description="Instalador agnóstico do cunha-harness")
    parser.add_argument("--target", choices=["claude", "gemini", "codex", "all"], help="Runtime de destino")
    parser.add_argument("--preset", help="Preset de modelos do runtime (ex.: padrao, qualidade, flash-high)")
    parser.add_argument("--models", help="JSON com modelos customizados (orchestrator, smart, balanced, fast, effort)")
    parser.add_argument("--mode", choices=["symlink", "render"], help="Modo de instalação")
    parser.add_argument("--wizard", action="store_true", help="Força o wizard interativo")
    parser.add_argument("--describe", action="store_true", help="Imprime opções e runtimes detectados em JSON (para IAs)")
    parser.add_argument("--sync", action="store_true", help="Re-sincroniza runtimes já instalados usando harness-models.json")
    parser.add_argument("--shared-state", action="store_true", help="Unifica estado/memória em ~/.cunha-harness/ entre Claude, Gemini e Codex")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--sem-deps", action="store_true")
    parser.add_argument("--sem-impeccable", action="store_true")
    args = parser.parse_args()

    if args.describe:
        print(json.dumps(describe_wizard(), ensure_ascii=False, indent=2))
        return 0

    if args.sync:
        synced = 0
        for name, cfg in TARGETS.items():
            mf = expand(cfg["config_dir"]) / "harness-models.json"
            if mf.exists():
                data = json.loads(mf.read_text(encoding="utf-8"))
                install_target(name, data["models"], data.get("mode"), args.dry_run, True, True)
                synced += 1
        if synced == 0:
            print("Nenhum runtime com harness-models.json encontrado. Rode ./install.sh --wizard primeiro.")
            return 1
        return 0

    selected = None
    if args.target == "all":
        selected = detect_runtimes() or ["claude"]
    elif args.target:
        selected = [args.target]

    models_by_target: dict[str, dict] = {}
    if args.wizard or (not args.target and not args.preset and not args.models and sys.stdin.isatty()):
        selected, models_by_target = run_interactive_wizard(selected)
    else:
        selected = selected or (detect_runtimes() or ["claude"])
        custom_models = json.loads(args.models) if args.models else None
        for t in selected:
            cfg = TARGETS[t]
            if custom_models:
                base = dict(cfg["presets"]["padrao"])
                base.pop("label", None)
                base.update(custom_models)
                models_by_target[t] = base
            else:
                pname = args.preset or "padrao"
                if pname not in cfg["presets"]:
                    print(f"Preset '{pname}' não existe para {t}. Opções: {', '.join(cfg['presets'])}", file=sys.stderr)
                    return 2
                p = dict(cfg["presets"][pname])
                p.pop("label", None)
                models_by_target[t] = p

    for t in selected:
        install_target(t, models_by_target[t], args.mode, args.dry_run, args.sem_deps, args.sem_impeccable)

    if args.shared_state:
        sync_script = REPO_DIR / "scripts" / "sync_state.py"
        if sync_script.exists():
            cmd = [sys.executable, str(sync_script), "link", "--targets", ",".join(selected)]
            if args.dry_run:
                cmd.append("--dry-run")
            subprocess.run(cmd, check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
