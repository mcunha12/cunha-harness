#!/bin/bash
# Uso: qa_chrome.sh <up|status|down>. JSON com "cdp" para `agent-browser --cdp`: seu Chrome já aberto com depuração remota, ou a reserva headless na 9333.
case "$(uname -s)" in
  Darwin) user_dir="$HOME/Library/Application Support/Google/Chrome" ;;
  *) user_dir="$HOME/.config/google-chrome" ;;
esac
user_dir="${QA_CHROME_USER_DIR:-$user_dir}"
port="${QA_CHROME_PORT:-9333}"
dir="$HOME/.claude/qa/chrome"
pidf="$dir/chrome.pid"
bin=$(ls -d "$HOME"/.agent-browser/browsers/chrome-*/"Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing" "$HOME"/.agent-browser/browsers/chrome-*/chrome-linux64/chrome 2>/dev/null | sort | tail -1)
open_port() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; }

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
    if [ "${1:-status}" = status ]; then echo '{"ok":false,"erro":"nenhum Chrome de QA aberto"}'; exit 1; fi
    [ -x "$bin" ] || { echo '{"ok":false,"erro":"Chrome sem depuracao remota e Chrome for Testing ausente; rode: agent-browser install"}'; exit 1; }
    mkdir -p "$dir/profile"
    nohup "$bin" --headless --remote-debugging-port="$port" --user-data-dir="$dir/profile" \
      --no-first-run --no-default-browser-check --hide-scrollbars --mute-audio about:blank >"$dir/chrome.log" 2>&1 &
    echo $! >"$pidf"
    for _ in $(seq 1 50); do open_port "$port" && break; sleep 0.2; done
    open_port "$port" || { echo '{"ok":false,"erro":"Chrome reserva nao abriu a porta; ver ~/.claude/qa/chrome/chrome.log"}'; exit 1; }
    printf '{"ok":true,"modo":"headless","cdp":"%s","aviso":"seu Chrome esta sem depuracao remota (chrome://inspect/#remote-debugging); reserva headless aberta"}\n' "$port" ;;
  down)
    # Fecha só a reserva headless; o seu Chrome nunca é fechado por aqui.
    pid=$(cat "$pidf" 2>/dev/null)
    [ -n "$pid" ] && kill "$pid" 2>/dev/null
    for _ in $(seq 1 25); do open_port "$port" || break; sleep 0.2; done
    rm -f "$pidf"
    open_port "$port" && { echo '{"ok":false,"erro":"reserva headless continua de pe"}'; exit 1; }
    echo '{"ok":true,"parado":true}' ;;
  *) echo "uso: qa_chrome.sh <up|status|down>" >&2; exit 2 ;;
esac
