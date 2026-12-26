import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent


class TestProdutoV2(unittest.TestCase):
    def test_qual_report_generates_sorted_html(self):
        script = REPO / "produto/scripts/qual_report.py"
        with tempfile.TemporaryDirectory() as tmp:
            inp = pathlib.Path(tmp) / "events.jsonl"
            out = pathlib.Path(tmp) / "report.html"
            inp.write_text(
                json.dumps({"tipo": "dismiss", "razao": "tom", "gerada": "Oi", "enviada": "Ola", "created_at": "2026-12-20T10:00:00Z"}) + "\n"
                + json.dumps({"tipo": "editada", "razao": "curta", "gerada": "A", "enviada": "B", "created_at": "2026-12-25T10:00:00Z"}) + "\n",
                encoding="utf-8",
            )
            r = subprocess.run([sys.executable, str(script), str(inp), str(out), "--title", "Teste Qual"],
                               capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(r.stdout)["rows"], 2)
            html = out.read_text(encoding="utf-8")
            self.assertIn("Teste Qual", html)
            self.assertIn("dismiss", html)
            self.assertIn("editada", html)

    def test_taste_vault_save_and_search(self):
        script = REPO / "produto/scripts/taste_vault.py"
        with tempfile.TemporaryDirectory() as tmp:
            vault = pathlib.Path(tmp) / "vault"
            src = pathlib.Path(tmp) / "Card.dc.html"
            src.write_text("<x-dc><div>Card</div></x-dc>", encoding="utf-8")
            subprocess.run(
                [sys.executable, str(script), "--vault", str(vault), "save",
                 "--name", "card-onboarding", "--tags", "onboarding,mobile", "--source", str(src), "--notes", "Aprovado"],
                check=True, capture_output=True,
            )
            r = subprocess.run(
                [sys.executable, str(script), "--vault", str(vault), "search", "onboarding"],
                check=True, capture_output=True, text=True,
            )
            items = json.loads(r.stdout)
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["name"], "card-onboarding")

    def test_geo_seo_check_passes_valid_and_fails_missing(self):
        script = REPO / "produto/scripts/geo_seo_check.py"
        with tempfile.TemporaryDirectory() as tmp:
            site = pathlib.Path(tmp)
            good = (
                '<!doctype html><html><head>'
                '<title>Produto Exemplo — Gestão Simples</title>'
                '<meta name="description" content="Uma descrição clara e completa com mais de cinquenta caracteres para passar no check de SEO.">'
                '<meta property="og:title" content="Produto">'
                '<meta property="og:description" content="Desc">'
                '<script type="application/ld+json">{"@context":"https://schema.org","@type":"FAQPage"}</script>'
                '</head><body><h1>Gestão simples</h1><img src="a.png" alt="Tela"></body></html>'
            )
            (site / "index.html").write_text(good, encoding="utf-8")
            # Falta llms.txt -> deve falhar
            r_fail = subprocess.run([sys.executable, str(script), str(site)], capture_output=True, text=True)
            self.assertEqual(r_fail.returncode, 1)
            self.assertIn("geo_llms_txt", json.loads(r_fail.stdout)["failed_required"])

            (site / "llms.txt").write_text("# Produto Exemplo\n", encoding="utf-8")
            r_ok = subprocess.run([sys.executable, str(script), str(site)], capture_output=True, text=True)
            self.assertEqual(r_ok.returncode, 0)
            self.assertTrue(json.loads(r_ok.stdout)["ok"])

    def test_export_viewer_embeds_fluxos_for_prototype_mode(self):
        script = REPO / "produto/scripts/export_viewer.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "canvas"
            proj = root / "project"
            proj.mkdir(parents=True)
            (root / "fluxos.json").write_text(json.dumps({
                "titulo": "Proto",
                "fluxos": [{"n": 1, "titulo": "Fluxo 1", "passos": [{"comp": "Main", "estado": "default", "titulo": "P1", "legenda": "L1"}]}],
            }), encoding="utf-8")
            (proj / "canvas.json").write_text(json.dumps({
                "v": 3, "title": "Proto", "launch": {"view": "canvas", "page": "capa"},
                "pages": [{"id": "capa", "name": "Capa"}],
                "boards": {"Main.dc.html": {"x": 0, "y": 0, "w": 375, "h": 667, "page": "capa", "title": "Capa"}},
                "order": ["Main.dc.html"], "notes": {},
            }), encoding="utf-8")
            (proj / "Main.dc.html").write_text('<x-dc><div>Ok</div></x-dc>', encoding="utf-8")
            out = pathlib.Path(tmp) / "out.html"
            subprocess.run([sys.executable, str(script), "standalone", str(root), str(out)], check=True, capture_output=True)
            html = out.read_text(encoding="utf-8")
            self.assertIn("window.__DC_FLUXOS__", html)
            self.assertIn("protoOverlay", html)
            self.assertIn("presentOverlay", html)


if __name__ == "__main__":
    unittest.main()
