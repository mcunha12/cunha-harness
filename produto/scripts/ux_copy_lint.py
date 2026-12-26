#!/usr/bin/env python3
"""Linter determinístico de UX Writing e Copy Acessível (WCAG) sobre telas .dc.html (0 tokens).

Baseado nas aulas de UX Writing e WCAG da PM3:
- Links genéricos ('clique aqui', 'saiba mais', 'ver mais', 'acesse aqui')
- Instruções puramente sensoriais ('botão verde', 'à direita', 'abaixo')
- Lorem ipsum / placeholders (TBD, TODO, XXX)
- Jargão técnico vazando na interface (null, undefined, endpoint, payload, stacktrace)
- Termos proibidos de glossário opcional (--banidos "termo1,termo2")

Uso:
  ux_copy_lint.py <pasta_project_ou_arquivo> [--banidos "professor convidado,usuário final"]
Sai 0 sem achados bloqueantes, 1 se encontrar problemas.
"""
import argparse
import json
import pathlib
import re
import sys

RULES = [
    ("generic-link", re.compile(r"\b(clique aqui|saiba mais|leia mais|acesse aqui|ver mais aqui)\b", re.I),
     "Link genérico sem contexto (WCAG). Nomeie o destino ou a ação exata."),
    ("sensory-only", re.compile(r"\b(bot[aã]o (?:verde|vermelho|azul|amarelo)|[àa] direita|[àa] esquerda|quadrado (?:verde|vermelho))\b", re.I),
     "Instrução dependente de cor ou posição (WCAG 1.3.3). Cite o rótulo exato do controle."),
    ("placeholder-text", re.compile(r"\b(lorem ipsum|dolor sit amet|TBD|XXX)\b", re.I),
     "Texto placeholder encontrado na tela; use conteúdo real do domínio."),
    ("tech-jargon", re.compile(r">\s*[^<]*\b(undefined|NaN|null pointer|payload|endpoint|stacktrace|500 internal)\b[^<]*<", re.I),
     "Jargão técnico vazando para a copy do usuário."),
]


def strip_scripts_styles(html: str) -> str:
    txt = re.sub(r"<script\b[^>]*>.*?</script>", "", html, flags=re.I | re.S)
    txt = re.sub(r"<style\b[^>]*>.*?</style>", "", txt, flags=re.I | re.S)
    return txt


def lint_files(paths: list[pathlib.Path], banned: list[str]) -> dict:
    findings = []
    banned_res = [(b, re.compile(re.escape(b), re.I)) for b in banned if b]

    for p in paths:
        raw = p.read_text(encoding="utf-8", errors="ignore")
        visible = strip_scripts_styles(raw) if p.suffix == ".html" else raw
        for rule_id, pat, msg in RULES:
            for m in pat.finditer(visible):
                findings.append({
                    "file": p.name,
                    "rule": rule_id,
                    "match": m.group(0).strip()[:80],
                    "message": msg,
                })
        for term, pat in banned_res:
            if pat.search(visible):
                findings.append({
                    "file": p.name,
                    "rule": "glossary-synonym",
                    "match": term,
                    "message": f"Sinônimo fora do glossário encontrado: '{term}'. Use o termo canônico.",
                })

    return {"ok": len(findings) == 0, "files_checked": len(paths), "findings": findings}


def main():
    parser = argparse.ArgumentParser(description="Linter determinístico de UX Writing e WCAG copy")
    parser.add_argument("target", help="Pasta canvas/project ou arquivo .dc.html/.md")
    parser.add_argument("--banidos", default="", help="Sinônimos proibidos separados por vírgula")
    args = parser.parse_args()

    t = pathlib.Path(args.target)
    if t.is_dir():
        files = sorted(t.glob("*.dc.html"))
    elif t.is_file():
        files = [t]
    else:
        print(json.dumps({"error": f"caminho não encontrado: {t}"}, ensure_ascii=False), file=sys.stderr)
        return 2

    banned = [x.strip() for x in args.banidos.split(",") if x.strip()]
    res = lint_files(files, banned)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
