#!/usr/bin/env python3
"""Vigia das tasks running do /dev: sai com 3 quando uma task passa do teto sem atividade."""
import argparse
import hashlib
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import devstate  # noqa: E402

STALLED_EXIT = 3
OPEN_STATUSES = ("pending", "running")


def task_workdir(feature_dir, state, task):
    plan_task = next((t for t in devstate._plan_tasks(feature_dir) if t.get("id") == task), {})
    repo = devstate._repo_entry(state, plan_task.get("repo"))
    if not repo:
        return None
    branch_line = f"branch refs/heads/dev/{state['feature']}/{task}"
    path = None
    for line in (devstate._git(repo["path"], "worktree", "list", "--porcelain") or "").splitlines():
        if line.startswith("worktree "):
            path = line[len("worktree "):]
        elif line == branch_line:
            return path
    return repo["path"]


def _status_paths(workdir):
    try:
        raw = subprocess.run(["git", "-C", workdir, "status", "--porcelain=v1", "-z", "--untracked-files=all"],
                             capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return "", []
    entries = raw.split("\0")
    paths, skip_next = [], False
    for entry in entries:
        if skip_next or len(entry) < 4:
            skip_next = False
            continue
        # rename e cópia trazem o caminho antigo na entrada seguinte
        skip_next = entry[0] in "RC"
        paths.append(entry[3:])
    return raw, paths


def fingerprint(workdir):
    raw, paths = _status_paths(workdir)
    digest = hashlib.sha1((devstate._git(workdir, "rev-parse", "HEAD") or "").encode())
    digest.update(raw.encode())
    for path in paths:
        try:
            st = os.stat(os.path.join(workdir, path))
            digest.update(f"{path}:{st.st_mtime_ns}:{st.st_size}".encode())
        except OSError:
            digest.update(f"{path}:gone".encode())
    return digest.hexdigest()


def _cwds_from_lsof(pids):
    try:
        out = subprocess.run(["lsof", "-a", "-d", "cwd", "-Fn", "-p", ",".join(pids)],
                             capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [line[1:] for line in out.splitlines() if line.startswith("n")]


def heavy_lock_cwds():
    try:
        pids = subprocess.run(["pgrep", "-f", "heavy_lock.sh"], capture_output=True, text=True, timeout=10).stdout.split()
    except (OSError, subprocess.SubprocessError):
        return []
    if not pids:
        return []
    if os.path.isdir("/proc/self"):
        cwds = []
        for pid in pids:
            try:
                cwds.append(os.readlink(f"/proc/{pid}/cwd"))
            except OSError:
                continue
        return [os.path.realpath(c) for c in cwds]
    return [os.path.realpath(c) for c in _cwds_from_lsof(pids)]


def _inside(cwds, workdir):
    root = os.path.realpath(workdir)
    return any(c == root or c.startswith(root + os.sep) for c in cwds)


def _stalled_tasks(feature_dir, state, seen, now_s, stall_s):
    stalled, cwds = [], None
    for task, task_state in state["tasks"].items():
        if task_state["status"] != "running":
            continue
        workdir = task_workdir(feature_dir, state, task)
        if not workdir:
            continue
        cwds = heavy_lock_cwds() if cwds is None else cwds
        key, mark = (task, task_state.get("attempts")), fingerprint(workdir)
        if key not in seen or seen[key][0] != mark or _inside(cwds, workdir):
            seen[key] = (mark, now_s)
        elif now_s - seen[key][1] >= stall_s:
            idle_min = int((now_s - seen[key][1]) // 60)
            stalled.append(f"PARADA {task}: {idle_min} min sem arquivo alterado, sem commit e sem heavy_lock em {workdir}")
    return stalled


def watch(feature_dir, stall_s, poll_s, clock=time.monotonic, sleep=time.sleep, max_polls=None):
    seen, polls, idle_since_s = {}, 0, None
    while max_polls is None or polls < max_polls:
        state = devstate.load(feature_dir)
        statuses = [t["status"] for t in (state.get("tasks") or {}).values()]
        if state.get("phase") != "execution" or not any(s in OPEN_STATUSES for s in statuses):
            return 0, []
        now_s = clock()
        # sem task running por um teto inteiro: feature abandonada ou em QA; o orquestrador relança o vigia
        idle_since_s = None if "running" in statuses else (now_s if idle_since_s is None else idle_since_s)
        if idle_since_s is not None and now_s - idle_since_s >= stall_s:
            return 0, []
        stalled = _stalled_tasks(feature_dir, state, seen, now_s, stall_s)
        if stalled:
            return STALLED_EXIT, stalled
        polls += 1
        sleep(poll_s)
    return None, []


def main(argv=None):
    parser = argparse.ArgumentParser(description="Vigia as tasks running de uma feature do /dev.")
    parser.add_argument("feature_dir")
    parser.add_argument("--stall-min", type=float, default=20)
    parser.add_argument("--poll-s", type=float, default=60)
    args = parser.parse_args(argv)
    code, lines = watch(args.feature_dir, args.stall_min * 60, args.poll_s)
    for line in lines:
        print(line)
    return code


if __name__ == "__main__":
    sys.exit(main())
