#!/usr/bin/env python3
# Causa da falha: app | roteiro | carga. Retest: step_end com "retest": true, rodado solo no fim da rodada.
# Uso: qa_events.py plan <run_dir> <plan.json> | event <run_dir> <json> | status <run_dir> [--stall-s 60]
import json, sys, time, os

CAUSAS = ("app", "roteiro", "carga")

def _path(d, name): return os.path.join(d, name)

def _now(): return round(time.time(), 3)

def plan(d, plan_file):
    os.makedirs(d, exist_ok=True)
    p = json.load(open(plan_file))
    for k in ("escopo", "fora_do_escopo", "checks"):
        if k not in p: sys.exit(f"plan sem campo {k}")
    for c in p["checks"]:
        if not {"id", "viewport"} <= c.keys(): sys.exit(f"check sem id/viewport: {c}")
    json.dump(p, open(_path(d, "qa-plan.json"), "w"), ensure_ascii=False, indent=1)
    event(d, json.dumps({"type": "run_start", "total": len(p["checks"])}))

def _sanitize_telemetry(e):
    if isinstance(e.get("console_errors"), list):
        e["console_errors"] = [str(x)[:300] for x in e["console_errors"][:5]]
    if isinstance(e.get("failed_requests"), list):
        clean = []
        for req in e["failed_requests"][:5]:
            if isinstance(req, dict):
                clean.append({
                    "method": str(req.get("method", ""))[:12],
                    "path": str(req.get("path", req.get("url", ""))).split("?", 1)[0][:200],
                    "status": req.get("status"),
                })
        e["failed_requests"] = clean


def event(d, raw):
    e = json.loads(raw)
    if e.get("type") not in ("run_start", "step_start", "step_end", "checkpoint", "blocked", "run_end"):
        sys.exit(f"tipo inválido: {e.get('type')}")
    if e.get("causa") is not None and e["causa"] not in CAUSAS:
        sys.exit(f"causa inválida: {e['causa']} (use {'|'.join(CAUSAS)})")
    _sanitize_telemetry(e)
    e.setdefault("ts", _now())
    with open(_path(d, "qa-events.jsonl"), "a") as f: f.write(json.dumps(e, ensure_ascii=False) + "\n")

def status(d, stall_s):
    p = json.load(open(_path(d, "qa-plan.json")))
    evs = [json.loads(l) for l in open(_path(d, "qa-events.jsonl")) if l.strip()]
    now = _now()
    start = next((e["ts"] for e in evs if e["type"] == "run_start"), now)
    running, done, first_fail = {}, {}, {}
    for e in evs:
        k = f'{e.get("id")}@{e.get("viewport")}'
        if e["type"] == "step_start": running[k] = e["ts"]
        if e["type"] == "step_end":
            running.pop(k, None); done[k] = e
            if not e.get("ok") and not e.get("retest"): first_fail.setdefault(k, e)
    # instável: falhou na rodada e passou no retest solo; a causa é carga
    unstable = [{"check": k, "causa": "carga", "ms_falha": first_fail[k].get("ms")} for k, v in done.items() if v.get("ok") and v.get("retest") and k in first_fail]
    # falha sem retest ainda não tem causa confirmada por evidência
    fails = [{
        "check": k, "erro": v.get("erro"), "causa": v.get("causa"), "retest": bool(v.get("retest")), "shot": v.get("shot"),
        **({"console_errors": v["console_errors"]} if v.get("console_errors") else {}),
        **({"failed_requests": v["failed_requests"]} if v.get("failed_requests") else {}),
    } for k, v in done.items() if not v.get("ok")]
    stalls = [{"check": k, "rodando_s": round(now - t)} for k, t in running.items() if now - t > stall_s]
    last = evs[-1] if evs else {}
    durs = sorted(((v.get("ms", 0), k) for k, v in done.items()), reverse=True)[:5]
    out = {
        "escopo": p["escopo"], "feitos": len(done), "total": len(p["checks"]),
        "passou": len(done) - len(fails) - len(unstable), "instavel": len(unstable), "falhou": len(fails),
        "instaveis": unstable,
        "decorrido_min": round((now - start) / 60, 1),
        "ultimo_evento_s": round(now - last.get("ts", now)),
        "rodando": list(running), "travados": stalls, "falhas": fails,
        "bloqueios": [e for e in evs if e["type"] == "blocked"],
        "mais_lentos": [{"check": k, "s": round(ms / 1000, 1)} for ms, k in durs],
        "terminou": any(e["type"] == "run_end" for e in evs),
    }
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(1 if stalls or out["bloqueios"] else 0)

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: sys.exit(__doc__ or "uso: plan|event|status")
    if a[0] == "plan": plan(a[1], a[2])
    elif a[0] == "event": event(a[1], a[2])
    elif a[0] == "status": status(a[1], int(a[a.index("--stall-s") + 1]) if "--stall-s" in a else 60)
    else: sys.exit("comando inválido")
