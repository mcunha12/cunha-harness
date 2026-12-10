#!/bin/bash
# Uso: preparar-qa.sh <root do canvas> <pasta servida> <dc-runtime.js>. Copia pranchas, índice e runtime (como support.js).
set -eu
root="$1"; site="$2"; runtime="$3"
mkdir -p "$site"
cp "$root"/project/*.dc.html "$root"/project/canvas.json "$site"/
cp "$runtime" "$site"/support.js
echo "{\"pranchas\":$(ls "$site"/*.dc.html | wc -l | tr -d ' ')}"
