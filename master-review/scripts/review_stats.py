#!/usr/bin/env python3
"""Analisa o ledger.jsonl da code-guard para calibrar o master-review (0 tokens).

Mostra:
- Ranking de especialistas por volume de BLOCKER e MAJOR confirmados
- Top identidades (especialista:categoria) recorrentes candidatas a virar checagem determinística em static_scan.py
- Taxa de achados já cobertos por domínios carregados vs. lacunas de roteamento

Uso:
  review_stats.py [--ledger ~/.cunha-harness/code-guard/ledger.jsonl] [--top 20]
"""
import argparse
import collections
import json
import os
import pathlib
import sys

DEFAULT_LEDGER = pathlib.Path(
    os.environ.get("CODE_GUARD_LEDGER")
    or (pathlib.Path.home() / ".cunha-harness/code-guard/ledger.jsonl")
)


def analyze(ledger_path: pathlib.Path, top_n: int) -> dict:
    if not ledger_path.is_file():
        return {"error": f"ledger não encontrado: {ledger_path}", "total": 0}

    by_agent = collections.Counter()
    by_agent_sev = collections.defaultdict(lambda: collections.Counter())
    by_identity = collections.Counter()
    by_identity_features = collections.defaultdict(set)
    domain_missed = collections.Counter()
    total = 0

    for raw in ledger_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        raw = raw.strip()
        if not raw:
            continue
        try:
            row = json.loads(raw)
        except ValueError:
            continue
        total += 1
        agent = row.get("agent") or "desconhecido"
        sev = (row.get("severity") or "MAJOR").upper()
        ident = row.get("identity") or f"{agent}:{row.get('category', 'geral')}"
        feat = row.get("feature") or "avulsa"

        by_agent[agent] += 1
        by_agent_sev[agent][sev] += 1
        by_identity[ident] += 1
        by_identity_features[ident].add(feat)
        if row.get("domain_loaded") is False:
            domain_missed[agent] += 1

    agents_ranked = [
        {
            "agent": agent,
            "total": count,
            "blocker": by_agent_sev[agent].get("BLOCKER", 0),
            "major": by_agent_sev[agent].get("MAJOR", 0),
            "domain_missed": domain_missed.get(agent, 0),
        }
        for agent, count in by_agent.most_common()
    ]

    recurring = [
        {
            "identity": ident,
            "count": count,
            "features": len(by_identity_features[ident]),
        }
        for ident, count in by_identity.most_common(top_n)
        if count >= 2
    ]

    return {
        "ledger": str(ledger_path),
        "total_findings": total,
        "agents": agents_ranked,
        "top_recurring": recurring,
    }


def main():
    parser = argparse.ArgumentParser(description="Estatísticas do ledger para calibrar o master-review")
    parser.add_argument("--ledger", default=str(DEFAULT_LEDGER))
    parser.add_argument("--top", type=int, default=20)
    args = parser.parse_args()
    res = analyze(pathlib.Path(os.path.expanduser(args.ledger)), args.top)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if "error" not in res else 1


if __name__ == "__main__":
    sys.exit(main())
