import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
sys.path.insert(0, SCRIPTS)

import gate_scope  # noqa: E402

COPY_BEFORE = '          iconeAjuda={<MeasurementTooltip text="Docentes distintos com pelo menos um evento nos últimos 30 dias, sobre o total de docentes com contrato ativo no SGI (pré-cadastro fica fora da tela inteira) (não sobre quem já apareceu no portal). Fora os acessos @empresa.com." />}\n'
COPY_AFTER = '          iconeAjuda={<MeasurementTooltip text="Docentes distintos com pelo menos um evento nos últimos 30 dias, sobre o total de docentes com contrato ativo no SGI, não sobre quem já apareceu no portal; pré-cadastro fica fora da tela inteira. Fora os acessos @empresa.com." />}\n'
EDGE_FUNCTION = """      const res = await fetch("https://openrouter.ai/api/v1/chat/completions", {
        method: "POST",
        headers: { Authorization: `Bearer ${chave}`, "Content-Type": "application/json" },
        body: JSON.stringify(corpo),
      });
    const { data: jaCategorizadas, error: erroLeitura } = await admin
      .from("forum_thread_categoria")
      .select("thread_id, modelo, taxonomia_versao");
"""


def _git(cwd, *args):
    subprocess.run(["git", "-C", cwd, *args], check=True, capture_output=True)


class GateScopeTest(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp()
        _git(self.repo, "init", "-q", "-b", "main")
        _git(self.repo, "config", "user.email", "dev@exemplo.com")
        _git(self.repo, "config", "user.name", "dev")
        self._write("src/pages/InstructorPortal.tsx", COPY_BEFORE)
        _git(self.repo, "add", ".")
        _git(self.repo, "commit", "-q", "-m", "base")
        _git(self.repo, "checkout", "-q", "-b", "feat/x")

    def _write(self, path, content):
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write(content)

    def _commit(self, files):
        for path, content in files.items():
            self._write(path, content)
        _git(self.repo, "add", ".")
        _git(self.repo, "commit", "-q", "-m", "feat")
        return gate_scope.scope(self.repo, "main")

    def test_copy_only_change_runs_no_specialist(self):
        self.assertEqual(self._commit({"src/pages/InstructorPortal.tsx": COPY_AFTER})["only"], [])

    def test_edge_function_with_llm_call_and_table_read(self):
        result = self._commit({"supabase/functions/forum-categorizar/index.ts": EDGE_FUNCTION})
        self.assertEqual(result["only"], ["ia", "queries", "resiliencia", "seguranca"])
        self.assertIn("forum-categorizar/index.ts", result["motivos"]["queries"])

    def test_new_migration_runs_migrations(self):
        result = self._commit({"supabase/migrations/20261116_lembrete.sql": "alter table public.lembrete add column enviado_em timestamptz;\n"})
        self.assertIn("migrations", result["only"])

    def test_token_inside_test_file_is_ignored(self):
        result = self._commit({"src/test/sessao.test.ts": 'const token = "abc";\nexpect(fetch).not.toHaveBeenCalled();\n'})
        self.assertEqual(result["only"], [])

    def test_cli_prints_json(self):
        self._commit({"supabase/migrations/20261116_lembrete.sql": "alter table public.lembrete add column enviado_em timestamptz;\n"})
        out = subprocess.run([sys.executable, os.path.join(SCRIPTS, "gate_scope.py"), "--repo", self.repo, "--base", "main"],
                             capture_output=True, text=True, check=True).stdout
        self.assertIn("migrations", json.loads(out)["only"])


if __name__ == "__main__":
    unittest.main()
