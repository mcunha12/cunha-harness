#!/bin/bash
# Uso: qa_chrome.sh <up|status|down>. JSON com "cdp" para `agent-browser --cdp`: o Chrome do Marcelo já aberto, ou a reserva headless na 9333.
user_dir="$HOME/Library/Application Support/Google/Chrome"
port="${QA_CHROME_PORT:-9333}"
dir="$HOME/.claude/qa/chrome"
pidf="$dir/chrome.pid"
bin=$(ls -d "$HOME"/.agent-browser/browsers/chrome-*/"Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing" 2>/dev/null | sort -V | tail -1)
open_port() { nc -z -G 1 127.0.0.1 "$1" >/dev/null 2>&1; }

user_cdp() {
  local f="$user_dir/DevToolsActivePort" p path
  [ -f "$f" ] || return 1
  p=$(sed -n 1p "$f"); path=$(sed -n 2p "$f")
  [ -n "$p" ] && open_port "$p" || return 1
  echo "ws://127.0.0.1:$p$path"
}

case "${1:-status}" in
  up|status)
    if cdp=$(user_cdp); then printf '{"ok":true,"modo":"seu-chrome","cdp":"%s"}\n' "$cdp"; exit 0; fi
    if open_port "$port"; then printf '{"ok":true,"modo":"headless","cdp":"%s"}\n' "$port"; exit 0; fi
    if [ "$1" = status ]; then echo '{"ok":false,"erro":"nenhum Chrome de QA aberto"}'; exit 1; fi
    [ -x "$bin" ] || { echo '{"ok":false,"erro":"Chrome do Marcelo sem depuracao remota e Chrome for Testing ausente"}'; exit 1; }
    mkdir -p "$dir/profile"
    nohup "$bin" --headless --remote-debugging-port="$port" --user-data-dir="$dir/profile" \
      --no-first-run --no-default-browser-check --hide-scrollbars --mute-audio about:blank >"$dir/chrome.log" 2>&1 &
    echo $! >"$pidf"
    for _ in $(seq 1 50); do open_port "$port" && break; sleep 0.2; done
    open_port "$port" || { echo '{"ok":false,"erro":"Chrome reserva nao abriu a porta; ver ~/.claude/qa/chrome/chrome.log"}'; exit 1; }
    nohup "$0" watch >/dev/null 2>&1 &
    printf '{"ok":true,"modo":"headless","cdp":"%s","aviso":"Chrome do Marcelo sem depuracao remota; reserva headless aberta"}\n' "$port" ;;
  watch)
    # Fecha a reserva após 10 min sem daemon do agent-browser ligado nela, ou após 6 h.
    idle=0; start=$(date +%s)
    while open_port "$port"; do
      if ps eww -Ao command | grep -q "[a]gent-browser-darwin.*AGENT_BROWSER_CDP=$port\b"; then idle=0; else idle=$((idle+60)); fi
      [ "$idle" -ge 600 ] || [ $(( $(date +%s) - start )) -ge 21600 ] && { "$0" down >/dev/null; exit 0; }
      sleep 60
    done ;;
  down)
    # Fecha só a reserva headless; o Chrome do Marcelo nunca é fechado por aqui.
    pid=$(cat "$pidf" 2>/dev/null)
    [ -n "$pid" ] && kill "$pid" 2>/dev/null
    for _ in $(seq 1 25); do open_port "$port" || break; sleep 0.2; done
    rm -f "$pidf"
    open_port "$port" && { echo '{"ok":false,"erro":"reserva headless continua de pe"}'; exit 1; }
    echo '{"ok":true,"parado":true}' ;;
  *) echo "uso: qa_chrome.sh <up|status|down>" >&2; exit 2 ;;
esac
