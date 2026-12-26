#!/usr/bin/env python3
"""Servidor de pasta e túnel com prazo e registro. Uso e regras: docs/specs/2026-12-24-produto-servidor-com-prazo.md."""
import argparse
import functools
import glob
import http.server
import json
import os
import pathlib
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid

EU = os.path.abspath(__file__)
REGISTRO = os.environ.get("SERVIR_DIR") or os.path.expanduser("~/.local/state/produto-servir")
GRACA = float(os.environ.get("SERVIR_GRACA", "5"))
HORAS_SERVIDOR, HORAS_TUNEL = 4.0, 1.0
ESPERA_TUNEL = 40
URL_TUNEL = re.compile(r"https://(?!api\.)[a-z0-9-]+\.trycloudflare\.com")
URL_LOCAL = re.compile(r"^http://(?:127\.0\.0\.1|localhost):(\d+)/?$")
PREFIXOS = {"nohup", "env", "sudo", "exec", "time", "command", "caffeinate", "setsid", "then", "do", "else", "!", "{", "uv", "poetry", "run", "timeout"}
SHELLS = {"bash", "sh", "zsh"}


class Falha(Exception):
    pass


class Pagina(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def list_directory(self, path):
        self.send_error(404)

    def do_POST(self):
        if self.path.split("?", 1)[0] != "/__comments":
            self.send_error(404)
            return
        try:
            n = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(min(n, 2_000_000))
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, list):
                raise ValueError("lista esperada")
            dst = os.path.join(self.directory, "comments.json")
            tmp = dst + f".{os.getpid()}.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, dst)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok":true}')
        except Exception as exc:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(str(exc).encode("utf-8"))

    def log_message(self, *args):
        pass


# --- registro

def caminho(id_, sufixo=".json"):
    return os.path.join(REGISTRO, id_ + sufixo)


def gravar(item):
    os.makedirs(REGISTRO, mode=0o700, exist_ok=True)
    provisorio = caminho(item["id"], f".{os.getpid()}.tmp")
    with open(os.open(provisorio, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(item, f)
    os.replace(provisorio, caminho(item["id"]))


def ler(id_):
    try:
        with open(caminho(id_)) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def itens():
    ids = (os.path.basename(p)[:-5] for p in sorted(glob.glob(os.path.join(REGISTRO, "*.json"))))
    return [item for item in map(ler, ids) if item]


def esquecer(id_):
    for p in glob.glob(os.path.join(REGISTRO, id_ + ".*")):
        try:
            os.unlink(p)
        except FileNotFoundError:
            pass


# --- processos

def processos():
    r = subprocess.run(["ps", "-Awwo", "pid=,etime=,command="], capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        raise Falha(f"ps falhou: {r.stderr.strip()}")
    linhas = (linha.split(None, 2) for linha in r.stdout.splitlines())
    return {int(p[0]): (p[1], p[2]) for p in linhas if len(p) == 3}


def pids_do_item(item, tabela=None):
    tabela = processos() if tabela is None else tabela
    return [pid for pid in (item.get("pid"), item.get("pid_tunel")) if pid and item["id"] in tabela.get(pid, ("", ""))[1]]


def sinal(pid, qual):
    try:
        os.kill(pid, qual)
    except ProcessLookupError:
        pass


def esperar_morte(item, limite):
    fim = time.time() + limite
    while pids_do_item(item):
        if time.time() > fim:
            return False
        time.sleep(0.1)
    return True


def portless(*args):
    achados = glob.glob(os.path.expanduser("~/.nvm/versions/node/v*/bin/portless"))
    binario = shutil.which("portless") or (sorted(achados)[-1] if achados else None)
    if not binario or os.environ.get("PORTLESS") == "0":
        return None
    env = dict(os.environ, PORTLESS_PREFIX="", PATH=os.path.dirname(binario) + os.pathsep + os.environ.get("PATH", ""))
    try:
        r = subprocess.run([binario, *args], env=env, capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def encerrar(item):
    for pid in pids_do_item(item):
        sinal(pid, signal.SIGTERM)
    # O vigia gasta até GRACA com o túnel antes de sair.
    if not esperar_morte(item, GRACA + 3):
        for pid in pids_do_item(item):
            sinal(pid, signal.SIGKILL)
        if not esperar_morte(item, 3):
            return False
    if item.get("nome") and not any(o.get("nome") == item["nome"] and o["id"] != item["id"] for o in itens()):
        portless("alias", "--remove", item["nome"])
    esquecer(item["id"])
    return True


# --- vigia: o processo que serve, segura o túnel e cumpre o prazo

def abrir_tunel(item):
    log = caminho(item["id"], ".log")
    binario = os.environ.get("SERVIR_CLOUDFLARED") or shutil.which("cloudflared") or "/opt/homebrew/bin/cloudflared"
    with open(log, "w") as saida:
        processo = subprocess.Popen(
            [binario, "tunnel", "--no-autoupdate", "--pidfile", caminho(item["id"], ".pid"), "--url", item["alvo"]],
            stdin=subprocess.DEVNULL, stdout=saida, stderr=subprocess.STDOUT)
    return processo, log


def fechar_tunel(processo):
    if processo.poll() is None:
        processo.terminate()
        try:
            processo.wait(GRACA)
        except subprocess.TimeoutExpired:
            processo.kill()
            processo.wait()


def destacar(*args, cwd=None):
    return subprocess.Popen([sys.executable, EU, *args], cwd=cwd or REGISTRO, start_new_session=True,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# Fecha o túnel quando o vigia morre sem passar pelo próprio encerramento.
def sentinela(id_):
    while True:
        item = ler(id_)
        if not item or not item.get("pid_tunel"):
            return
        if item["pid"] not in pids_do_item(item):
            encerrar(item)
            return
        time.sleep(2)


def vigiar(id_):
    fim = threading.Event()
    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(s, lambda *_: fim.set())
    item = ler(id_)
    item["pid"] = os.getpid()
    tunel = None
    try:
        if item["pasta"]:
            servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Pagina, directory=item["pasta"]))
            threading.Thread(target=servidor.serve_forever, daemon=True).start()
            item["alvo"] = item["url"] = f"http://127.0.0.1:{servidor.server_address[1]}"
        gravar(item)
        if item["expira_tunel"]:
            tunel, log = abrir_tunel(item)
            item["pid_tunel"] = tunel.pid
            gravar(item)
            destacar("_sentinela", id_)
            limite = time.time() + ESPERA_TUNEL
            while not item["url_publica"] and not fim.is_set():
                with open(log, errors="replace") as f:
                    texto = f.read()
                achado = URL_TUNEL.search(texto)
                if achado:
                    item["url_publica"] = achado.group(0)
                elif tunel.poll() is not None or time.time() > limite:
                    raise Falha("o túnel não abriu: " + " ".join(texto.split())[-400:])
                else:
                    fim.wait(0.2)
        item["pronto"] = True
        gravar(item)
        while not fim.wait(0.5):
            if tunel and (time.time() >= item["expira_tunel"] or tunel.poll() is not None):
                fechar_tunel(tunel)
                tunel = None
                item = dict(ler(id_) or item, pid_tunel=None, url_publica=None, expira_tunel=None)
                gravar(item)
            if time.time() >= item["expira"] or not (tunel or item["pasta"]):
                break
    except Exception as erro:
        item["erro"] = str(erro)
    finally:
        if tunel:
            fechar_tunel(tunel)
        if item.get("erro"):
            gravar(dict(item, pid_tunel=None))
        else:
            if item.get("nome"):
                portless("alias", "--remove", item["nome"])
            esquecer(id_)


# --- comandos

def publico(item):
    def hora(t):
        return time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(t)) if t else None
    campos = ("id", "projeto", "pasta", "url", "url_publica", "pid", "pid_tunel")
    return dict({c: item.get(c) for c in campos}, expira_em=hora(item["expira"]), tunel_expira_em=hora(item["expira_tunel"]))


def abrir(projeto, pasta, alvo, horas, com_tunel, nome=None):
    for velho in itens():
        if velho["projeto"] == projeto and (velho["pasta"], velho["pedido"]) == (pasta, alvo) and not encerrar(velho):
            raise Falha(f"o servidor anterior (pid {velho['pid']}) não encerrou")
    agora = time.time()
    item = {"id": uuid.uuid4().hex, "projeto": projeto, "pasta": pasta, "pedido": alvo, "alvo": alvo, "url": alvo, "url_publica": None,
            "pid": None, "pid_tunel": None, "nome": nome, "inicio": agora, "expira": agora + horas * 3600,
            "expira_tunel": agora + min(horas, HORAS_TUNEL) * 3600 if com_tunel else None}
    gravar(item)
    vigia = destacar("_vigiar", item["id"], cwd=pasta)
    limite = time.time() + ESPERA_TUNEL + GRACA + 5
    while True:
        atual = ler(item["id"])
        if atual and atual.get("pronto"):
            break
        if vigia.poll() is not None or time.time() > limite:
            encerrar(dict(atual or item, pid=vigia.pid))
            raise Falha((atual or {}).get("erro") or "o servidor não subiu")
        time.sleep(0.1)
    if nome:
        porta = atual["url"].rsplit(":", 1)[1]
        endereco = portless("alias", nome, porta) is not None and portless("get", nome)
        if endereco:
            atual["url"] = endereco
            gravar(atual)
        else:
            print(f"aviso: portless não registrou {nome}; use a url com porta", file=sys.stderr)
    return atual


def escutas_em(workspace, tabela):
    def lsof(*args):
        r = subprocess.run(["lsof", "-nP", *args], capture_output=True, text=True, errors="replace")
        if r.returncode not in (0, 1) or (not r.stdout and r.stderr.strip()):
            raise Falha(f"lsof falhou: {r.stderr.strip()}")
        return r.stdout.splitlines()

    portas, pid = {}, None
    for linha in lsof("-iTCP", "-sTCP:LISTEN", "-Fpn"):
        if linha[0] == "p":
            pid = int(linha[1:])
        elif linha[0] == "n":
            portas.setdefault(pid, set()).add(linha.rsplit(":", 1)[1])
    cita = re.compile(re.escape(workspace) + r"(?=[/\s]|$)")
    dentro = {pid: abertas for pid, abertas in portas.items() if cita.search(tabela.get(pid, ("", ""))[1])}
    for linha in lsof("-a", "-d", "cwd", "-p", ",".join(map(str, portas)), "-Fpn") if portas else []:
        if linha[0] == "p":
            pid = int(linha[1:])
        elif linha[0] == "n" and (linha[1:] + "/").startswith(workspace + "/"):
            dentro[pid] = portas[pid]
    return dentro


def companions_em(workspace, tabela):
    for arquivo in glob.glob(os.path.join(glob.escape(workspace), ".superpowers/brainstorm/*/state/server.pid")):
        estado = os.path.dirname(arquivo)
        try:
            with open(arquivo) as f, open(os.path.join(estado, "server-instance-id")) as g:
                pid, marca = int(f.read()), g.read().strip()
        except (OSError, ValueError):
            continue
        if marca and marca in tabela.get(pid, ("", ""))[1]:
            yield pid, os.path.dirname(estado)


def tunel_solto(comando):
    return re.search(r"cloudflared\b.*\s--url[= ]", comando) is not None


def pendencias(workspace):
    workspace = os.path.realpath(workspace)
    if not os.path.isdir(workspace):
        raise Falha(f"workspace não existe: {workspace}")
    projeto, tabela, vistos, faltas, portas = os.path.basename(workspace), processos(), set(), [], set()
    for item in itens():
        meu = item["projeto"] == projeto or ((item["pasta"] or "") + "/").startswith(workspace + "/")
        pids = pids_do_item(item, tabela) if meu else []
        if pids:
            vistos.update(pids)
            faltas.append(f"{item['url_publica'] or item['url']} (pid {', '.join(map(str, pids))}): servir.py parar {item['projeto']}")
    for pid, sessao in companions_em(workspace, tabela):
        vistos.add(pid)
        portas |= {str(p) for p in portas_do_companion(sessao)}
        faltas.append(f"companion (pid {pid}): stop-server.sh {sessao}")
    for pid, abertas in escutas_em(workspace, tabela).items():
        portas |= abertas
        if pid not in vistos:
            vistos.add(pid)
            faltas.append(f"servidor sem registro na porta {', '.join(sorted(abertas))} (pid {pid}): {tabela.get(pid, ('', '?'))[1][:120]}")
    for pid, (_, comando) in tabela.items():
        alvo = re.search(r"--url[= ]\S*?:(\d+)", comando)
        if pid not in vistos and tunel_solto(comando) and alvo and alvo.group(1) in portas:
            faltas.append(f"túnel sem registro para a porta {alvo.group(1)} (pid {pid})")
    return faltas


def portas_do_companion(sessao):
    try:
        with open(os.path.join(sessao, "state", "server-info")) as f:
            return [json.load(f)["port"]]
    except (OSError, ValueError, KeyError):
        return []


def conferir(workspace):
    faltas = pendencias(workspace)
    print("\n".join(["Ainda no ar:"] + [f"- {f}" for f in faltas]) if faltas else "Nada da iniciativa no ar.")
    return 1 if faltas else 0


def entregar(workspace):
    estado = os.path.join(workspace, "estado.md")
    if not os.path.isfile(estado):
        raise Falha(f"estado.md não existe em {workspace}")
    if conferir(workspace):
        return 1
    with open(estado) as f:
        texto, trocas = re.subn(r"^Fase:.*$", "Fase: entregue", f.read(), count=1, flags=re.M)
    if not trocas:
        raise Falha("estado.md não tem a linha 'Fase:'")
    with open(estado, "w") as f:
        f.write(texto)
    print("Fase: entregue")
    return 0


def faxina():
    tabela, conhecidos, codigo = processos(), set(), 0
    for item in itens():
        pids = pids_do_item(item, tabela)
        conhecidos.update(pids)
        orfao = item.get("pid") not in pids and time.time() - item["inicio"] > (0 if item.get("pid") else 60)
        if orfao or time.time() >= item["expira"]:
            fechou = encerrar(item)
            codigo |= not fechou
            if pids:
                print(f"{'Fechei' if fechou else 'Não consegui fechar'} o servidor vencido ou órfão de {item['projeto']} (pid {', '.join(map(str, pids))}).")
    for pid, (idade, comando) in tabela.items():
        if pid not in conhecidos and (re.search(r"\s-m\s*http\.server\b", comando) or tunel_solto(comando)) and not re.match(r"\S*(?:ba|z)?sh\s", comando):
            print(f"No ar sem registro, há {idade} (pid {pid}): {comando[:160]}. Pergunte ao usuário antes de encerrar.")
    return codigo


# --- trava: leitura do comando do Bash

def sem_heredoc(texto):
    linhas, fim = [], None
    for linha in texto.split("\n"):
        if fim is not None:
            fim = None if linha.strip() == fim else fim
            continue
        linhas.append(linha)
        marca = re.search(r"(?<!<)<<-?\s*(['\"]?)(\w+)\1", linha)
        fim = marca.group(2) if marca else None
    return "\n".join(linhas)


def comandos(texto):
    leitor = shlex.shlex(sem_heredoc(texto).replace("\\\n", " "), posix=True, punctuation_chars=";&|()\n`")
    leitor.whitespace, leitor.whitespace_split, leitor.commenters = " \t\r", True, ""
    atual = []
    for parte in leitor:
        if parte and set(parte) <= set(";&|()\n`"):
            yield atual
            atual = []
        else:
            atual.append(parte)
    yield atual


def abre_solto(texto):
    for partes in comandos(texto):
        while partes and (partes[0] in PREFIXOS or partes[0].startswith("-") or re.match(r"^(\w+=|[\d.]+[smh]?$)", partes[0])):
            partes = partes[1:]
        if not partes:
            continue
        programa, args = os.path.basename(partes[0]), partes[1:]
        if programa in SHELLS and any(re.match(r"^-\w*c$", a) and abre_solto(b) for a, b in zip(args, args[1:])):
            return True
        if re.match(r"^[Pp]ython[\d.]*$", programa):
            for i, a in enumerate(args):
                if a == "-mhttp.server" or (a == "-m" and args[i + 1:i + 2] == ["http.server"]):
                    return True
                if a in ("-m", "-c") or not (a.startswith("-") or args[i - 1] in ("-W", "-X")):
                    break
        if programa == "cloudflared" and any(a == "--url" or a.startswith("--url=") for a in args):
            return True
    return False


def trava():
    try:
        solto = abre_solto(json.load(sys.stdin)["tool_input"]["command"])
    except (ValueError, KeyError, TypeError):
        solto = False
    if solto:
        motivo = (f"Servidor e túnel soltos ficam no ar sem prazo. Use: python3 {EU} subir <pasta> --projeto <slug> [--tunel], "
                  f"ou python3 {EU} tunel --projeto <slug> --url http://127.0.0.1:<porta>. Para fechar: python3 {EU} parar <slug>.")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": motivo}}, ensure_ascii=False))
    return 0


def main():
    def prazo(teto):
        def ler_prazo(valor):
            horas = float(valor)
            if not 0 < horas <= teto:
                raise argparse.ArgumentTypeError(f"o prazo vai até {teto:g} h")
            return horas
        return ler_prazo

    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="acao", required=True)
    p = sub.add_parser("subir")
    p.add_argument("pasta")
    p.add_argument("--projeto", required=True)
    p.add_argument("--tunel", action="store_true")
    p.add_argument("--nome", help="nome no portless: http://<nome>.localhost")
    p.add_argument("--horas", type=prazo(HORAS_SERVIDOR), default=HORAS_SERVIDOR)
    p = sub.add_parser("tunel")
    p.add_argument("--projeto", required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--horas", type=prazo(HORAS_TUNEL), default=HORAS_TUNEL)
    sub.add_parser("parar").add_argument("projeto")
    for nome in ("conferir", "entregar"):
        sub.add_parser(nome).add_argument("workspace")
    for nome in ("listar", "faxina", "trava"):
        sub.add_parser(nome)
    for nome in ("_vigiar", "_sentinela"):
        sub.add_parser(nome).add_argument("id")
    a = ap.parse_args()

    if a.acao == "_vigiar":
        vigiar(a.id)
    elif a.acao == "_sentinela":
        sentinela(a.id)
    elif a.acao == "subir":
        pasta = os.path.realpath(a.pasta)
        if not os.path.isdir(pasta):
            raise Falha(f"pasta não existe: {pasta}")
        casa = pathlib.Path.home().resolve()
        if any(os.path.samefile(pasta, p) for p in (casa, *casa.parents)):
            raise Falha("a home e as pastas acima dela não podem ser servidas; passe a pasta da iniciativa")
        print(json.dumps(publico(abrir(a.projeto, pasta, None, a.horas, a.tunel, a.nome)), ensure_ascii=False))
    elif a.acao == "tunel":
        if not URL_LOCAL.match(a.url):
            raise Falha("--url precisa ser http://127.0.0.1:<porta>, sem caminho nem ?key=")
        print(json.dumps(publico(abrir(a.projeto, None, a.url, a.horas, True)), ensure_ascii=False))
    elif a.acao == "parar":
        sobrou = [i for i in itens() if i["projeto"] == a.projeto and not encerrar(i)]
        print(f"Ainda no ar: {[i['pid'] for i in sobrou]}" if sobrou else f"{a.projeto}: servidor e túnel fechados.")
        return 1 if sobrou else 0
    elif a.acao == "listar":
        tabela = processos()
        print(json.dumps([publico(i) for i in itens() if pids_do_item(i, tabela)], ensure_ascii=False))
    else:
        return {"conferir": conferir, "entregar": entregar}[a.acao](a.workspace) if hasattr(a, "workspace") else {"faxina": faxina, "trava": trava}[a.acao]()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (Falha, OSError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        sys.exit(1)
