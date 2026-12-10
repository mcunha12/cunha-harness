#!/usr/bin/env python3
"""Estado do /dev: escrita atômica, checkpoints, pausa e fila."""
import collections
import copy
import datetime
import fnmatch
import json
import glob
import os
import re
import subprocess
import sys
import tempfile

def _now():
    return datetime.datetime.now().replace(microsecond=0).isoformat()


def atomic_write_json(path, data):
    folder = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        dir_fd = os.open(folder, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def append_jsonl(path, record):
    with open(path, "a") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def state_path(feature_dir):
    return os.path.join(feature_dir, "state.json")


def load(feature_dir):
    with open(state_path(feature_dir)) as f:
        return json.load(f)


def new_task_state():
    return {"status": "pending", "attempts": 0, "block_reason": None}


def init(feature_dir, feature, repos):
    os.makedirs(feature_dir, exist_ok=True)
    return {"feature": feature, "phase": "requirements", "repos": repos, "tasks": {}, "gates": {},
            "checkpoint": {"at": _now(), "note": "feature criada"}, "paused": None}


def _checkpoint(state, note):
    state["checkpoint"] = {"at": _now(), "note": note}
    return state


def set_baseline(state, failures):
    s = copy.deepcopy(state)
    s["baseline_failures"] = list(failures)
    return _checkpoint(s, f"baseline: {len(failures)} falha(s) que já existem na base")


def set_task_status(state, task, status, reason=None, snapshot=None):
    s = copy.deepcopy(state)
    ts = s["tasks"].setdefault(task, new_task_state())
    ts["status"] = status
    ts["block_reason"] = reason
    if status == "running":
        ts["attempts"] = ts.get("attempts", 0) + 1
        ts["snapshot"] = snapshot
    return _checkpoint(s, f"{task} {status}" + (f": {reason}" if reason else ""))


def set_gate_status(state, gate, status, report=None):
    s = copy.deepcopy(state)
    s["gates"][gate] = {"status": status, "report": report}
    return _checkpoint(s, f"{gate} {status}")


def set_phase(state, phase):
    s = copy.deepcopy(state)
    s["phase"] = phase
    return _checkpoint(s, f"fase: {phase}")


def set_closing(state, repo, info):
    s = copy.deepcopy(state)
    entry = s.setdefault("closing", {}).setdefault(repo, {})
    entry.update(info)
    entry["at"] = _now()
    return _checkpoint(s, f"fechamento {repo}: {entry.get('status')}")


REOPEN_ON_PAUSE = {"testing": "pending", "running": "tested"}


def pause(state, reason):
    s = copy.deepcopy(state)
    for ts in s["tasks"].values():
        if ts["status"] == "running":
            ts["status"] = "pending"
    # Testes finais e gate recomeçam na retomada; parados em "testing" ou "running", o agendador nunca os redispararia.
    for g in s["gates"].values():
        g["status"] = REOPEN_ON_PAUSE.get(g["status"], g["status"])
    s["paused"] = {"at": _now(), "reason": reason, "phase_before": s["phase"]}
    s["phase"] = "paused"
    return _checkpoint(s, f"pausada: {reason}")


def resume(state):
    s = copy.deepcopy(state)
    before = (s.get("paused") or {}).get("phase_before", "execution")
    s["phase"] = "execution" if before == "paused" else before
    s["paused"] = None
    return _checkpoint(s, "retomada")


def wait_for(state, dep_dir):
    s = copy.deepcopy(state)
    s["waits_for"] = dep_dir
    name = load(dep_dir).get("feature") or os.path.basename(os.path.normpath(dep_dir))
    return _checkpoint(s, f"na fila: espera {name}")


def is_ready(state):
    dep_dir = state.get("waits_for")
    if not dep_dir:
        return True
    try:
        return load(dep_dir).get("phase") == "done"
    except FileNotFoundError:
        return False


def _save(feature_dir, state):
    atomic_write_json(state_path(feature_dir), state)


MAX_QA_ROUNDS = 3
MAX_TASK_QA_ROUNDS = 2
KEPT_PREFIXES = ("confirmado", "rebaixado para MAJOR")


def _read_jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip()]


def _read_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def qa_round(feature_dir, scope):
    """Conta a rodada de QA de uma task ou do gate; devolve (rodada, erro)."""
    path = os.path.join(feature_dir, "qa-rounds.json")
    counts = _read_json(path) or {}
    limit = MAX_QA_ROUNDS if scope == "gate" else MAX_TASK_QA_ROUNDS
    n = counts.get(scope, 0) + 1
    # rodada acima do teto passa só com linha em decisions.jsonl: {"qa_round_ok": "<task|gate>", "rodada": N}
    allowed = any(d.get("qa_round_ok") == scope and d.get("rodada") == n for d in _read_jsonl(os.path.join(feature_dir, "decisions.jsonl")))
    if n > limit and not allowed:
        return n, f"{scope} já tem {n - 1} rodadas de QA, teto {limit}: mostre ao Marcelo cada check com a causa e grave a decisão {{\"qa_round_ok\": \"{scope}\", \"rodada\": {n}}}"
    counts[scope] = n
    atomic_write_json(path, counts)
    run_dir = os.path.join(feature_dir, "qa", f"{scope}-r{n}")
    os.makedirs(run_dir, exist_ok=True)
    return n, None


def _count_lines(path):
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return len([x for x in f.read().splitlines() if x.strip()])


def _git(path, *args):
    try:
        r = subprocess.run(["git", "-C", path, *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def _plan_tasks(feature_dir):
    return (_read_json(os.path.join(feature_dir, "plan.json")) or {}).get("tasks", [])


def _repo_entry(state, name=None):
    repos = state.get("repos") or []
    if isinstance(repos, dict):
        repos = [{"name": k, **v} for k, v in repos.items()]
    return next((r for r in repos if r.get("name") == name), repos[0] if repos else None)


def task_snapshot(feature_dir, state, task):
    plan_task = next((t for t in _plan_tasks(feature_dir) if t.get("id") == task), {})
    repo = _repo_entry(state, plan_task.get("repo"))
    if not repo:
        return None
    stash = _git(repo["path"], "stash", "list")
    if stash is None:
        return None
    return {"stash": stash, "branch": _git(repo["path"], "rev-parse", "--abbrev-ref", "HEAD")}


SELECTOR_RE = re.compile(r"data-(testid|tour|coach-[a-z-]+)(?:=\\*[\"']?([A-Za-z0-9_:.\-]+))?")


def missing_selectors(feature_dir, state, plan_task):
    steps = os.path.join(feature_dir, "tasks", plan_task["id"], "steps.json")
    repo = _repo_entry(state, plan_task.get("repo"))
    if not os.path.exists(steps) or not repo:
        return []
    with open(steps) as f:
        found = SELECTOR_RE.findall(f.read())
    missing = []
    for attr, value in dict.fromkeys(found):
        token = value or f"data-{attr}"
        # checkout do repo pode estar noutra branch (worktree da feature); procura na ref da feature
        ref = [repo["feature_branch"]] if repo.get("feature_branch") else []
        try:
            hit = subprocess.run(["git", "-C", repo["path"], "grep", "-q", "-F", "-e", token, *ref], capture_output=True, timeout=30).returncode
            if hit == 128 and ref:
                hit = subprocess.run(["git", "-C", repo["path"], "grep", "-q", "-F", "-e", token], capture_output=True, timeout=30).returncode
        except (OSError, subprocess.SubprocessError):
            return []
        if hit == 1:
            missing.append(token)
    return missing


def task_done_errors(feature_dir, state, task):
    errs = []
    plan_task = next((t for t in _plan_tasks(feature_dir) if t.get("id") == task), {})
    result = _read_json(os.path.join(feature_dir, "tasks", task, "result.json")) or {}
    if plan_task.get("has_ui"):
        # task de UI não roda QA: exige o grep de seletores; steps_run vem do QA em lote do orquestrador
        if "selectors_missing" not in result:
            errs.append(f"{task} tem UI e result.json sem `selectors_missing`: confira os seletores do steps.json com grep")
        elif result["selectors_missing"]:
            errs.append(f"{task}: `selectors_missing` não está vazio: {', '.join(map(str, result['selectors_missing'][:5]))}")
        failed = [x.get("step") for x in result.get("steps_run") or [] if not x.get("ok")]
        if failed:
            errs.append(f"{task}: `steps_run` com passo falho do QA em lote: {', '.join(map(str, failed[:5]))}")
    missing = missing_selectors(feature_dir, state, plan_task) if plan_task else []
    if missing:
        errs.append(f"{task}: seletor do steps.json sem ocorrência no código: {', '.join(missing[:5])}")
    before = (state["tasks"].get(task) or {}).get("snapshot")
    after = task_snapshot(feature_dir, state, task)
    if before and after and before != after:
        errs.append(f"{task}: `git stash list` ou ramo mudou durante a task: confira se o subagente mexeu em stash de outra sessão")
    return errs


def gate_passed_errors(feature_dir, state):
    errs = []
    repos = state.get("repos") or []
    if isinstance(repos, dict):
        repos = [{"name": k, "branch": v.get("feature_branch"), **v} for k, v in repos.items()]
    has_ui = any(t.get("has_ui") for t in _plan_tasks(feature_dir))
    qa = _read_json(os.path.join(feature_dir, "gate-qa.json"))
    if qa is None and has_ui:
        errs.append("falta gate-qa.json: a feature tem task de UI")
    if qa is not None:
        rounds = qa.get("rodadas")
        # extra rounds count only when Marcelo authorized them in decisions.jsonl
        authorized = qa.get("rodadas_autorizadas_marcelo") if any(
            d.get("origin") == "Marcelo" and "rodada" in d.get("decision", "")
            for d in _read_jsonl(os.path.join(feature_dir, "decisions.jsonl"))
        ) else None
        limit = max(MAX_QA_ROUNDS, authorized) if isinstance(authorized, int) else MAX_QA_ROUNDS
        if isinstance(rounds, int) and rounds > limit:
            errs.append(f"gate-qa.json tem {rounds} rodadas de QA, teto {MAX_QA_ROUNDS}: pare e mostre ao Marcelo")
        errs += _qa_commit_errors(qa.get("commit"), state, repos)
    agents = _count_lines(os.path.join(feature_dir, "gate-agents.jsonl"))
    gate_lines = _count_gate_cost_lines(feature_dir)
    if agents is None:
        errs.append("falta gate-agents.jsonl: registre cada agente do gate com `devstate.py gate-agent`")
    elif gate_lines < agents:
        errs.append(f"costs.jsonl tem {gate_lines} linhas `task: gate` para {agents} agentes do gate")
    errs += _ledger_errors(feature_dir, state)
    for repo in repos:
        for folder in ("reviews", "final-tests"):
            if not os.path.exists(os.path.join(feature_dir, folder, f"{repo['name']}.md")):
                errs.append(f"falta {folder}/{repo['name']}.md")
    return errs


def _qa_commit_errors(commit, state, repos):
    if not commit:
        return ["gate-qa.json sem `commit`: grave o HEAD testado pelo QA"]
    errs = []
    for repo in repos:
        tested = commit.get(repo["name"]) if isinstance(commit, dict) else (commit if len(repos) == 1 else None)
        if not tested:
            errs.append(f"gate-qa.json sem commit do repo {repo['name']}")
            continue
        head = _git(repo["path"], "rev-parse", repo.get("branch") or f"feat/{state['feature']}") or _git(repo["path"], "rev-parse", "HEAD")
        if head and not (head.startswith(tested) or tested.startswith(head)):
            errs.append(f"QA rodou no commit {tested[:8]} e o HEAD de {repo['name']} é {head[:8]}: rode o QA de novo")
    return errs


def _count_gate_cost_lines(feature_dir):
    path = os.path.join(feature_dir, "costs.jsonl")
    if not os.path.exists(path):
        return 0
    with open(path) as f:
        return sum(1 for x in f if x.strip() and json.loads(x).get("task") == "gate")


def _ledger_errors(feature_dir, state):
    verified = _read_json(os.path.join(feature_dir, "gate-verified.json"))
    if verified is None:
        return ["falta gate-verified.json: copie o verified.json do gate para a pasta da feature"]
    items = verified.get("findings", []) if isinstance(verified, dict) else verified
    expected = sum(1 for i in items if i.get("severity") in ("BLOCKER", "MAJOR") and str(i.get("verification", "confirmado")).startswith(KEPT_PREFIXES))
    home = os.environ.get("CODE_GUARD_HOME", os.path.expanduser("~/.claude/code-guard"))
    path = os.path.join(home, "ledger.jsonl")
    written = 0
    if os.path.exists(path):
        with open(path) as f:
            written = sum(1 for x in f if x.strip() and json.loads(x).get("feature") == state["feature"])
    if written < expected:
        return [f"ledger tem {written} linhas da feature para {expected} BLOCKER/MAJOR confirmados: rode `ledger.py append`"]
    return []


def close_cleaned_errors(state, repo):
    entry = (state.get("closing") or {}).get(repo, {})
    info = _repo_entry(state, repo)
    if not info or "github.com" not in (_git(info["path"], "remote", "get-url", "origin") or ""):
        return []
    sha = entry.get("merge_sha")
    if not sha:
        return [f"falta merge_sha em `close {repo}`: grave o commit de merge antes de cleaned"]
    try:
        r = subprocess.run(["gh", "run", "list", "--branch", "main", "--limit", "20", "--json", "workflowName,conclusion,headSha"],
                           cwd=info["path"], capture_output=True, text=True, timeout=60)
        runs = json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, ValueError, subprocess.SubprocessError):
        runs = None
    if runs is None:
        return ["`gh run list` falhou: confira CI e Deploy do commit de merge antes de cleaned"]
    latest = {}
    for x in runs:  # gh lista do mais novo ao mais antigo; o rerun vence a execução anterior
        if sha.startswith(x["headSha"][:7]):
            latest.setdefault(x["workflowName"], x)
    bad = [x for x in latest.values() if x["conclusion"] != "success"]
    return [f"{x['workflowName']} do commit {sha[:8]} está {x['conclusion'] or 'em andamento'}: avise o Marcelo, não limpe" for x in bad]


def status_report(feature_dir, state):
    lines = [f"fase: {state['phase']} | checkpoint {state['checkpoint']['at']}: {state['checkpoint']['note']}"]
    counts = {}
    for ts in state["tasks"].values():
        counts[ts["status"]] = counts.get(ts["status"], 0) + 1
    lines.append(f"tasks: {counts or 'nenhuma'} | gates: { {k: v['status'] for k, v in state['gates'].items()} or 'nenhum'}")
    reports = [os.path.join(feature_dir, "gate-review.md")] + glob.glob(os.path.join(feature_dir, "reviews", "*.md"))
    newest = max((os.path.getmtime(x) for x in reports if os.path.exists(x)), default=0)
    if newest > datetime.datetime.fromisoformat(state["checkpoint"]["at"]).timestamp():
        lines.append("AVISO: relatório do gate mais novo que o checkpoint: rode `gate-status <dir> final running`")
    return lines


def _allowed_models(feature_dir):
    path = os.path.join(feature_dir, "decisions.jsonl")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        rows = [json.loads(x) for x in f if x.strip()]
    return next((r["models"] for r in reversed(rows) if isinstance(r.get("models"), list)), None)


def cost_error(feature_dir, record):
    missing = [k for k in ("agent_role", "model", "task", "tokens", "duration_ms") if k not in record]
    if missing:
        return f"faltam campos {missing}"
    allowed = _allowed_models(feature_dir)
    if allowed and record["model"] not in allowed:
        return f"modelo {record['model']} fora da decisão do Marcelo em decisions.jsonl {allowed}"
    if record["tokens"] > 0 and record["duration_ms"] <= 0:
        return "duration_ms 0 com tokens: grave a duração do agente, não um total somado"
    path = os.path.join(feature_dir, "costs.jsonl")
    if os.path.exists(path):
        with open(path) as f:
            last = [x for x in f.read().splitlines() if x.strip()][-1:]
        if last and json.loads(last[0]) == record:
            return "linha idêntica à anterior"
    return None


DEFAULT_BUDGET_TOKENS = 6_800_000
# teto de arquivos por nota de complexidade, tabela "Notas do plano" de phase-2-planning.md
COMPLEXITY_MAX_FILES = ((1, 1), (2, 3), (3, 8), (4, 15))


def _tokens(row):
    return row.get("tokens") or 0


def _millions(tokens):
    return f"{tokens / 1e6:.1f} M".replace(".", ",")


def budget_warning(feature_dir):
    rows = _read_jsonl(os.path.join(feature_dir, "costs.jsonl"))
    if not rows:
        return None
    budget = (_read_json(os.path.join(feature_dir, "plan.json")) or {}).get("budget_tokens") or DEFAULT_BUDGET_TOKENS
    total = sum(_tokens(r) for r in rows)
    if total // budget == (total - _tokens(rows[-1])) // budget:
        return None
    by_agent = collections.Counter()
    for r in rows:
        by_agent[f"{r.get('agent_role')} {r.get('task')}"] += _tokens(r)
    top = ", ".join(f"{name} {_millions(tokens)}" for name, tokens in by_agent.most_common(3))
    return f"AVISO teto de tokens: a feature está em {_millions(total)}, teto {_millions(budget)}. Mais caros: {top}"


def complexity_from_files(count):
    return next((grade for grade, limit in COMPLEXITY_MAX_FILES if count <= limit), 5)


def calibration_record(feature_dir, state, task):
    plan_task = next((t for t in _plan_tasks(feature_dir) if t.get("id") == task), {})
    result = _read_json(os.path.join(feature_dir, "tasks", task, "result.json")) or {}
    planned = plan_task.get("files") or []
    changed = result.get("files_changed") or []
    task_costs = [r for r in _read_jsonl(os.path.join(feature_dir, "costs.jsonl")) if r.get("task") == task]
    return {"task": task, "model": plan_task.get("model"), "effort": plan_task.get("effort"),
            "model_final": task_costs[-1].get("model") if task_costs else None,
            "complexity": plan_task.get("complexity"), "complexity_real": complexity_from_files(len(changed)),
            "risk": plan_task.get("risk"), "has_ui": plan_task.get("has_ui"),
            "files_planned": len(planned), "files_changed": len(changed),
            "files_unplanned": [f for f in changed if not any(fnmatch.fnmatch(f, p) for p in planned)],
            "attempts": (state["tasks"].get(task) or {}).get("attempts"),
            "tokens": sum(_tokens(r) for r in task_costs),
            "duration_ms": sum(r.get("duration_ms") or 0 for r in task_costs), "at": _now()}


def record_calibration(feature_dir, state, task):
    path = os.path.join(feature_dir, "calibration.jsonl")
    if any(r.get("task") == task for r in _read_jsonl(path)):
        return
    append_jsonl(path, calibration_record(feature_dir, state, task))


USAGE ="""uso: devstate.py <op> <feature_dir> ...
  init <dir> <feature> <repos.json>
  task-status <dir> <task> <status> [reason]  (done grava previsto x real em calibration.jsonl)
  gate-status <dir> <gate> <status> [report]
  phase <dir> <requirements|planning|execution|done>
  pause <dir> <reason> | resume <dir>
  wait <dir> <dep_feature_dir> | ready <dir>  (exit 0 = pode começar)
  close <dir> <repo> <json>  (fechamento: mr, issues, status)
  baseline <dir> <json-list>  (testes que já falham na base)
  decision <dir> <json>  (com "models": [...] vale sobre a tabela de modelos) | cost <dir> <json>  (imprime AVISO ao cruzar o teto de tokens)
  gate-agent <dir> <agent_role>  (registra o agente do gate ao disparar)
  qa-round <dir> <task|gate>  (conta a rodada de QA e cria qa/<escopo>-r<N>/; task teto 2, gate teto 3)
  status <dir>  (leitura: fase, tasks, gates, avisos)"""


def main(argv):
    if len(argv) < 3:
        print(USAGE, file=sys.stderr)
        return 2
    op, target, args = argv[1], argv[2], argv[3:]
    if op == "init":
        with open(args[1]) as f:
            _save(target, init(target, args[0], json.load(f)))
        return 0
    if op == "cost":
        error = cost_error(target, json.loads(args[0]))
        if error:
            print(f"custo recusado: {error}", file=sys.stderr)
            return 2
    if op == "qa-round":
        n, error = qa_round(target, args[0])
        if error:
            print(f"rodada recusada: {error}", file=sys.stderr)
            return 2
        print(os.path.join(target, "qa", f"{args[0]}-r{n}"))
        return 0
    if op == "gate-agent":
        append_jsonl(os.path.join(target, "gate-agents.jsonl"), {"agent_role": args[0], "at": _now()})
        return 0
    if op in ("decision", "cost"):
        append_jsonl(os.path.join(target, "decisions.jsonl" if op == "decision" else "costs.jsonl"), json.loads(args[0]))
        warning = budget_warning(target) if op == "cost" else None
        if warning:
            print(warning)
        return 0
    state = load(target)
    if op == "ready":
        return 0 if is_ready(state) else 1
    if op == "status":
        print("\n".join(status_report(target, state)))
        return 0
    if op == "baseline":
        state = set_baseline(state, json.loads(args[0]))
    elif op == "task-status":
        errors = task_done_errors(target, state, args[0]) if args[1] == "done" else []
        if errors:
            print("\n".join(f"task recusada: {e}" for e in errors), file=sys.stderr)
            return 2
        if args[1] == "done":
            record_calibration(target, state, args[0])
        snapshot = task_snapshot(target, state, args[0]) if args[1] == "running" else None
        state = set_task_status(state, args[0], args[1], args[2] if len(args) > 2 else None, snapshot)
    elif op == "gate-status":
        errors = gate_passed_errors(target, state) if (args[0], args[1]) == ("final", "passed") else []
        if errors:
            print("\n".join(f"gate recusado: {e}" for e in errors), file=sys.stderr)
            return 2
        for folder in ("reviews", "final-tests"):
            os.makedirs(os.path.join(target, folder), exist_ok=True)
        state = set_gate_status(state, args[0], args[1], args[2] if len(args) > 2 else None)
    elif op == "close":
        info = json.loads(args[1])
        errors = close_cleaned_errors(state, args[0]) if info.get("status") == "cleaned" else []
        if errors:
            print("\n".join(f"fechamento recusado: {e}" for e in errors), file=sys.stderr)
            return 2
        state = set_closing(state, args[0], info)
    elif op == "phase":
        state = set_phase(state, args[0])
    elif op == "pause":
        state = pause(state, args[0] if args else "stop")
    elif op == "resume":
        state = resume(state)
    elif op == "wait":
        state = wait_for(state, args[0])
    else:
        print(USAGE, file=sys.stderr)
        return 2
    _save(target, state)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
