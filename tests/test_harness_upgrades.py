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

    def test_discover_commands_node_pnpm(self):
        script = REPO / "dev/scripts/discover_commands.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n")
            (root / "package.json").write_text(json.dumps({
                "scripts": {"test": "vitest run", "typecheck": "tsc --noEmit", "lint": "eslint .", "build": "vite build"}
            }))
            r = subprocess.run([sys.executable, str(script), str(root)], capture_output=True, text=True, check=True)
            data = json.loads(r.stdout)
            self.assertEqual(data["package_manager"], "pnpm")
            self.assertEqual(data["commands"]["test"]["cmd"], "pnpm test")
            self.assertEqual(data["commands"]["typecheck"]["cmd"], "pnpm run typecheck")

    def test_worktree_collisions(self):
        script = REPO / "dev/scripts/worktree_collisions.py"
        with tempfile.TemporaryDirectory() as tmp:
            wt1 = pathlib.Path(tmp) / "wt1"
            wt2 = pathlib.Path(tmp) / "wt2"
            wt1.mkdir(); wt2.mkdir()
            compose = "services:\n  db:\n    container_name: app-db\n    ports:\n      - '5432:5432'\n"
            (wt1 / "docker-compose.yml").write_text(compose)
            (wt2 / "docker-compose.yml").write_text(compose)
            r = subprocess.run([sys.executable, str(script), str(wt1), str(wt2)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            data = json.loads(r.stdout)
            self.assertEqual(data["status"], "potential-collision")
            kinds = {c["kind"] for c in data["collisions"]}
            self.assertIn("host-port", kinds)
            self.assertIn("container", kinds)

    def test_gate_contract_blocks_not_run_as_pass(self):
        script = REPO / "dev/scripts/gate_contract.py"
        bad_md = (
            "# Gate\n```gate-result\n"
            + json.dumps({
                "schema_version": 1, "gate": "final", "status": "pass", "blocking": False,
                "checks": [{"name": "tests", "status": "not_run", "required": True}],
                "blockers": [], "affected_files": ["a.ts"],
            })
            + "\n```\n"
        )
        r_bad = subprocess.run([sys.executable, str(script), "extract", "-"], input=bad_md, capture_output=True, text=True)
        self.assertEqual(r_bad.returncode, 2)
        self.assertFalse(json.loads(r_bad.stdout)["valid"])

        good_md = (
            "# Gate\n```gate-result\n"
            + json.dumps({
                "schema_version": 1, "gate": "final", "status": "pass", "blocking": False,
                "checks": [{"name": "tests", "status": "pass", "required": True}],
                "blockers": [], "affected_files": ["a.ts"],
            })
            + "\n```\n"
        )
        r_ok = subprocess.run([sys.executable, str(script), "extract", "-"], input=good_md, capture_output=True, text=True)
        self.assertEqual(r_ok.returncode, 0)
        self.assertTrue(json.loads(r_ok.stdout)["valid"])

    def test_preflight_env_detects_missing_keys_without_values(self):
        script = REPO / "dev/scripts/preflight_env.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / ".env.example").write_text("DATABASE_URL=\nSECRET_TOKEN=\n")
            (root / ".env").write_text("DATABASE_URL=postgres://local\n")
            r = subprocess.run([sys.executable, str(script), str(root)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            data = json.loads(r.stdout)
            self.assertFalse(data["ok"])
            self.assertEqual(data["missing_from_local"], ["SECRET_TOKEN"])
            self.assertNotIn("postgres://local", r.stdout)

    def test_qa_events_captures_sanitized_telemetry(self):
        script = REPO / "dev/scripts/qa_events.py"
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            plan_file = d / "in-plan.json"
            plan_file.write_text(json.dumps({"escopo": "x", "fora_do_escopo": [], "checks": [{"id": "c1", "viewport": "se"}]}))
            subprocess.run([sys.executable, str(script), "plan", str(d), str(plan_file)], check=True)
            ev = json.dumps({
                "type": "step_end", "id": "c1", "viewport": "se", "ok": False, "causa": "app", "erro": "500",
                "console_errors": ["TypeError: boom"],
                "failed_requests": [{"method": "POST", "url": "/api/pay?token=secret", "status": 500}],
            })
            subprocess.run([sys.executable, str(script), "event", str(d), ev], check=True)
            st = json.loads(subprocess.run([sys.executable, str(script), "status", str(d)], capture_output=True, text=True, check=True).stdout)
            self.assertEqual(st["falhas"][0]["console_errors"], ["TypeError: boom"])
            self.assertEqual(st["falhas"][0]["failed_requests"][0]["path"], "/api/pay")
            self.assertNotIn("secret", json.dumps(st))

    def test_visual_diff_flags_unexpected_regression(self):
        script = REPO / "produto/scripts/visual_diff.py"
        with tempfile.TemporaryDirectory() as tmp:
            r1 = pathlib.Path(tmp) / "r1"
            r2 = pathlib.Path(tmp) / "r2"
            r1.mkdir(); r2.mkdir()
            # Cria 2 PNGs 1x1 válidos (um igual, outro diferente)
            import base64
            png_white = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==")
            png_black = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
            (r1 / "F1-SE.png").write_bytes(png_white)
            (r2 / "F1-SE.png").write_bytes(png_black)  # regressão inesperada
            (r1 / "F9-SE.png").write_bytes(png_white)
            (r2 / "F9-SE.png").write_bytes(png_black)  # esperado mudar
            r = subprocess.run([sys.executable, str(script), str(r1), str(r2), "--esperados", "F9"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            data = json.loads(r.stdout)
            self.assertEqual(data["regressoes_inesperadas"], 1)
            self.assertEqual(data["unexpected"][0]["prancha"], "F1-SE.png")

    def test_static_scan_and_smart_route(self):
        scan_script = REPO / "master-review/scripts/static_scan.py"
        route_script = REPO / "master-review/scripts/smart_route.py"
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)
            subprocess.run(["git", "-C", str(repo), "init", "-b", "main"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@example.com"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "T"], check=True)
            (repo / "README.md").write_text("init\n")
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)

            # Adiciona arquivo TS + SQL com problemas determinísticos
            (repo / "src").mkdir()
            (repo / "src/checkout.controller.ts").write_text(
                "export async function pay(@Body() body: any) {\n"
                "  try { const x: any = JSON.parse(body) as Order; } catch (e) {}\n"
                "  const q = `SELECT * FROM orders WHERE id = ${body.id}`;\n"
                "}\n"
            )
            (repo / "migrations").mkdir()
            (repo / "migrations/001.sql").write_text("CREATE INDEX idx_orders ON orders(user_id);\n")

            r_scan = subprocess.run([sys.executable, str(scan_script), "--repo", str(repo), "--base", "main", "--uncommitted"],
                                    capture_output=True, text=True, check=True)
            sdata = json.loads(r_scan.stdout)
            cats = {f["category"] for f in sdata["findings"]}
            self.assertIn("sql-interpolation", cats)
            self.assertIn("mig-index-lock", cats)
            self.assertIn("res-empty-catch", cats)
            self.assertIn("tip-explicit-any", cats)
            self.assertIn("ctr-body-any", cats)

            r_route = subprocess.run([sys.executable, str(route_script), "--repo", str(repo), "--base", "main", "--uncommitted"],
                                     capture_output=True, text=True, check=True)
            rdata = json.loads(r_route.stdout)
            self.assertIn("migrations", rdata["dedicated_overrides"])
            self.assertIn("contratos", rdata["code_guard_domains"])
            self.assertIn("dados-runtime", rdata["pods"])

    def test_mobile_flow_collect_telemetry(self):
        sys.path.insert(0, str(REPO / "master-review/scripts"))
        import mobile_flow
        evs = [
            {"method": "Runtime.consoleAPICalled", "params": {"type": "error", "args": [{"value": "ReferenceError: x"}]}},
            {"method": "Network.responseReceived", "params": {"response": {"url": "http://127.0.0.1/api/items?token=abc", "status": 500}}},
            {"method": "Network.responseReceived", "params": {"response": {"url": "http://127.0.0.1/ok", "status": 200}}},
        ]
        errs, reqs = mobile_flow.collect_telemetry(evs)
        self.assertEqual(errs, ["ReferenceError: x"])
        self.assertEqual(reqs, [{"url": "http://127.0.0.1/api/items", "status": 500}])


if __name__ == "__main__":
    unittest.main()
