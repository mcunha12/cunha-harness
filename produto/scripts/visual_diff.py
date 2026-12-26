#!/usr/bin/env python3
"""Diff visual automático entre duas rodadas de QA da /produto (r1 vs r2) em 0 tokens.

Detecta regressão visual inesperada em pranchas já aprovadas (ex.: depois de adicionar cenário de stress).
Usa Pillow quando disponível (com tolerância de antialiasing de fonte) e fallback por hash/dimensões sem dependências.

Uso:
  visual_diff.py <pasta_antes> <pasta_depois> [--esperados F6,F9] [--diff-dir <dir>] [--threshold-pct 0.1]
Sai 0 se nenhuma prancha fora de --esperados mudou; sai 1 se houver regressão visual inesperada.
"""
import argparse
import hashlib
import json
import pathlib
import struct
import sys

try:
    from PIL import Image, ImageChops
    HAS_PIL = True
except Exception:
    HAS_PIL = False


def png_size(path: pathlib.Path) -> tuple[int, int]:
    with open(path, "rb") as f:
        header = f.read(24)
    if len(header) < 24:
        return (0, 0)
    return struct.unpack(">II", header[16:24])


def sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare_png(a: pathlib.Path, b: pathlib.Path, channel_tol: int, diff_out: pathlib.Path | None) -> dict:
    if sha256_file(a) == sha256_file(b):
        return {"status": "igual", "diff_pct": 0.0, "size_before": list(png_size(a)), "size_after": list(png_size(b))}

    sa, sb = png_size(a), png_size(b)
    if sa != sb:
        return {"status": "tamanho_diferente", "diff_pct": 100.0, "size_before": list(sa), "size_after": list(sb)}

    if not HAS_PIL:
        return {"status": "alterado", "diff_pct": None, "method": "sha256", "size_before": list(sa), "size_after": list(sb)}

    img_a = Image.open(a).convert("RGB")
    img_b = Image.open(b).convert("RGB")
    diff = ImageChops.difference(img_a, img_b)
    data = diff.getdata()
    total = len(data)
    changed = 0
    for r, g, bl in data:
        if r > channel_tol or g > channel_tol or bl > channel_tol:
            changed += 1
    pct = round((changed / total) * 100.0, 4) if total else 0.0

    diff_path = None
    if changed > 0 and diff_out is not None:
        diff_out.parent.mkdir(parents=True, exist_ok=True)
        # Destaca pixels alterados em magenta sobre a imagem depois escurecida
        overlay = img_b.copy()
        px_out = overlay.load()
        w, h = img_b.size
        idx = 0
        for y in range(h):
            for x in range(w):
                r, g, bl = data[idx]
                idx += 1
                if r > channel_tol or g > channel_tol or bl > channel_tol:
                    px_out[x, y] = (236, 72, 153)
        overlay.save(diff_out)
        diff_path = str(diff_out)

    return {
        "status": "alterado" if pct > 0 else "micro_ruido",
        "diff_pct": pct,
        "changed_pixels": changed,
        "size_before": list(sa),
        "size_after": list(sb),
        "diff_png": diff_path,
    }


def main():
    parser = argparse.ArgumentParser(description="Diff visual automático entre rodadas de QA da /produto")
    parser.add_argument("before_dir")
    parser.add_argument("after_dir")
    parser.add_argument("--esperados", default="", help="Trechos de nome separados por vírgula que DEVEM mudar (ex.: F6,F9)")
    parser.add_argument("--diff-dir", default="", help="Pasta opcional para salvar PNGs de diff")
    parser.add_argument("--threshold-pct", type=float, default=0.1, help="% mínima de pixels alterados para acusar mudança")
    parser.add_argument("--channel-tol", type=int, default=8, help="Tolerância por canal RGB (ignora antialiasing de fonte)")
    args = parser.parse_args()

    before = pathlib.Path(args.before_dir)
    after = pathlib.Path(args.after_dir)
    if not before.is_dir() or not after.is_dir():
        print(json.dumps({"error": "pastas de entrada devem existir"}, ensure_ascii=False), file=sys.stderr)
        return 2

    esperados = [x.strip() for x in args.esperados.split(",") if x.strip()]
    diff_dir = pathlib.Path(args.diff_dir) if args.diff_dir else None

    before_pngs = {p.name: p for p in sorted(before.glob("*.png")) if not p.name.endswith("-FALHA.png")}
    after_pngs = {p.name: p for p in sorted(after.glob("*.png")) if not p.name.endswith("-FALHA.png")}
    common = sorted(set(before_pngs) & set(after_pngs))

    changes = []
    unexpected = []
    for name in common:
        is_expected = any(tok in name for tok in esperados)
        dout = (diff_dir / name.replace(".png", "-diff.png")) if diff_dir else None
        res = compare_png(before_pngs[name], after_pngs[name], args.channel_tol, dout)
        changed = res["status"] == "tamanho_diferente" or (
            res["status"] == "alterado" and (res["diff_pct"] is None or res["diff_pct"] >= args.threshold_pct)
        )
        if changed:
            entry = {"prancha": name, "esperado": is_expected, **res}
            changes.append(entry)
            if not is_expected:
                unexpected.append(entry)

    out = {
        "comparadas": len(common),
        "alteradas": len(changes),
        "regressoes_inesperadas": len(unexpected),
        "usando_pillow": HAS_PIL,
        "changes": changes,
        "unexpected": unexpected,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 1 if unexpected else 0


if __name__ == "__main__":
    sys.exit(main())
