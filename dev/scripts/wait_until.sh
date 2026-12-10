#!/usr/bin/env bash
# Usage: wait_until.sh --max <seconds> [--every <seconds>] -- <condition command...>
set -u

max=""
every=10
while [ $# -gt 0 ]; do
  case "$1" in
    --max) max="$2"; shift 2 ;;
    --every) every="$2"; shift 2 ;;
    --) shift; break ;;
    *) echo "wait_until: unknown argument $1" >&2; exit 2 ;;
  esac
done

if [ -z "$max" ] || [ $# -eq 0 ]; then
  echo "wait_until: --max <seconds> and a condition after -- are required" >&2
  exit 2
fi

case "$max$every" in
  *[!0-9]*) echo "wait_until: --max and --every take whole seconds" >&2; exit 2 ;;
esac

start=$(date +%s)
while :; do
  if "$@" >/dev/null 2>&1; then
    echo "OK after $(( $(date +%s) - start ))s"
    exit 0
  fi
  if [ $(( $(date +%s) - start )) -ge "$max" ]; then
    echo "TIMEOUT after ${max}s: $*"
    exit 124
  fi
  sleep "$every"
done
