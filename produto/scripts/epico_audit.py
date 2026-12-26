#!/usr/bin/env python3
"""Linter determinístico do epico.md da /produto (0 tokens).

Valida estrutura (seções 1..8), ausência de implementação após §8, hipótese/riscos,
rastreabilidade US -> RN e F#, Guardrail Metrics em §8, ausência de PII no Tracking Plan
e checklist CORE quando o épico envolve IA/LLM.

Uso:
  epico_audit.py <caminho/epico.md>
Sai 0 se zero erros bloqueantes, 1 se houver falhas.
"""
import json
import pathlib
import re
import sys

PII_RE = re.compile(r"\b(cpf|cnpj|rg|senha|password|telefone|celular|e-?mail|endere[cç]o|credit_?card)\b", re.I)
AI_RE = re.compile(r"\b(llm|gpt|claude|gemini|openai|anthropic|prompt|rag|alucina[cç][aã]o|intelig[eê]ncia artificial|modelo de ia|agente de ia)\b", re.I)


def audit(text: str) -> dict:
    errors = []
    warnings = []

    # 1. Seções obrigatórias 1..8
    headings = re.findall(r"^##\s+(\d+)\.\s+(.+)$", text, re.M)
    nums = [int(n) for n, _ in headings]
    for req in range(1, 9):
        if req not in nums:
            errors.append(f"Seção obrigatória '## {req}.' ausente no épico.")
    if any(n > 8 for n in nums):
        errors.append("Há seção após '## 8.' — o épico termina em '## 8. Analytics e medição' (sem seção de implementação).")

    # 2. Hipótese verificável e Riscos/CSD
    if not re.search(r"hip[oó]tese", text, re.I):
        warnings.append("Nenhuma hipótese verificável explícita encontrada (recomendado: 'Se fizermos X, esperamos Y porque Z').")
    if not re.search(r"(risco|suposi[cç][aã]o|\bCSD\b)", text, re.I):
        warnings.append("Nenhum mapeamento de riscos ou suposições (4 Riscos / CSD) encontrado.")

    # 3. Rastreabilidade US -> RN e Telas: F#
    us_blocks = re.split(r"(?=^###\s+US-\d+)", text, flags=re.M)
    us_count = 0
    for blk in us_blocks:
        m = re.match(r"^###\s+(US-\d+)", blk)
        if not m:
            continue
        us_count += 1
        uid = m.group(1)
        if not re.search(r"\bRN-\d+\b", blk):
            errors.append(f"{uid} não cita nenhuma regra de negócio (RN-xx).")
        if not re.search(r"Telas:\s*(?:F\d+|nenhuma)", blk, re.I):
            errors.append(f"{uid} não termina com 'Telas: F<n>' ou 'Telas: nenhuma.'.")
    if us_count == 0:
        errors.append("Nenhuma User Story (### US-01) encontrada.")

    # 4. Seção 8: Guardrail Metrics + Tracking Plan sem PII
    sec8_match = re.search(r"^##\s+8\..*", text, re.M | re.S)
    if sec8_match:
        sec8 = sec8_match.group(0)
        if not re.search(r"(guardrail|trade-?off|contra-?m[eé]trica)", sec8, re.I):
            warnings.append("§8 sem métrica de trade-off / Guardrail (o que não pode piorar enquanto o KPI principal sobe).")
        table_lines = [l for l in sec8.splitlines() if l.strip().startswith("|")]
        for tl in table_lines:
            # Ignora linha de cabeçalho ou frase de proibição ("sem PII")
            if re.search(r"sem\s+pii|propriedades", tl, re.I):
                continue
            pii = PII_RE.findall(tl)
            if pii:
                errors.append(f"Possível PII no Tracking Plan (§8): {sorted(set(pii))} na linha '{tl[:80]}'.")

    # 5. Se toca IA/LLM, exige checklist CORE (autonomia, fallback, guardrail, eval)
    if AI_RE.search(text):
        for term, label in [
            (r"autonomia|human[- ]in[- ]the[- ]loop|revis[aã]o humana|confirma[cç][aã]o", "nível de autonomia / human-in-the-loop"),
            (r"fallback|quando.*erra|n[aã]o souber|indispon[ií]vel", "fallback quando a IA errar ou falhar"),
            (r"guardrail|limite|alucina[cç][aã]o|seguran[cç]a", "guardrails contra alucinação/abuso"),
            (r"\beval\b|evals|qualidade.*resposta|taxa de edi[cç][aã]o|dismiss", "critério de avaliação / Evals"),
        ]:
            if not re.search(term, text, re.I):
                warnings.append(f"Épico menciona IA/LLM mas não especifica: {label} (metodologia CORE).")

    return {
        "ok": len(errors) == 0,
        "us_count": us_count,
        "has_ai_scope": bool(AI_RE.search(text)),
        "errors": errors,
        "warnings": warnings,
    }


def main():
    if len(sys.argv) < 2:
        print("uso: epico_audit.py <caminho/epico.md>", file=sys.stderr)
        return 2
    p = pathlib.Path(sys.argv[1])
    if not p.is_file():
        print(json.dumps({"error": f"arquivo não encontrado: {p}"}, ensure_ascii=False), file=sys.stderr)
        return 2
    res = audit(p.read_text(encoding="utf-8"))
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
