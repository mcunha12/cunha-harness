#!/usr/bin/env python3
# Uso: recurso.py [worker|worktree|branch|build|qa]. Gestão de recurso comum à /dev e à /produto. Imprime JSON; sai 0 = liberado, 1 = sem recurso.
import json, os, pathlib, platform, re, subprocess, sys
from collections import defaultdict

RESERVA_MB = 1024
SWAP_MAX_MB = 6000
PICO_PADRAO = {"build": 2500, "qa": 1500, "sessao": 300}

BASE_DIR = pathlib.Path(os.environ.get("HARNESS_CONFIG_DIR") or pathlib.Path(__file__).resolve().parent.parent)
PICOS = BASE_DIR / "recurso" / "picos.json"
RESERVA_QA = BASE_DIR / "qa" / "chrome" / "chrome.pid"
SESSAO = re.compile(r"^(\S*/)?(claude|agy|gemini|codex)( |$)")
BUILD = re.compile(r"\b(tsc|eslint|vitest|jest|deno check|webpack)\b|next build|vite build|(npm|pnpm|yarn|bun) (install|ci|i|add)\b")
NAO_PESADO = re.compile(r"^(\S*/)?(ba|z|da)?sh -c|^(\S*/)?(grep|ps|pgrep|rg) |heavy_lock\.sh|wait_until\.sh|recurso\.py|devqueue\.py")
QA = re.compile(r"next start|next-server|--headless|chrome-headless|agent-browser|playwright|servir-qa\.py|roteiro-canvas")


def mb(kb):
    return int(kb) // 1024


def processos():
    out = subprocess.run(["ps", "-axo", "pid=,ppid=,rss=,command="], capture_output=True, text=True).stdout
    procs = {}
    for linha in out.splitlines():
        partes = linha.split(None, 3)
        if len(partes) == 4:
            procs[int(partes[0])] = (int(partes[1]), int(partes[2]), partes[3])
    return procs


def memoria():
    if platform.system() == "Darwin":
        sysctl = lambda k: subprocess.run(["sysctl", "-n", k], capture_output=True, text=True).stdout
        livre = int(sysctl("kern.memorystatus_level")) * int(sysctl("hw.memsize")) // 100 // 1048576
        swap = subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True, text=True).stdout
        usado = re.search(r"used = ([\d.]+)M", swap)
        return livre, int(float(usado.group(1))) if usado else 0
    info = dict(re.findall(r"(\w+):\s+(\d+)", open("/proc/meminfo").read()))
    return mb(info["MemAvailable"]), mb(int(info["SwapTotal"]) - int(info["SwapFree"]))


def classificar(procs):
    filhos = defaultdict(list)
    for pid, (ppid, _, _) in procs.items():
        filhos[ppid].append(pid)

    def arvore(raiz):
        pilha, vistos = [raiz], []
        while pilha:
            p = pilha.pop()
            vistos.append(p)
            pilha += filhos[p]
        return vistos

    def tipo(cmd):
        if NAO_PESADO.search(cmd):
            return None
        if BUILD.search(cmd):
            return "build"
        return "qa" if QA.search(cmd) else None

    reserva = RESERVA_QA.read_text().strip() if RESERVA_QA.exists() else ""
    dentro = set(arvore(int(reserva))) if reserva.isdigit() and int(reserva) in procs else set()
    pesados = []
    for pid, (ppid, _, cmd) in sorted(procs.items()):
        t = tipo(cmd)
        if t and tipo(procs.get(ppid, (0, 0, ""))[2]) != t and pid not in dentro:
            membros = arvore(pid)
            dentro.update(membros)
            pesados.append({"tipo": t, "pid": pid, "mb": mb(sum(procs[m][1] for m in membros)), "cmd": cmd[:80]})
    sessoes = []
    for pid, (_, _, cmd) in procs.items():
        if SESSAO.match(cmd):
            membros = [m for m in arvore(pid) if m not in dentro]
            sessoes.append({"pid": pid, "mb": mb(sum(procs[m][1] for m in membros))})
    return pesados, sessoes


def picos(pesados, sessoes):
    salvos = json.loads(PICOS.read_text()) if PICOS.exists() else {}
    medidos = {"sessao": max([s["mb"] for s in sessoes], default=0)}
    for p in pesados:
        medidos[p["tipo"]] = max(medidos.get(p["tipo"], 0), p["mb"])
    novos = {k: max(salvos.get(k, 0), medidos.get(k, 0)) for k in PICO_PADRAO}
    if novos != salvos:
        PICOS.parent.mkdir(parents=True, exist_ok=True)
        PICOS.write_text(json.dumps(novos))
    return {k: max(PICO_PADRAO[k], novos[k]) for k in PICO_PADRAO}, novos


def main():
    kind = sys.argv[1] if len(sys.argv) > 1 else "worker"
    if kind not in ("worker", "worktree", "branch", "build", "qa"):
        sys.exit("uso: recurso.py [worker|worktree|branch|build|qa]")
    procs = processos()
    livre_mb, swap_mb = memoria()
    pesados, sessoes = classificar(procs)
    pico, aprendidos = picos(pesados, sessoes)
    raiz = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip() or os.getcwd()
    pede = {k: max(aprendidos[k], 2500 if list(pathlib.Path(raiz).glob("next.config.*")) else 1500) for k in ("build", "qa")}
    crescimento_pesados = sum(max(0, pico[p["tipo"]] - p["mb"]) for p in pesados)
    crescimento_sessoes = sum(max(0, pico["sessao"] - s["mb"]) for s in sessoes)
    folga_mb = livre_mb - RESERVA_MB - crescimento_pesados - crescimento_sessoes
    cores = os.cpu_count() or 1
    livres_cpu = cores - 2 - len(sessoes)
    livres_ram = max(0, folga_mb // pico["sessao"])
    livres = max(0, min(livres_cpu, livres_ram))
    motivo = "ok"
    if swap_mb > SWAP_MAX_MB:
        livres, motivo = 0, f"swap {swap_mb} MB > {SWAP_MAX_MB} MB"
    if kind == "branch":
        ok = swap_mb <= SWAP_MAX_MB
    elif kind in ("worker", "worktree"):
        ok = livres > 0
        if not ok and motivo == "ok":
            motivo = f"{len(sessoes)} sessões para {cores - 2} vagas" if livres_cpu <= 0 else f"folga {folga_mb} MB < sessão {pico['sessao']} MB"
    else:
        rodando = [p for p in pesados if p["tipo"] == kind]
        ok = not rodando and folga_mb >= pede[kind] and swap_mb <= SWAP_MAX_MB
        if not ok and motivo == "ok":
            motivo = f"{kind} já rodando (pid {rodando[0]['pid']})" if rodando else f"folga {folga_mb} MB < pico de {kind} {pede[kind]} MB"
    print(json.dumps({
        "kind": kind, "ok": ok, "livres": livres, "motivo": motivo,
        "ram_livre_mb": livre_mb, "reserva_mb": RESERVA_MB, "crescimento_pesados_mb": crescimento_pesados,
        "crescimento_sessoes_mb": crescimento_sessoes, "folga_mb": folga_mb, "picos_mb": pico,
        "cores": cores, "sessoes": len(sessoes), "livres_cpu": livres_cpu, "livres_ram": livres_ram,
        "swap_mb": swap_mb, "pesados": pesados,
    }, ensure_ascii=False))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
