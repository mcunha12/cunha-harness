#!/usr/bin/env bash
# Roda um comando pesado só quando o slot do tipo está livre: build (tsc, lint, testes, build) ou qa (servidor e navegador).
set -u
USAGE="uso: heavy_lock.sh [--kind build|qa] <comando> [args...]"
KIND=build
if [ "${1:-}" = "--kind" ]; then
  KIND="${2:-}"
  shift 2 2>/dev/null || { echo "$USAGE" >&2; exit 2; }
fi
case "$KIND" in build|qa) ;; *) echo "$USAGE" >&2; exit 2 ;; esac
DIR="${DEV_HEAVY_DIR:-$HOME/.claude/dev/heavy}/$KIND"
SLOTS="${DEV_HEAVY_SLOTS:-1}"
STALE_SECONDS=10
# teto de duração do comando; ao estourar, mata o grupo inteiro e libera o slot
case "$KIND" in qa) DEF_MAX=900 ;; *) DEF_MAX=1200 ;; esac
MAX_SECONDS="${HEAVY_MAX_SECONDS:-$DEF_MAX}"
mkdir -p "$DIR"
[ "$#" -eq 0 ] && { echo "$USAGE" >&2; exit 2; }
held=""
child=""

# arquivo que sumiu entre a checagem e o stat conta como recente: outro processo pode ter acabado de recriar
age() { echo $(( $(date +%s) - $(stat -f %m "$1" 2>/dev/null || stat -c %Y "$1" 2>/dev/null || date +%s) )); }

slot_alive() {
  # o arquivo pid guarda o wrapper e o filho; o slot vive enquanto qualquer um viver
  local p pids
  pids=$(cat "$1/pid" 2>/dev/null)
  # pid ilegível ou vazio é slot em troca de dono: conta como vivo
  [ -z "$pids" ] && return 0
  for p in $pids; do
    # zumbi responde ao kill -0 mas já morreu
    kill -0 "$p" 2>/dev/null && ! ps -o stat= -p "$p" 2>/dev/null | grep -q '^Z' && return 0
  done
  return 1
}

reclaim() {
  local slot="$1" mutex="$DIR/.reclaim"
  if ! mkdir "$mutex" 2>/dev/null; then
    [ "$(age "$mutex")" -gt "$STALE_SECONDS" ] && rm -rf "$mutex"
    return
  fi
  if [ -f "$slot/pid" ]; then
    slot_alive "$slot" || rm -rf "$slot"
  elif [ -d "$slot" ] && [ "$(age "$slot")" -gt "$STALE_SECONDS" ]; then
    rm -rf "$slot"
  fi
  rmdir "$mutex" 2>/dev/null
}

release() { [ -n "$held" ] && rm -rf "$held"; }
kill_group() {
  [ -z "$child" ] && return
  kill -TERM -- "-$child" 2>/dev/null || kill -TERM "$child" 2>/dev/null
  sleep 5
  kill -KILL -- "-$child" 2>/dev/null
}
on_signal() {
  kill_group
  exit 143
}
trap release EXIT
trap on_signal TERM INT

while [ -z "$held" ]; do
  for i in $(seq 1 "$SLOTS"); do
    slot="$DIR/slot-$i"
    [ -d "$slot" ] && reclaim "$slot"
    if mkdir "$slot" 2>/dev/null; then
      echo $$ > "$slot/pid.tmp" && mv "$slot/pid.tmp" "$slot/pid"
      held="$slot"
      break
    fi
  done
  [ -z "$held" ] && sleep 2
done
# job control dá ao filho um grupo próprio, para o watchdog matar servidor e navegador junto
set -m
"$@" <&0 &
child=$!
set +m
echo "$$ $child" > "$held/pid.tmp" && mv "$held/pid.tmp" "$held/pid"
( trap - TERM INT EXIT; sleep "$MAX_SECONDS"; kill -0 "$child" 2>/dev/null && { echo "heavy_lock: $KIND passou de ${MAX_SECONDS}s; matando o grupo $child" >&3; kill -TERM -- "-$child" 2>/dev/null; sleep 5; kill -KILL -- "-$child" 2>/dev/null; } ) 3>&2 2>/dev/null &
watchdog=$!; disown "$watchdog" 2>/dev/null
wait "$child"
rc=$?
pkill -P "$watchdog" 2>/dev/null; kill "$watchdog" 2>/dev/null
exit $rc
