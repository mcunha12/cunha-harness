#!/usr/bin/env python3
"""Scanner determinístico sobre o diff para o master-review (0 tokens, <300 ms).

Calibrado pelo ledger real: pega achados objetivos de segurança, migrations, queries, resiliência,
contratos, tipagem, comentários, observabilidade/PII, a11y, front e legibilidade ANTES de chamar qualquer LLM.
Todos os achados entram como confirmados (proof_level=2) para que os Review Pods foquem só em raciocínio semântico.

Uso:
  static_scan.py --repo <dir> --base <branch> [--uncommitted]
"""
import argparse
import json
import os
import re
import subprocess
import sys

TEST_FILE_RE = re.compile(r"(^|/)(__tests__|tests?|e2e|fixtures?)/|\.(test|spec)\.[cm]?[jt]sx?$")
CODE_RE = re.compile(r"\.(ts|tsx|js|jsx|mts|cts|py|vue|svelte)$")
TS_JS_RE = re.compile(r"\.(ts|tsx|js|jsx|mts|cts)$")
UI_RE = re.compile(r"\.(tsx|jsx|vue|svelte|html)$")
SQL_MIG_RE = re.compile(r"(^|/)(migrations?|alembic)/|\.sql$|schema\.prisma$")

RULES = [
    # Segurança
    {"id": "secret-hardcoded", "origin": "review-seguranca/segredo", "severity": "BLOCKER", "files": CODE_RE, "skip_tests": True,
     "pattern": re.compile(r"(AKIA[0-9A-Z]{16}|sk-[a-zA-Z0-9]{20,}|ghp_[a-zA-Z0-9]{30,}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----)"),
     "message": "Possível segredo ou chave privada hardcoded no diff.",
     "fix": "Mova o segredo para variável de ambiente no servidor e rotacione a chave se já foi exposta."},
    {"id": "xss-sink", "origin": "review-seguranca/xss", "severity": "MAJOR", "files": TS_JS_RE, "skip_tests": True,
     "pattern": re.compile(r"\bdangerouslySetInnerHTML\b|\.\s*innerHTML\s*=|\beval\s*\(|\bnew\s+Function\s*\("),
     "message": "Sink perigoso de XSS/execução dinâmica sem sanitização explícita.",
     "fix": "Substitua por renderização declarativa ou sanitize com DOMPurify/allowlist estrita."},
    {"id": "sql-interpolation", "origin": "review-seguranca/injecao", "severity": "BLOCKER", "files": CODE_RE, "skip_tests": True,
     "pattern": re.compile(r"`[^`]*(?:SELECT|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM)[^`]*\$\{", re.I),
     "message": "Interpolação direta de variável em query SQL (risco de SQL injection).",
     "fix": "Use parâmetros bindados ($1, ?) ou query builder parametrizado."},

    # Migrations (alto gerador de BLOCKERs no ledger)
    {"id": "mig-index-lock", "origin": "review-migrations/lock", "severity": "BLOCKER", "files": SQL_MIG_RE, "skip_tests": True,
     "pattern": re.compile(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\s+(?!CONCURRENTLY\b)", re.I),
     "message": "CREATE INDEX sem CONCURRENTLY trava escritas na tabela em produção.",
     "fix": "Use CREATE INDEX CONCURRENTLY (fora de bloco transacional)."},
    {"id": "mig-not-null-no-default", "origin": "review-migrations/lock", "severity": "MAJOR", "files": SQL_MIG_RE, "skip_tests": True,
     "pattern": re.compile(r"\bADD\s+COLUMN\b(?![^;]*\bDEFAULT\b)[^;]*\bNOT\s+NULL\b", re.I),
     "message": "ADD COLUMN NOT NULL sem DEFAULT trava ou quebra em tabela populada.",
     "fix": "Adicione nullable ou com DEFAULT, faça backfill e só depois valide NOT NULL."},
    {"id": "mig-typeorm-sync", "origin": "review-migrations/orm", "severity": "BLOCKER", "files": TS_JS_RE, "skip_tests": True,
     "pattern": re.compile(r"\bsynchronize\s*:\s*true\b"),
     "message": "TypeORM synchronize: true altera schema automaticamente em produção.",
     "fix": "Defina synchronize: false e use migrations versionadas."},

    # Queries
    {"id": "qry-select-star", "origin": "review-queries/select-star", "severity": "MAJOR", "files": CODE_RE, "skip_tests": True,
     "pattern": re.compile(r"\bSELECT\s+\*\s+FROM\b", re.I),
     "message": "SELECT * traz colunas desnecessárias e quebra com evolução de schema.",
     "fix": "Liste explicitamente apenas as colunas necessárias."},
    {"id": "qry-async-foreach", "origin": "review-resiliencia/floating-promise", "severity": "MAJOR", "files": TS_JS_RE, "skip_tests": True,
     "pattern": re.compile(r"\.forEach\s*\(\s*async\b"),
     "message": "async dentro de .forEach não aguarda promises e engole rejeições.",
     "fix": "Troque por for...of (sequencial) ou Promise.all/allSettled com concorrência limitada."},

    # Resiliência (#2 no ledger)
    {"id": "res-empty-catch", "origin": "review-resiliencia/catch-vazio", "severity": "MAJOR", "files": TS_JS_RE, "skip_tests": True,
     "pattern": re.compile(r"\bcatch\s*(?:\([^)]*\))?\s*\{\s*\}"),
     "message": "Bloco catch vazio engole erro silenciosamente.",
     "fix": "Trate o erro, registre com contexto ou propague com erro tipado."},

    # Contratos (#5 no ledger, 5 BLOCKERs)
    {"id": "ctr-body-any", "origin": "review-contratos/ctr-val", "severity": "MAJOR", "files": TS_JS_RE, "skip_tests": True,
     "pattern": re.compile(r"@Body\s*\([^)]*\)\s+\w+\s*:\s*any\b"),
     "message": "Rota de escrita aceita @Body() com any sem DTO validado.",
     "fix": "Declare um DTO tipado com validação em runtime (class-validator/zod)."},

    # Tipagem
    {"id": "tip-explicit-any", "origin": "review-tipagem/escape", "severity": "MAJOR", "files": re.compile(r"\.(ts|tsx|mts|cts)$"), "skip_tests": True,
     "pattern": re.compile(r"(?::\s*any\b|\bas\s+any\b|\bas\s+unknown\s+as\b)"),
     "message": "Uso de any ou cast duplo (as unknown as) desliga a checagem de tipos.",
     "fix": "Use unknown com type guard/schema runtime ou derive o tipo da fonte."},
    {"id": "tip-json-parse-as", "origin": "review-tipagem/fronteira-de-io", "severity": "MAJOR", "files": re.compile(r"\.(ts|tsx|mts|cts)$"), "skip_tests": True,
     "pattern": re.compile(r"(?:JSON\.parse\([^)]*\)|\.json\(\))\s+as\s+[A-Z]\w*"),
     "message": "Cast direto em JSON.parse/res.json() sem validação em runtime.",
     "fix": "Valide a fronteira de I/O com zod/schema antes de tipar."},

    # Observabilidade & PII
    {"id": "obs-console-log", "origin": "review-observabilidade/log", "severity": "MINOR", "files": TS_JS_RE, "skip_tests": True,
     "pattern": re.compile(r"\bconsole\.log\s*\("),
     "message": "console.log solto em código de produção.",
     "fix": "Remova ou troque pelo logger estruturado do serviço."},
    {"id": "obs-pii-log", "origin": "review-observabilidade/pii", "severity": "MAJOR", "files": CODE_RE, "skip_tests": True,
     "pattern": re.compile(r"(?:logger|console)\.(?:log|info|warn|error|debug)\s*\([^)]*\b(?:cpf|senha|password|authorization|credit_?card)\b", re.I),
     "message": "Possível vazamento de PII ou credencial em log.",
     "fix": "Remova ou mascare campos sensíveis antes de logar."},

    # A11y (#4 no ledger)
    {"id": "a11y-img-no-alt", "origin": "review-a11y/nome-acessivel", "severity": "MAJOR", "files": UI_RE, "skip_tests": True,
     "pattern": re.compile(r"<img\b(?![^>]*\balt=)[^>]*>"),
     "message": "Tag <img> sem atributo alt.",
     "fix": "Adicione alt descritivo ou alt=\"\" quando decorativa."},
    {"id": "a11y-clickable-div", "origin": "review-a11y/foco", "severity": "MAJOR", "files": UI_RE, "skip_tests": True,
     "pattern": re.compile(r"<(?:div|span)\b[^>]*\bonClick=(?![^>]*(?:role=|tabIndex))[^>]*>"),
     "message": "Elemento não-interativo (div/span) com onClick sem role nem suporte a teclado.",
     "fix": "Use <button type=\"button\"> ou adicione role, tabIndex e handler de teclado."},
    {"id": "a11y-outline-none", "origin": "review-a11y/foco", "severity": "MAJOR", "files": re.compile(r"\.(css|scss|tsx|jsx)$"), "skip_tests": True,
     "pattern": re.compile(r"(?:outline\s*:\s*(?:none|0)\b|outline-none)(?!.*focus-visible)"),
     "message": "Remoção de outline sem substituto :focus-visible quebra navegação por teclado.",
     "fix": "Preserve o anel de foco ou use focus-visible explícito com contraste >= 3:1."},

    # Front
    {"id": "frt-heavy-import", "origin": "review-front/bundle", "severity": "MAJOR", "files": TS_JS_RE, "skip_tests": True,
     "pattern": re.compile(r"^\s*import\s+(?:_\s+from\s+['\"]lodash['\"]|\*\s+as\s+\w+\s+from\s+['\"](?:lucide-react|lodash|@mui/icons-material)['\"])"),
     "message": "Import completo de biblioteca pesada infla o bundle.",
     "fix": "Use import nomeado específico ou sub-path."},

    # Comentários (substitui scan LLM de review-comentarios)
    {"id": "com-banner", "origin": "review-comentarios/banner", "severity": "MINOR", "files": CODE_RE, "skip_tests": True,
     "pattern": re.compile(r"^\s*(?://|#)\s*[=\-*]{6,}"),
     "message": "Comentário decorativo/banner sem informação.",
     "fix": "Remova o banner; use estrutura de módulos/funções."},
    {"id": "com-todo-sem-dono", "origin": "review-comentarios/todo", "severity": "MINOR", "files": CODE_RE, "skip_tests": True,
     "pattern": re.compile(r"\bTODO\b(?!\s*\([^)]+\)|\s*#\d+)"),
     "message": "TODO sem dono ou referência de issue.",
     "fix": "Resolva agora ou vincule a uma issue (ex.: TODO(#123))."},

    # Legibilidade
    {"id": "leg-nested-ternary", "origin": "review-legibilidade/complexidade", "severity": "MAJOR", "files": TS_JS_RE, "skip_tests": True,
     "pattern": re.compile(r"\?[^?:;]+\?[^?:;]+:"),
     "message": "Ternário aninhado prejudica legibilidade.",
     "fix": "Extraia para if/else com early return ou tabela de mapeamento."},
]


def _git(repo: str, *args: str) -> str:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout


def added_lines(repo: str, base: str, uncommitted: bool):
    merge_base = _git(repo, "merge-base", base, "HEAD").strip()
    diff = _git(repo, "diff", "--unified=0", "--no-color", merge_base if uncommitted else f"{merge_base}...HEAD")
    out = []
    current, line_no = None, 0
    for line in diff.splitlines():
        if line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            line_no = int(m.group(1)) if m else 0
        elif current and line.startswith("+"):
            out.append((current, line_no, line[1:]))
            line_no += 1
    if uncommitted:
        for name in _git(repo, "ls-files", "--others", "--exclude-standard").splitlines():
            p = os.path.join(repo, name)
            try:
                with open(p, encoding="utf-8") as f:
                    for n, txt in enumerate(f, 1):
                        out.append((name, n, txt.rstrip("\n")))
            except (UnicodeDecodeError, OSError):
                continue
    return out


def scan(repo: str, base: str, uncommitted: bool) -> dict:
    lines = added_lines(repo, base, uncommitted)
    findings = []
    by_origin = {}
    for file, line_no, text in lines:
        is_test = bool(TEST_FILE_RE.search(file))
        for rule in RULES:
            if rule["skip_tests"] and is_test:
                continue
            if not rule["files"].search(file):
                continue
            if rule["pattern"].search(text):
                idx = len(findings) + 1
                findings.append({
                    "id": f"STC-{idx:03d}",
                    "agent": "static-scan",
                    "severity": rule["severity"],
                    "confidence": "alta",
                    "category": rule["id"],
                    "location": {"repo": os.path.basename(os.path.abspath(repo)), "file": file, "lines": str(line_no)},
                    "evidence": text.strip()[:300],
                    "problem": rule["message"],
                    "fix": rule["fix"],
                    "auto_fixable": rule["severity"] == "MINOR",
                    "effort": "S",
                    "refs": [rule["origin"]],
                    "introduced_by_diff": True,
                    "verification": "confirmado",
                    "proof_level": 2,
                })
                by_origin[rule["origin"]] = by_origin.get(rule["origin"], 0) + 1
    return {
        "agent": "static-scan",
        "summary": f"{len(findings)} achados determinísticos em 0 tokens.",
        "by_origin": by_origin,
        "findings": findings,
    }


def main():
    parser = argparse.ArgumentParser(description="Scanner determinístico do master-review (0 tokens)")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--base", required=True)
    parser.add_argument("--uncommitted", action="store_true")
    args = parser.parse_args()
    print(json.dumps(scan(args.repo, args.base, args.uncommitted), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
