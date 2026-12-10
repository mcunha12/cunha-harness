#!/bin/bash
# Uso: roteiro-canvas.sh <pasta servida em 127.0.0.1:QA_PORT> <pasta de saída> [filtro1,filtro2]. Um screenshot por prancha no tamanho do canvas.json.
set -u
src="$1"; out="$2"; filtro="${3:-}"
port="${QA_PORT:-8766}"; cdp="${QA_CDP:-9333}"; sess="${QA_SESSION:-qa-canvas}"
mkdir -p "$out"
curl -sf -o /dev/null "http://127.0.0.1:$port/canvas.json" || { echo "{\"erro\":\"servidor fora do ar em 127.0.0.1:$port\"}"; exit 1; }
python3 - "$src/canvas.json" "$filtro" <<'PY' > "$out/.lista"
import json, sys
idx = json.load(open(sys.argv[1])); fs = [x for x in sys.argv[2].split(',') if x]
for name in idx["order"]:
    b = idx["boards"][name]
    if fs and not any(x in name for x in fs): continue
    print(name, b["w"], b["h"])
PY
[ -s "$out/.lista" ] || { echo "{\"erro\":\"filtro sem prancha: $filtro\"}"; exit 1; }
ab() { agent-browser --session "$sess" --cdp "$cdp" "$@"; }
tam() { python3 -c 'import struct,sys;print(*struct.unpack(">II",open(sys.argv[1],"rb").read(24)[16:24]))' "$1" 2>/dev/null; }
ab tab new --label canvas "about:blank" >/dev/null 2>&1 || true
ab tab canvas >/dev/null
ok=0; falha=0
while read -r name w h; do
  png="$out/${name%.dc.html}.png"
  ab set viewport "$w" "$h" >/dev/null
  ab open "http://127.0.0.1:$port/$name" >/dev/null
  if ab wait --fn "location.pathname.endsWith('/$name') && document.fonts && document.fonts.status==='loaded' && document.body.innerText.length>20" --timeout 10000 >/dev/null 2>&1; then
    ab screenshot "$png" >/dev/null
    t=$(tam "$png")
    if [ "$t" = "$w $h" ]; then
      ok=$((ok+1))
      erros=$(ab errors 2>/dev/null | grep -v '^✓' | head -3)
      [ -n "$erros" ] && echo "{\"prancha\":\"$name\",\"erros\":$(printf '%s' "$erros" | python3 -c 'import json,sys;print(json.dumps(sys.stdin.read()))')}"
    else
      falha=$((falha+1)); mv -f "$png" "${png%.png}-FALHA.png" 2>/dev/null
      echo "{\"prancha\":\"$name\",\"status\":\"fail\",\"esperado\":\"$w $h\",\"png\":\"$t\"}"
    fi
  else
    falha=$((falha+1)); ab screenshot "${png%.png}-FALHA.png" >/dev/null
    echo "{\"prancha\":\"$name\",\"status\":\"fail\"}"
  fi
done < "$out/.lista"
ab tab close canvas >/dev/null 2>&1
echo "{\"ok\":$ok,\"falha\":$falha}"
[ "$falha" -eq 0 ]
