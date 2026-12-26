#!/usr/bin/env python3
"""Roteador determinístico de Review Pods, domínios da code-guard e overrides de risco (0 tokens).

Substitui o roteamento manual propenso a domain_missed (descoberto no ledger: resiliencia 64x, contratos 47x, a11y 38x).
Agrupa os 18 especialistas em 5 Review Pods coesos (~55% menos tokens de scan), isolando temas críticos com override.

Uso:
  smart_route.py --repo <dir> --base <branch> [--uncommitted]
"""
import argparse
import json
import re
import subprocess
import sys

IGNORE_RE = re.compile(r"(^|/)(dist|build|coverage|vendor|node_modules)/|(\.lock|\.lockb|\.snap|\.min\.js)$|package-lock\.json|pnpm-lock\.yaml|yarn\.lock")
CODE_RE = re.compile(r"\.(ts|tsx|js|jsx|mts|cts|py|go|rs|vue|svelte|sql|prisma)$")
UI_RE = re.compile(r"\.(tsx|jsx|vue|svelte|css|scss)$")
SERVER_RE = re.compile(r"(^|/)(api|server|backend|bff|controllers?|services?|handlers?|workers?|consumers?|repositories?|routes?)/|\.(controller|service|repository|handler|resolver|module|guard)\.ts$")
CONTRACT_RE = re.compile(r"(dto|schema|contract|openapi|swagger|controller|route|event|webhook|remoteEntry|federation)", re.I)
MIG_RE = re.compile(r"(^|/)(migrations?|alembic)/|schema\.prisma$|\.sql$")
TEST_RE = re.compile(r"(^|/)(__tests__|tests?|e2e)/|\.(test|spec)\.[cm]?[jt]sx?$")

LINE_PATTERNS = {
    "seguranca": re.compile(r"\b(auth|jwt|oauth|session|cookie|cors|rbac|permission|permiss|password|senha|secret|token|crypto|hmac|tenant|webhook|stripe|pagarme|asaas|pix|checkout|billing|cobranca|payment)\b", re.I),
    "queries": re.compile(r"\.(from|rpc|query)\(|\b(SELECT|INSERT|UPDATE|DELETE)\b|\bprisma\.|\bcreateQueryBuilder\b|\bredis\b", re.I),
    "resiliencia": re.compile(r"\b(fetch|axios|got|ky|retry|timeout|AbortController|queue|bull|sqs|kafka|rabbitmq|webhook|catch)\b", re.I),
    "ia": re.compile(r"\b(openai|anthropic|gemini|openrouter|langchain|@ai-sdk|generateText|streamText|mcp|prompt|llm)\b", re.I),
    "contratos": re.compile(r"\b(@Body|@Query|@Param|z\.object|class-validator|BaseModel|FastAPI|@Post|@Put|@Patch|@Delete)\b"),
    "dinheiro": re.compile(r"\b(price|amount|cents|centavos|billing|invoice|subscription|payment|pix|stripe|pagarme|desconto|parcela)\b", re.I),
}


def _git(repo: str, *args: str) -> str:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout


def route(repo: str, base: str, uncommitted: bool) -> dict:
    merge_base = _git(repo, "merge-base", base, "HEAD").strip()
    ref = merge_base if uncommitted else f"{merge_base}...HEAD"
    raw_files = _git(repo, "diff", "--name-only", ref).splitlines()
    if uncommitted:
        raw_files += _git(repo, "ls-files", "--others", "--exclude-standard").splitlines()
    files = sorted({f for f in raw_files if f and not IGNORE_RE.search(f)})

    diff_text = _git(repo, "diff", "--unified=0", "--no-color", ref)
    added_by_file = {}
    cur = None
    for line in diff_text.splitlines():
        if line.startswith("+++ "):
            cur = line[6:] if line.startswith("+++ b/") else None
        elif cur and line.startswith("+"):
            added_by_file.setdefault(cur, []).append(line[1:])

    has_code = any(CODE_RE.search(f) and not TEST_RE.search(f) for f in files)
    ui_files = [f for f in files if UI_RE.search(f) and not TEST_RE.search(f)]
    mig_files = [f for f in files if MIG_RE.search(f)]
    server_files = [f for f in files if SERVER_RE.search(f) and not TEST_RE.search(f)]
    contract_files = [f for f in files if CONTRACT_RE.search(f) and not TEST_RE.search(f)]
    test_files = [f for f in files if TEST_RE.search(f)]

    hits = {k: [] for k in LINE_PATTERNS}
    for f, lines in added_by_file.items():
        if IGNORE_RE.search(f) or TEST_RE.search(f):
            continue
        blob = "\n".join(lines)
        for k, pat in LINE_PATTERNS.items():
            if pat.search(blob):
                hits[k].append(f)

    pods = {}
    if has_code:
        core_specs = ["clean", "dry", "legibilidade", "tipagem"]
        if len(files) >= 8:
            core_specs += ["modularidade", "arquitetura"]
        pods["core-design"] = {
            "specialists": core_specs,
            "files": [f for f in files if CODE_RE.search(f) and not TEST_RE.search(f)],
        }

    sec_specs = []
    sec_files = sorted(set(hits["seguranca"] + contract_files + hits["contratos"] + hits["ia"] + hits["dinheiro"]))
    if has_code:
        sec_specs.append("seguranca")
    if contract_files or hits["contratos"]:
        sec_specs.append("contratos")
    if hits["ia"]:
        sec_specs.append("ia")
    if sec_specs and (sec_files or has_code):
        pods["seguranca-contratos"] = {
            "specialists": sec_specs,
            "files": sec_files or [f for f in files if CODE_RE.search(f) and not TEST_RE.search(f)],
        }

    data_specs = []
    data_files = sorted(set(server_files + mig_files + hits["queries"] + hits["resiliencia"]))
    if hits["queries"] or server_files:
        data_specs.append("queries")
    if mig_files:
        data_specs.append("migrations")
    if server_files or hits["resiliencia"]:
        data_specs += ["resiliencia", "observabilidade"]
    if data_specs:
        pods["dados-runtime"] = {
            "specialists": sorted(set(data_specs)),
            "files": data_files or files,
        }

    if ui_files:
        pods["ui-experiencia"] = {
            "specialists": ["front", "a11y", "ux"],
            "files": ui_files,
        }

    if has_code or test_files:
        pods["adversarial"] = {
            "specialists": ["roast", "spec", "test-audit"],
            "files": files,
        }

    # Overrides automáticos para temas de alto risco (saem do pod para rodar dedicados)
    overrides = {}
    if hits["seguranca"] or hits["dinheiro"]:
        overrides["seguranca"] = "high"
    if mig_files:
        overrides["migrations"] = "high"
    if hits["dinheiro"] and (contract_files or hits["contratos"]):
        overrides["contratos"] = "high"

    # Domínios da code-guard que devem estar carregados (elimina domain_missed)
    domains = set()
    if ui_files:
        domains.update(["front", "a11y", "ux"])
    if contract_files or hits["contratos"]:
        domains.add("contratos")
    if hits["queries"] or server_files:
        domains.add("queries")
    if mig_files:
        domains.add("migrations")
    if server_files or hits["resiliencia"]:
        domains.update(["resiliencia", "observabilidade"])
    if hits["ia"]:
        domains.add("ia")
    if len(files) >= 8:
        domains.update(["modularidade", "arquitetura"])

    mode = "full" if overrides else ("lean" if len(files) > 5 else "curto")
    return {
        "files_count": len(files),
        "has_ui": bool(ui_files),
        "recommended_mode": mode,
        "dedicated_overrides": overrides,
        "code_guard_domains": sorted(domains),
        "pods": pods,
    }


def main():
    parser = argparse.ArgumentParser(description="Roteador determinístico de Review Pods do master-review (0 tokens)")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--base", required=True)
    parser.add_argument("--uncommitted", action="store_true")
    args = parser.parse_args()
    print(json.dumps(route(args.repo, args.base, args.uncommitted), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
