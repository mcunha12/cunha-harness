import html
import json
import os
import sys
import tempfile
import unittest

SCRIPT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
sys.path.insert(0, SCRIPT_DIR)

import buscar_referencias as br  # noqa: E402


class BuscarReferenciasTest(unittest.TestCase):
    def test_detectar_extensao_valida_magic_bytes_e_tamanho(self):
        png_ok = b"\x89PNG\r\n\x1a\n" + b"0" * 15000
        jpg_ok = b"\xff\xd8\xff\xe0" + b"0" * 15000
        webp_ok = b"RIFF\x00\x00\x00\x00WEBP" + b"0" * 15000
        html_fake = b"<html>blocked</html>" + b" " * 15000
        png_pequeno = b"\x89PNG\r\n\x1a\n" + b"0" * 100

        self.assertEqual(br.detectar_extensao(png_ok), "png")
        self.assertEqual(br.detectar_extensao(jpg_ok), "jpg")
        self.assertEqual(br.detectar_extensao(webp_ok), "webp")
        self.assertIsNone(br.detectar_extensao(html_fake))
        self.assertIsNone(br.detectar_extensao(png_pequeno))

    def test_extrair_resultados_bing_deduplica_e_ignora_invalido(self):
        m1 = html.escape(json.dumps({"murl": "https://cdn.ex/a.png", "t": "Linear List", "purl": "https://linear.app"}))
        m2 = html.escape(json.dumps({"murl": "https://cdn.ex/a.png", "t": "Duplicado", "purl": "https://linear.app"}))
        m3 = html.escape(json.dumps({"murl": "https://cdn.ex/b.jpg", "t": "Stripe Billing", "purl": "https://stripe.com"}))
        sample = f'<a class="iusc" m="{m1}"></a><a class="iusc" m="{m2}"></a><a class="iusc" m="invalido"></a><a class="iusc" m="{m3}"></a>'
        hits = br.extrair_resultados_bing(sample)
        self.assertEqual(len(hits), 2)
        self.assertEqual(hits[0]["img_url"], "https://cdn.ex/a.png")
        self.assertEqual(hits[1]["titulo"], "Stripe Billing")

    def test_executar_gera_markdown_e_baixa_imagens_validas(self):
        m1 = html.escape(json.dumps({"murl": "https://cdn.ex/1.png", "t": "Stripe Checkout", "purl": "https://stripe.com"}))
        m2 = html.escape(json.dumps({"murl": "https://cdn.ex/broken.html", "t": "Bloqueado", "purl": "https://x.test"}))
        fake_html = f'<a class="iusc" m="{m1}"></a><a class="iusc" m="{m2}"></a>'
        fake_png = b"\x89PNG\r\n\x1a\n" + b"x" * 14000

        def fake_fetcher(url, timeout=10, binary=False):
            if not binary:
                return fake_html
            if url.endswith(".png"):
                return fake_png
            return b"<html>403</html>"

        with tempfile.TemporaryDirectory() as tmp:
            res = br.executar("checkout", plataforma="web", apps=["Stripe"], out_dir=tmp, max_imgs=4, fetcher=fake_fetcher)
            self.assertEqual(res["baixadas"], 1)
            self.assertTrue(os.path.isfile(res["markdown"]))
            self.assertTrue(os.path.isfile(res["imagens"][0]))
            with open(res["markdown"], encoding="utf-8") as f:
                md = f.read()
            self.assertIn("Google Imagens", md)
            self.assertIn("Mobbin", md)
            self.assertIn("Stripe Checkout", md)
            self.assertIn("Análise das referências", md)


if __name__ == "__main__":
    unittest.main()
