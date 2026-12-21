import datetime, json, math, pathlib, re, sys

VPS = [("SE-retrato", 375, 667, "SE retrato", "iPhone SE retrato"),
       ("SE-paisagem", 667, 375, "SE paisagem", "iPhone SE paisagem"),
       ("ProMax-retrato", 440, 956, "Pro Max retrato", "iPhone 18 Pro Max retrato"),
       ("ProMax-paisagem", 956, 440, "Pro Max paisagem", "iPhone 18 Pro Max paisagem"),
       ("TabletBaixa-retrato", 768, 1024, "Tablet baixa retrato", "Tablet baixa resolução retrato"),
       ("TabletBaixa-paisagem", 1024, 768, "Tablet baixa paisagem", "Tablet baixa resolução paisagem"),
       ("TabletAlta-retrato", 1024, 1366, "Tablet alta retrato", "Tablet alta resolução retrato"),
       ("TabletAlta-paisagem", 1366, 1024, "Tablet alta paisagem", "Tablet alta resolução paisagem"),
       ("DesktopBaixa-retrato", 720, 1280, "Desktop baixa retrato", "Desktop baixa resolução retrato"),
       ("DesktopBaixa-paisagem", 1280, 720, "Desktop baixa paisagem", "Desktop baixa resolução paisagem"),
       ("DesktopAlta-retrato", 1080, 1920, "Desktop alta retrato", "Desktop alta resolução retrato"),
       ("DesktopAlta-paisagem", 1920, 1080, "Desktop alta paisagem", "Desktop alta resolução paisagem")]
CLASSE = {"SE": "celular", "ProMax": "celular", "TabletBaixa": "tablet", "TabletAlta": "tablet", "DesktopBaixa": "desktop", "DesktopAlta": "desktop"}
FONTES = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
          '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,400,0..1,0&display=block" rel="stylesheet">')
USO = "uso: canvas.py gerar <root> <fluxos.json> | canvas.py checar <root>"


def grade(k):
    cols = k if k <= 5 else math.ceil(k / 2)
    return cols, math.ceil(k / cols)


def tamanho(k, fw, fh):
    cols, rows = grade(k)
    return 128 + cols * fw + (cols - 1) * 64, 128 + rows * (120 + fh) + (rows - 1) * 96


def celula(i, p, fw, fh, cor):
    extra = "".join(f' {a}="{b}"' for a, b in p.get("props", {}).items())
    return f'''  <div style="width: {fw}px">
    <div style="height: 120px; box-sizing: border-box; padding-right: 8px"><div style="display: flex; align-items: center; gap: 12px"><span style="width: 28px; height: 28px; border-radius: 999px; background: {cor}; color: #ffffff; font-size: 14px; font-weight: 700; display: flex; align-items: center; justify-content: center; flex: none">{i}</span><span style="font-size: 20px; line-height: 28px; font-weight: 700; color: #111212">{p["titulo"]}</span></div><p style="margin: 8px 0 0; font-size: 14px; line-height: 20px; color: #414141; max-height: 60px; overflow: hidden">{p["legenda"]}</p></div>
    <div style="width: {fw}px; height: {fh}px; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 12px rgba(0,0,0,.12); background: #ffffff"><dc-import name="{p["comp"]}" w="{fw}" h="{fh}" estado="{p["estado"]}"{extra} hint-size="{fw}px,{fh}px"></dc-import></div>
  </div>'''


def prancha(n, rotulo, fw, fh, passos, cor):
    W, H = tamanho(len(passos), fw, fh)
    cols, _ = grade(len(passos))
    cells = "\n".join(celula(i, p, fw, fh, cor) for i, p in enumerate(passos, 1))
    return f'''<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>F{n} {rotulo}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
{FONTES}
<style>body{{margin:0}}</style>
</helmet>
<div style="width: {W}px; height: {H}px; position: relative; overflow: hidden; font-family: Inter, Arial, sans-serif; color: #111212; background: #eef1f2; box-sizing: border-box; padding: 64px; display: grid; grid-template-columns: repeat({cols}, {fw}px); column-gap: 64px; row-gap: 96px; align-content: start">
{cells}
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{W},"height":{H}}}}}'>
class Component extends DCLogic {{
  renderVals() {{
    return {{}};
  }}
}}
</script>
</body>
</html>
'''


def comporta(key, orientacoes):
    disp, orient = key.rsplit("-", 1)
    return orientacoes is None or orient in orientacoes.get(CLASSE.get(disp, ""), [])


def gerar(root, spec_path):
    spec = json.load(open(spec_path))
    proj = pathlib.Path(root) / "project"
    proj.mkdir(parents=True, exist_ok=True)
    cor = spec.get("cor", "#009DA8")
    capa = spec.get("capa", {"w": 1440, "h": 1380})
    boards = {"Main.dc.html": {"x": 0, "y": 0, "w": capa["w"], "h": capa["h"], "page": "capa", "title": "Capa"}}
    order, notes = ["Main.dc.html"], {}
    pages = [{"id": "capa", "name": "Capa"}]
    for f in spec["fluxos"]:
        n, passos = f["n"], f["passos"]
        pages.append({"id": f"f{n}", "name": f"{n} · {f['titulo']}"})
        y = 0
        vps = [tuple(v) for v in spec["vps"]] if "vps" in spec else VPS  # extensão: tamanhos do side panel
        for key, fw, fh, curto, longo in [v for v in vps if v[0] in spec.get("viewports", [v[0] for v in vps]) and comporta(v[0], spec.get("orientacoes"))]:
            nome = f"F{n}-{key}.dc.html"
            (proj / nome).write_text(prancha(n, curto, fw, fh, passos, cor))
            W, H = tamanho(len(passos), fw, fh)
            boards[nome] = {"x": 0, "y": y, "w": W, "h": H, "page": f"f{n}", "title": f"F{n} · {longo} {fw}×{fh}"}
            order.append(nome)
            y += H + 120
        notes[f"t{n}"] = {"x": 0, "y": -300, "text": f"{n} · {f['titulo']}", "kind": "title1", "maxW": 2400, "page": f"f{n}"}
    pages.append({"id": "comp", "name": "Componentes"})
    x = 0
    for c in spec["componentes"]:
        boards[f"{c['nome']}.dc.html"] = {"x": x, "y": 0, "w": c["w"], "h": c["h"], "page": "comp", "title": c["nome"]}
        order.append(f"{c['nome']}.dc.html")
        x += c["w"] + 80
    notes["tcomp"] = {"x": 0, "y": -300, "text": "Componentes: escolha o estado e o viewport em Tweaks", "kind": "title1", "maxW": 3600, "page": "comp"}
    agora = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    idx = {"v": 3, "createdOnFiles": {"v": 1, "at": agora}, "title": spec["titulo"],
           "launch": {"view": "canvas", "page": "capa"}, "pages": pages, "boards": boards,
           "order": order, "notes": notes, "designSystems": []}
    (proj / "canvas.json").write_text(json.dumps(idx, ensure_ascii=False, indent=1))
    print(json.dumps({"fluxos": len(spec["fluxos"]), "pranchas": sum(1 for b in boards.values() if b["page"].startswith("f")), "boards": len(boards)}))


def props_do(arquivo):
    m = re.search(r"data-props='(.*?)'", arquivo.read_text(), re.S)
    return json.loads(m.group(1)) if m else {}


def checar(root):
    proj = pathlib.Path(root) / "project"
    arquivos = {p.name: p for p in proj.glob("*.dc.html")}
    probs = []
    for nome, p in sorted(arquivos.items()):
        txt = p.read_text()
        corpo = txt.split("<x-dc>", 1)[-1].split("</x-dc>", 1)[0]
        if '<script src="./support.js"></script>' not in txt:
            probs.append(f"{nome}: falta <script src=\"./support.js\"></script>")
        for h in re.findall(r"\{\{[^}]*\}\}", corpo):
            if re.search(r"[-+!?:<>=()|&\s]", h[2:-2]):
                probs.append(f"{nome}: hole com expressão {h}")
        if re.search(r"<dc-import[^>]*/>", corpo):
            probs.append(f"{nome}: dc-import fechado com />")
        for attrs in re.findall(r"<dc-import\s([^>]*)>", corpo):
            a = dict(re.findall(r'([\w-]+)="([^"]*)"', attrs))
            filho = a.get("name", "")
            if "{{" in filho:
                continue
            if f"{filho}.dc.html" not in arquivos:
                probs.append(f"{nome}: importa {filho}, que não existe")
                continue
            dp = props_do(arquivos[f"{filho}.dc.html"])
            for k, v in a.items():
                if k in ("name", "w", "h") or k.startswith("hint-") or "{{" in v:
                    continue
                d = dp.get(k)
                if d is None:
                    probs.append(f"{nome}: {filho} não declara a prop {k}")
                elif d.get("editor") == "enum" and v not in d.get("options", []):
                    probs.append(f"{nome}: {filho} {k}=\"{v}\" fora de {d.get('options')}")
    idx_path = proj / "canvas.json"
    if idx_path.exists():
        idx = json.load(open(idx_path))
        for b in idx["boards"]:
            if b not in arquivos:
                probs.append(f"canvas.json: board {b} sem arquivo")
        for nome in arquivos:
            if nome not in idx["boards"]:
                probs.append(f"canvas.json: {nome} fora do índice")
    else:
        probs.append("canvas.json não existe")
    for linha in probs:
        print(linha)
    print(json.dumps({"arquivos": len(arquivos), "problemas": len(probs)}))
    sys.exit(1 if probs else 0)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "gerar":
        gerar(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] == "checar":
        checar(sys.argv[2])
    else:
        sys.exit(USO)
