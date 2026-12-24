import json
import os
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SERVIR = os.path.join(os.path.dirname(HERE), "scripts", "servir.py")

# Processo real que se comporta como o cloudflared no encerramento: imprime a URL e demora a sair.
TUNEL_TEIMOSO = """#!{python}
import signal, sys, time
signal.signal(signal.SIGTERM, signal.SIG_IGN)
print("INF |  https://pasta-de-teste.trycloudflare.com  |", file=sys.stderr, flush=True)
time.sleep(120)
"""
TUNEL_QUEBRADO = """#!{python}
import sys
print("ERR failed to request quick Tunnel: https://api.trycloudflare.com/tunnel", file=sys.stderr)
sys.exit(1)
"""


def vivo(pid):
    saida = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    return bool(saida) and not saida.startswith("Z")


def espera(condicao, limite=12):
    fim = time.time() + limite
    while time.time() < fim:
        if condicao():
            return True
        time.sleep(0.1)
    return False


def responde(url):
    try:
        with urllib.request.urlopen(url, timeout=2) as r:
            return r.status == 200
    except (urllib.error.URLError, OSError):
        return False


class ServirTest(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.workspace = os.path.join(self.tmp, "iniciativa")
        self.telas = os.path.join(self.workspace, "telas")
        os.makedirs(self.telas)
        with open(os.path.join(self.telas, "index.html"), "w") as f:
            f.write("<h1>Telas</h1>")
        self.estado = os.path.join(self.workspace, "estado.md")
        with open(self.estado, "w") as f:
            f.write("# Iniciativa\nFase: 6\nCard: nenhum\n")
        self.registro = os.path.join(self.tmp, "registro")
        self.env = dict(os.environ, SERVIR_DIR=self.registro, SERVIR_CLOUDFLARED=self.tunel(TUNEL_TEIMOSO), SERVIR_GRACA="1")
        self.soltos = []

    def tearDown(self):
        self.rodar("parar", "iniciativa")
        for p in self.soltos:
            p.kill()
            p.wait()

    def tunel(self, corpo):
        caminho = os.path.join(self.tmp, f"tunel-{len(corpo)}")
        with open(caminho, "w") as f:
            f.write(corpo.format(python=sys.executable))
        os.chmod(caminho, os.stat(caminho).st_mode | stat.S_IXUSR)
        return caminho

    def rodar(self, *args, entrada=None):
        return subprocess.run([sys.executable, SERVIR, *args], env=self.env, capture_output=True, text=True, input=entrada, timeout=60)

    def subir(self, *extra):
        r = self.rodar("subir", self.telas, "--projeto", "iniciativa", *extra)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def solto(self, *args, cwd=None):
        p = subprocess.Popen(args, cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.soltos.append(p)
        return p

    def servidor_solto(self, cwd, *extra):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            porta = s.getsockname()[1]
        p = self.solto(sys.executable, "-m", "http.server", str(porta), "--bind", "127.0.0.1", *extra, cwd=cwd)
        self.assertTrue(espera(lambda: responde(f"http://127.0.0.1:{porta}/")))
        return p, porta

    def test_sobe_registra_e_para_servidor_e_tunel_juntos(self):
        item = self.subir("--tunel")
        self.assertTrue(responde(item["url"]))
        self.assertEqual(item["url_publica"], "https://pasta-de-teste.trycloudflare.com")
        no_ar = json.loads(self.rodar("listar").stdout)
        self.assertEqual([(i["projeto"], i["url"]) for i in no_ar], [("iniciativa", item["url"])])
        self.assertEqual(self.rodar("parar", "iniciativa").returncode, 0)
        self.assertFalse(responde(item["url"]))
        self.assertFalse(vivo(item["pid"]))
        self.assertFalse(vivo(item["pid_tunel"]))
        self.assertEqual(json.loads(self.rodar("listar").stdout), [])

    def test_prazo_vencido_derruba_os_dois_sem_ninguem_pedir(self):
        item = self.subir("--tunel", "--horas", "0.0008")
        self.assertTrue(espera(lambda: not vivo(item["pid"]) and not vivo(item["pid_tunel"])))
        self.assertFalse(responde(item["url"]))

    def test_prazo_acima_do_teto_e_recusado(self):
        r = self.rodar("subir", self.telas, "--projeto", "iniciativa", "--horas", "5")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(json.loads(self.rodar("listar").stdout), [])

    def test_repetir_a_mesma_pasta_fecha_o_anterior(self):
        primeiro, segundo = self.subir(), self.subir()
        self.assertFalse(vivo(primeiro["pid"]))
        self.assertTrue(responde(segundo["url"]))

    def test_tunel_sem_url_nao_deixa_nada_no_ar(self):
        self.env["SERVIR_CLOUDFLARED"] = self.tunel(TUNEL_QUEBRADO)
        r = self.rodar("subir", self.telas, "--projeto", "iniciativa", "--tunel")
        self.assertEqual(r.returncode, 1)
        self.assertIn("failed to request quick Tunnel", r.stderr)
        self.assertEqual(json.loads(self.rodar("listar").stdout), [])
        self.assertEqual(self.rodar("conferir", self.workspace).returncode, 0)

    def test_tunel_orfao_do_vigia_morto_fecha_sem_ninguem_pedir(self):
        item = self.subir("--tunel")
        os.kill(item["pid"], signal.SIGKILL)
        self.assertTrue(espera(lambda: not vivo(item["pid_tunel"])))

    def test_faxina_encerra_vigia_travado_depois_do_prazo(self):
        item = self.subir("--tunel", "--horas", "0.0008")
        os.kill(item["pid"], signal.SIGSTOP)
        time.sleep(3)
        self.assertTrue(vivo(item["pid"]))
        self.assertEqual(self.rodar("faxina").returncode, 0)
        self.assertFalse(vivo(item["pid"]) or vivo(item["pid_tunel"]))

    def test_tunel_para_servidor_que_ja_existe(self):
        _, porta = self.servidor_solto(self.tmp)
        r = self.rodar("tunel", "--projeto", "iniciativa", "--url", f"http://127.0.0.1:{porta}")
        self.assertEqual(json.loads(r.stdout)["url_publica"], "https://pasta-de-teste.trycloudflare.com")
        self.assertEqual(self.rodar("conferir", self.workspace).returncode, 1)
        self.rodar("parar", "iniciativa")
        self.assertEqual(self.rodar("conferir", self.workspace).returncode, 0)
        self.assertTrue(responde(f"http://127.0.0.1:{porta}/"))

    def test_recusa_servir_a_home_e_o_que_esta_acima(self):
        for pasta in (os.path.expanduser("~"), "/"):
            with self.subTest(pasta=pasta):
                self.assertEqual(self.rodar("subir", pasta, "--projeto", "iniciativa").returncode, 1)

    def test_pasta_sem_index_nao_lista_arquivos(self):
        os.makedirs(os.path.join(self.telas, "rascunhos"))
        self.assertFalse(responde(self.subir()["url"] + "/rascunhos/"))

    def test_conferencia_sem_lsof_nao_libera_a_entrega(self):
        falso = os.path.join(self.tmp, "bin")
        os.makedirs(falso)
        with open(os.path.join(falso, "lsof"), "w") as f:
            f.write("#!/bin/sh\necho quebrado >&2\nexit 1\n")
        os.chmod(os.path.join(falso, "lsof"), 0o755)
        self.env["PATH"] = falso + os.pathsep + self.env["PATH"]
        self.assertEqual(self.rodar("entregar", self.workspace).returncode, 1)
        with open(self.estado) as f:
            self.assertIn("Fase: 6", f.read())

    def test_faxina_preserva_o_que_esta_no_prazo(self):
        item = self.subir()
        self.rodar("faxina")
        self.assertTrue(responde(item["url"]))

    def test_faxina_avisa_e_nao_encerra_servidor_sem_registro(self):
        p, porta = self.servidor_solto(self.telas)
        r = self.rodar("faxina")
        self.assertIn(str(p.pid), r.stdout)
        self.assertTrue(responde(f"http://127.0.0.1:{porta}/"))

    def test_pid_reusado_por_outro_processo_nao_e_encerrado(self):
        item = self.subir()
        alheio = self.solto("sleep", "60")
        os.kill(item["pid"], signal.SIGKILL)
        self.assertTrue(espera(lambda: not vivo(item["pid"])))
        arquivo = os.path.join(self.registro, f"{item['id']}.json")
        with open(arquivo) as f:
            dado = json.load(f)
        dado["pid"] = dado["pid_tunel"] = alheio.pid
        with open(arquivo, "w") as f:
            json.dump(dado, f)
        self.assertEqual(self.rodar("parar", "iniciativa").returncode, 0)
        self.assertIsNone(alheio.poll())

    def test_entrega_so_grava_a_fase_com_tudo_fechado(self):
        self.subir()
        r = self.rodar("entregar", self.workspace)
        self.assertEqual(r.returncode, 1)
        with open(self.estado) as f:
            self.assertEqual(f.read(), "# Iniciativa\nFase: 6\nCard: nenhum\n")
        self.rodar("parar", "iniciativa")
        self.assertEqual(self.rodar("entregar", self.workspace).returncode, 0)
        with open(self.estado) as f:
            self.assertEqual(f.read(), "# Iniciativa\nFase: entregue\nCard: nenhum\n")

    def test_conferencia_acha_servidor_e_tunel_que_ninguem_registrou(self):
        p, porta = self.servidor_solto(self.telas)
        tunel = self.solto(sys.executable, "-c", "import time; time.sleep(60)", "cloudflared", "tunnel", "--url", f"http://127.0.0.1:{porta}")
        r = self.rodar("conferir", self.workspace)
        self.assertEqual(r.returncode, 1)
        self.assertIn(str(p.pid), r.stdout)
        self.assertIn(str(tunel.pid), r.stdout)

    def test_conferencia_acha_servidor_iniciado_de_fora_da_pasta(self):
        p, _ = self.servidor_solto(self.tmp, "-d", self.telas)
        r = self.rodar("conferir", self.workspace)
        self.assertEqual(r.returncode, 1)
        self.assertIn(str(p.pid), r.stdout)

    def test_conferencia_ignora_servidor_de_outra_iniciativa(self):
        outra = os.path.join(self.tmp, "iniciativa-2")
        os.makedirs(outra)
        self.servidor_solto(outra)
        self.assertEqual(self.rodar("conferir", self.workspace).returncode, 0)

    def test_conferencia_acha_companion_aberto(self):
        start = os.path.join(os.path.dirname(SERVIR), "companion", "start-server.sh")
        r = subprocess.run(["bash", start, "--project-dir", self.workspace, "--background"], capture_output=True, text=True, timeout=30)
        sessao = os.path.dirname(json.loads(r.stdout.strip().splitlines()[-1])["state_dir"])
        try:
            self.assertEqual(self.rodar("conferir", self.workspace).returncode, 1)
        finally:
            subprocess.run(["bash", os.path.join(os.path.dirname(start), "stop-server.sh"), sessao], capture_output=True)
        self.assertEqual(self.rodar("conferir", self.workspace).returncode, 0)

    def recusa(self, comando):
        r = self.rodar("trava", entrada=json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}}))
        self.assertEqual(r.returncode, 0, r.stderr)
        return bool(r.stdout) and json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"

    def test_trava_recusa_servidor_e_tunel_soltos(self):
        for comando in (
            "python -m http.server 8791",
            "cd telas && nohup python3 -u -m http.server 8791 > /dev/null 2>&1 &",
            "/usr/bin/python3 -m http.server",
            "PORT=1 env A=b python3.13 -m http.server",
            "ls\npython3 -m http.server",
            "bash -c 'python3 -m http.server 8000'",
            "uv run python -m http.server",
            "timeout 5 python3 -m http.server",
            "python3 -W ignore -m http.server",
            "cloudflared tunnel --no-autoupdate --url http://127.0.0.1:8791",
            "/opt/homebrew/bin/cloudflared tunnel --url=http://127.0.0.1:8791",
            "echo $(cloudflared --url http://127.0.0.1:1)",
        ):
            with self.subTest(comando=comando):
                self.assertTrue(self.recusa(comando))

    def test_trava_deixa_passar_o_que_so_cita_ou_nao_abre_nada(self):
        for comando in (
            "python3 servir.py subir telas --projeto x --tunel",
            "grep -rn 'python -m http.server' .",
            "pgrep -fl 'cloudflared tunnel --url'",
            "git commit -m 'recusa python -m http.server e cloudflared tunnel --url'",
            "cat > nota.md <<'FIM'\npython3 -m http.server\nFIM\nls",
            "cloudflared tunnel list",
            "cloudflared --version",
            "make tunnel",
            "python3 script.py -m http.server",
            "echo 'aspas abertas",
        ):
            with self.subTest(comando=comando):
                self.assertFalse(self.recusa(comando))


if __name__ == "__main__":
    unittest.main()
