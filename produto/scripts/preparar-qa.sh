#!/bin/bash
# Uso: preparar-qa.sh <root do canvas> <pasta servida> [dc-runtime.js].
# Copia pranchas, índice, runtime (padrão: dc_runtime.js open-source da própria skill) e viewer 1:1 (index.html).
set -eu
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
root="$1"; site="$2"; runtime="${3:-$SCRIPT_DIR/dc_runtime.js}"
mkdir -p "$site"
cp "$root"/project/*.dc.html "$root"/project/canvas.json "$site"/
cp "$runtime" "$site"/support.js
cp "$SCRIPT_DIR/viewer.html" "$site"/index.html
[ -f "$root/comments.json" ] && cp "$root/comments.json" "$site"/comments.json || true
[ -f "$root/fluxos.json" ] && cp "$root/fluxos.json" "$site"/fluxos.json || true
echo "{\"pranchas\":$(ls "$site"/*.dc.html | wc -l | tr -d ' ')}"
