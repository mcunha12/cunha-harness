#!/usr/bin/env bash
# Vigia um MR/PR até o merge com CI verde; rode em background. Saída: 0 mergeado+verde, 3 fechado sem merge, 4 CI vermelho, 6 Deploy não verde, 2 uso.
set -u
USAGE="uso: mr_scout.sh <repo_path> <mr_number> [intervalo_s=300]"
REPO="${1:-}"; MR="${2:-}"; EVERY="${3:-300}"
[ -z "$REPO" ] || [ -z "$MR" ] && { echo "$USAGE" >&2; exit 2; }
cd "$REPO" || exit 2
HOST=gitlab
git remote get-url origin | grep -q github.com && HOST=github

state() {
  if [ "$HOST" = github ]; then
    gh pr view "$MR" --json state,mergeCommit -q '.state + " " + (.mergeCommit.oid // "")'
  else
    glab mr view "$MR" -F json | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d["state"].upper(), d.get("merge_commit_sha") or d.get("squash_commit_sha") or "")'
  fi
}

ci() {
  local sha="$1"
  if [ "$HOST" = github ]; then
    gh api "repos/{owner}/{repo}/commits/$sha/check-runs" -q '[.check_runs[].conclusion] | if length==0 then "none" elif any(.==null) then "running" elif all(.=="success" or .=="skipped" or .=="neutral") then "success" else "failed" end'
  else
    glab ci list -F json 2>/dev/null | python3 -c "import json,sys; p=[x for x in json.load(sys.stdin) if x.get('sha')=='$sha']; s=p[0]['status'] if p else 'none'; print({'success':'success','failed':'failed','canceled':'failed'}.get(s, 'running' if p else 'none'))"
  fi
}

# GitHub: runs do commit de merge; o Deploy VPS pode nascer depois do CI
runs() { gh run list --commit "$1" --json databaseId,workflowName,conclusion,status,startedAt,updatedAt 2>/dev/null; }

# Causa de um run cancelado ou falho: job, etapa e minutos
cause() {
  runs "$1" | python3 -c "
import json,sys,datetime as d
for r in json.load(sys.stdin):
    if r['conclusion'] in ('cancelled','failure','timed_out'):
        print('run', r['databaseId'], r['workflowName'], r['conclusion'], end=': ')
        a=d.datetime.fromisoformat(r['startedAt'].replace('Z','+00:00')); b=d.datetime.fromisoformat(r['updatedAt'].replace('Z','+00:00'))
        print(round((b-a).total_seconds()/60,1), 'min')
" ; for id in $(runs "$1" | python3 -c "import json,sys; print(' '.join(str(r['databaseId']) for r in json.load(sys.stdin) if r['conclusion'] in ('cancelled','failure','timed_out')))"); do
    gh run view "$id" --json jobs -q '.jobs[] | select(.conclusion=="cancelled" or .conclusion=="failure") | .name as $n | .steps[] | select(.conclusion=="cancelled" or .conclusion=="failure") | "job \($n), etapa \(.name), \(.startedAt) a \(.completedAt)"' 2>/dev/null
  done
}

# Deploy do commit de merge: ok, wait ou bad
deploy_state() {
  [ "$HOST" = github ] || { echo ok; return; }
  runs "$1" | python3 -c "
import json,sys
d=[r for r in json.load(sys.stdin) if 'deploy' in r['workflowName'].lower()]
if not d: print('none')
elif any(r['status']!='completed' for r in d): print('wait')
elif all(r['conclusion']=='success' for r in d): print('ok')
else: print('bad', ' '.join(r['workflowName']+'='+r['conclusion'] for r in d if r['conclusion']!='success'))
"
}

none_seen=0
deploy_none=0
while true; do
  read -r st sha <<<"$(state 2>/dev/null)"
  case "$st" in
    CLOSED) echo "fechado sem merge"; exit 3 ;;
    MERGED)
      c="$(ci "$sha" 2>/dev/null)"
      echo "$(date +%H:%M) mergeado $sha ci=$c"
      [ "$c" = failed ] && { [ "$HOST" = github ] && cause "$sha"; exit 4; }
      if [ "$c" = success ]; then
        read -r ds detail <<<"$(deploy_state "$sha")"
        echo "$(date +%H:%M) deploy=$ds $detail"
        [ "$ds" = ok ] && exit 0
        [ "$ds" = bad ] && exit 6
        if [ "$ds" = none ]; then deploy_none=$((deploy_none+1)); [ "$deploy_none" -ge 3 ] && exit 0; fi
      fi
      # repo sem pipeline no merge: 3 leituras seguidas sem pipeline contam como verde
      if [ "$c" = none ]; then none_seen=$((none_seen+1)); [ "$none_seen" -ge 3 ] && exit 0; fi ;;
  esac
  sleep "$EVERY"
done
