#!/usr/bin/env bash
# Instalador agnóstico do cunha-harness (Claude Code, Gemini/AGY e Codex).
# Aceita flags legadas (--dry-run, --sem-deps, --sem-impeccable) e novas (--target, --preset, --models, --wizard, --describe, --sync).
set -eu
REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
exec python3 "$REPO_DIR/scripts/install_wizard.py" "$@"
