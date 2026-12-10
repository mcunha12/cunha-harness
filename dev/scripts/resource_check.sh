#!/bin/bash
# Uso: resource_check.sh <worker|branch|worktree|build|qa>. Sai 0 = liberado, 1 = sem recurso. Imprime JSON.
kind="${1:-worker}"
page=$(sysctl -n hw.pagesize)
read free inactive spec purge < <(vm_stat | awk -F: '/Pages free/{f=$2}/Pages inactive/{i=$2}/Pages speculative/{s=$2}/Pages purgeable/{p=$2}END{gsub(/[ .]/,"",f);gsub(/[ .]/,"",i);gsub(/[ .]/,"",s);gsub(/[ .]/,"",p);print f,i,s,p}')
avail_mb=$(( (free + inactive + spec + purge) * page / 1048576 ))
total_mb=$(( $(sysctl -n hw.memsize) / 1048576 ))
swap_used_mb=$(sysctl -n vm.swapusage | awk '{for(i=1;i<=NF;i++) if($i=="used") {v=$(i+2); sub(/M/,"",v); print int(v)}}')
claude_sessions=$(ps -axo command | grep -cE '^(\S*/)?claude( |$)')
next_servers=$(pgrep -f 'next-server|next start|next dev' | wc -l | tr -d ' ')
# O Chrome de QA (qa_chrome.sh) e seus filhos ficam fora da conta: ele fica aberto de proposito entre roteiros.
qa_pid=$(cat "$HOME/.claude/qa/chrome/chrome.pid" 2>/dev/null)
chromes=$(pgrep -f 'Chrome.*--headless|chrome-headless' | while read -r p; do [ -n "$qa_pid" ] && { [ "$p" = "$qa_pid" ] || [ "$(ps -o ppid= -p "$p" | tr -d ' ')" = "$qa_pid" ]; } || echo "$p"; done | wc -l | tr -d ' ')
case "$kind" in
  build|qa)
    root=$(git rev-parse --show-toplevel 2>/dev/null || pwd)
    # Next.js pede 2500; Vite mediu 950 MB de pico no build (painel-de-bordo, 16/11/2026)
    if ls "$root"/next.config.* >/dev/null 2>&1; then need=2500; else need=1500; fi ;;
  worker|worktree) need=1200 ;;
  branch) need=0 ;;
  *) need=1200 ;;
esac
ok=1
reason="ok"
[ "$avail_mb" -lt "$need" ] && ok=0 && reason="RAM livre ${avail_mb} MB < ${need} MB"
if [ "$kind" = qa ] || [ "$kind" = build ]; then
  [ "$next_servers" -gt 0 ] && ok=0 && reason="$reason; next-server já rodando ($next_servers)"
  [ "$kind" = qa ] && [ "$chromes" -gt 0 ] && ok=0 && reason="$reason; Chrome headless já rodando ($chromes)"
fi
# Teto de swap 6 GB: Marcelo, 17/11/2026.
[ "${swap_used_mb:-0}" -gt 6000 ] && [ "$kind" != branch ] && ok=0 && reason="$reason; swap ${swap_used_mb} MB em uso"
printf '{"kind":"%s","ok":%s,"avail_mb":%s,"need_mb":%s,"total_mb":%s,"swap_used_mb":%s,"claude_sessions":%s,"next_servers":%s,"headless_chromes":%s,"reason":"%s"}\n' \
  "$kind" "$([ $ok = 1 ] && echo true || echo false)" "$avail_mb" "$need" "$total_mb" "${swap_used_mb:-0}" "$claude_sessions" "$next_servers" "$chromes" "$reason"
[ $ok = 1 ]
