import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import install_wizard


class TestHarnessUpgrades(unittest.TestCase):
    def test_install_wizard_describe_and_translate(self):
        info = install_wizard.describe_wizard()
        self.assertIn("dev", info["skills"])
        self.assertIn("produto", info["skills"])
        self.assertIn("claude", info["targets"])
        self.assertIn("gemini", info["targets"])
        self.assertIn("codex", info["targets"])

        sample = "---\nname: dev\nmodel: opus\neffort: medium\n---\nLeia `~/.claude/CLAUDE.md` e use `haiku`.\n"
        gem_models = {
            "orchestrator": "Gemini 3.8 Flash (High)",
            "smart": "Gemini 3.8 Flash (High)",
            "balanced": "Gemini 3.8 Flash (High)",
            "fast": "Gemini Helium (Medium)",
            "effort": "high",
        }
        rendered = install_wizard.translate_content(sample, "SKILL.md", "gemini", gem_models)
        self.assertIn("model: Gemini 3.8 Flash (High)", rendered)
        self.assertIn("effort: high", rendered)
        self.assertIn("~/.gemini/GEMINI.md", rendered)
        self.assertIn("`Gemini Helium (Medium)`", rendered)
        self.assertNotIn("~/.claude/", rendered)

    def test_devqueue_lifecycle_and_recurso_gate(self):
        script = REPO / "dev/scripts/devqueue.py"
        with tempfile.TemporaryDirectory() as tmp:
            qdir = pathlib.Path(tmp) / "queue"
            r = subprocess.run(
                [sys.executable, str(script), "--queue-dir", str(qdir), "enqueue",
                 "--slug", "tema-y", "--topic", "Novo fluxo Y", "--prompt", "Implementar endpoint Y"],
                capture_output=True, text=True, check=True,
            )
            item = json.loads(r.stdout)
            self.assertEqual(item["status"], "queued")
            md_path = pathlib.Path(item["path"])
            self.assertTrue(md_path.exists())
            self.assertIn("Implementar endpoint Y", md_path.read_text(encoding="utf-8"))

            # Mock de recurso bloqueado (exit 1)
            fake_busy = pathlib.Path(tmp) / "recurso_busy.py"
            fake_busy.write_text('import sys; print(\'{"ok":false,"motivo":"sem ram"}\'); sys.exit(1)\n')
            r_busy = subprocess.run(
                [sys.executable, str(script), "--queue-dir", str(qdir), "ready-for-next", "--recurso", str(fake_busy)],
                capture_output=True, text=True,
            )
            self.assertEqual(r_busy.returncode, 1)
            self.assertEqual(json.loads(r_busy.stdout)["reason"], "sem ram")

            # Mock de recurso livre (exit 0)
            fake_ok = pathlib.Path(tmp) / "recurso_ok.py"
            fake_ok.write_text('import sys; print(\'{"ok":true,"livres":2}\'); sys.exit(0)\n')
            r_ok = subprocess.run(
                [sys.executable, str(script), "--queue-dir", str(qdir), "ready-for-next", "--recurso", str(fake_ok)],
                capture_output=True, text=True, check=True,
            )
            self.assertTrue(json.loads(r_ok.stdout)["ready"])

            # claim -> complete
            subprocess.run([sys.executable, str(script), "--queue-dir", str(qdir), "claim", item["id"]], check=True, capture_output=True)
            subprocess.run([sys.executable, str(script), "--queue-dir", str(qdir), "complete", item["id"], "--note", "ok"], check=True, capture_output=True)
            listed = json.loads(subprocess.run(
                [sys.executable, str(script), "--queue-dir", str(qdir), "list", "--status", "done"],
                capture_output=True, text=True, check=True,
            ).stdout)
            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0]["id"], item["id"])

    def test_export_viewer_standalone_and_site(self):
        script = REPO / "produto/scripts/export_viewer.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "canvas"
            proj = root / "project"
            proj.mkdir(parents=True)
            (proj / "canvas.json").write_text(json.dumps({
                "v": 3, "title": "Teste — telas", "launch": {"view": "canvas", "page": "capa"},
                "pages": [{"id": "capa", "name": "Capa"}],
                "boards": {"Main.dc.html": {"x": 0, "y": 0, "w": 375, "h": 667, "page": "capa", "title": "Capa"}},
                "order": ["Main.dc.html"], "notes": {},
            }), encoding="utf-8")
            (proj / "Main.dc.html").write_text(
                '<!doctype html><html><head><script src="./support.js"></script></head>'
                '<body><x-dc><div>{{titulo}}</div></x-dc>'
                '<script type="text/x-dc" data-dc-script data-props=\'{"titulo":{"editor":"string","default":"Oi"}}\'>'
                'class Component extends DCLogic { renderVals(){ return {titulo: this.props.titulo}; } }'
                '</script></body></html>',
                encoding="utf-8",
            )
            out_html = pathlib.Path(tmp) / "teste-telas.html"
            r = subprocess.run([sys.executable, str(script), "standalone", str(root), str(out_html)],
                               capture_output=True, text=True, check=True)
            meta = json.loads(r.stdout)
            self.assertEqual(meta["boards"], 1)
            html = out_html.read_text(encoding="utf-8")
            self.assertIn("window.__DC_CANVAS__", html)
            self.assertIn("window.__DC_FILES__", html)
            self.assertIn("window.__DC_RUNTIME_SRC__", html)

            site_dir = pathlib.Path(tmp) / "site"
            subprocess.run([sys.executable, str(script), "site", str(root), str(site_dir)], check=True, capture_output=True)
            self.assertTrue((site_dir / "index.html").exists())
            self.assertTrue((site_dir / "support.js").exists())
            self.assertTrue((site_dir / "canvas.json").exists())


if __name__ == "__main__":
    unittest.main()
