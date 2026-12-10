#!/bin/bash
# Uso: qa_chrome.sh <up|status|down>. JSON com "cdp" para `agent-browser --cdp`: só a reserva headless na 9333, nunca o Chrome do Marcelo.
port="${QA_CHROME_PORT:-9333}"
dir="$HOME/.claude/qa/chrome"
pidf="$dir/chrome.pid"
bin=$(ls -d "$HOME"/.agent-browser/browsers/chrome-*/"Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing" 2>/dev/null | sort -V | tail -1)
open_port() { nc -z -G 1 127.0.0.1 "$1" >/dev/null 2>&1; }

case "${1:-status}" in
  up|status)
    if open_port "$port"; then printf '{"ok":true,"modo":"headless","cdp":"%s"}\n' "$port"; exit 0; fi
    if [ "${1:-status}" = status ]; then echo '{"ok":false,"erro":"reserva headless fechada"}'; exit 1; fi
    [ -x "$bin" ] || { echo '{"ok":false,"erro":"Chrome for Testing ausente; rode: agent-browser install"}'; exit 1; }
    mkdir -p "$dir/profile"
    nohup "$bin" --headless --remote-debugging-port="$port" --user-data-dir="$dir/profile" \
      --no-first-run --no-default-browser-check --hide-scrollbars --mute-audio about:blank >"$dir/chrome.log" 2>&1 &
    echo $! >"$pidf"
    for _ in $(seq 1 50); do open_port "$port" && break; sleep 0.2; done
    open_port "$port" || { echo '{"ok":false,"erro":"reserva headless nao abriu a porta; ver ~/.claude/qa/chrome/chrome.log"}'; exit 1; }
    nohup "$0" watch >/dev/null 2>&1 &
    printf '{"ok":true,"modo":"headless","cdp":"%s"}\n' "$port" ;;
  watch)
    # Fecha a reserva após 10 min sem daemon do agent-browser ligado nela, ou após 6 h.
    idle=0; start=$(date +%s)
    while open_port "$port"; do
      if ps eww -Ao command | grep -q "[a]gent-browser-darwin.*AGENT_BROWSER_CDP=$port\b"; then idle=0; else idle=$((idle+60)); fi
      [ "$idle" -ge 600 ] || [ $(( $(date +%s) - start )) -ge 21600 ] && { "$0" down >/dev/null; exit 0; }
      sleep 60
    done ;;
  down)
    pid=$(cat "$pidf" 2>/dev/null)
    [ -n "$pid" ] && kill "$pid" 2>/dev/null
    for _ in $(seq 1 25); do open_port "$port" || break; sleep 0.2; done
    rm -f "$pidf"
    open_port "$port" && { echo '{"ok":false,"erro":"reserva headless continua de pe"}'; exit 1; }
    echo '{"ok":true,"parado":true}' ;;
  *) echo "uso: qa_chrome.sh <up|status|down>" >&2; exit 2 ;;
esac
