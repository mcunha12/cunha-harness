# Uso: python3 roteiro-canvas-pw.py <pasta servida> <pasta de saída> [filtro1,filtro2]. Um PNG por prancha e o medidas.json, Chrome headless próprio.
import json, os, struct, sys
from playwright.sync_api import sync_playwright

src, out = sys.argv[1], sys.argv[2]
filtros = [x for x in (sys.argv[3] if len(sys.argv) > 3 else "").split(",") if x]
base = os.environ.get("QA_URL") or f"http://127.0.0.1:{os.environ.get('QA_PORT', '8766')}"
os.makedirs(out, exist_ok=True)
MEDIR = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "medir-tela.js")).read()
medidas = {}
idx = json.load(open(os.path.join(src, "canvas.json")))
lista = [(n, idx["boards"][n]["w"], idx["boards"][n]["h"]) for n in idx["order"] if not filtros or any(f in n for f in filtros)]
if not lista:
    print(json.dumps({"erro": f"filtro sem prancha: {','.join(filtros)}"})); sys.exit(1)

def tamanho(png):
    with open(png, "rb") as f:
        return struct.unpack(">II", f.read(24)[16:24])

ok = falha = 0
with sync_playwright() as p:
    nav = p.chromium.launch(channel="chrome", headless=True)
    for nome, w, h in lista:
        png = os.path.join(out, nome.replace(".dc.html", "") + ".png")
        pag = nav.new_page(viewport={"width": w, "height": h})
        erros = []
        pag.on("pageerror", lambda e: erros.append(str(e)))
        try:
            pag.goto(f"{base}/{nome}")
            pag.wait_for_function("document.fonts && document.fonts.status==='loaded' && document.body.innerText.length>20", timeout=10000)
            pag.screenshot(path=png)
            achados = {k: v for k, v in pag.evaluate(MEDIR, "-SE-" in nome or "-ProMax-" in nome).items() if v}
            if achados: medidas[nome] = achados
            if tamanho(png) == (w, h):
                ok += 1
                if erros: print(json.dumps({"prancha": nome, "erros": erros[:3]}, ensure_ascii=False))
            else:
                falha += 1; os.replace(png, png[:-4] + "-FALHA.png")
                print(json.dumps({"prancha": nome, "status": "fail", "esperado": [w, h], "png": tamanho(png[:-4] + "-FALHA.png")}))
        except Exception as e:
            falha += 1; pag.screenshot(path=png[:-4] + "-FALHA.png")
            print(json.dumps({"prancha": nome, "status": "fail", "erro": str(e)[:200]}, ensure_ascii=False))
        pag.close()
    nav.close()
json.dump(medidas, open(os.path.join(out, "medidas.json"), "w"), ensure_ascii=False, indent=1)
contagem = {t: sum(len(m.get(t, [])) for m in medidas.values()) for t in ("cortado", "fonte", "alvo", "contraste", "imagem_sem_reserva")}
print(json.dumps({"ok": ok, "falha": falha, "medidas": contagem, "pranchas_com_medida": len(medidas)}))
sys.exit(1 if falha else 0)
