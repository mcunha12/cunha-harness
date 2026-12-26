#!/usr/bin/env python3
"""Estimador determinístico de custo mensal de features com IA/LLM antes de ir para dev (0 tokens).

Baseado na aula 'Economia de tokens na prática' (PM3 AI Product Builder).
Uso:
  ai_cost_estimator.py --model flash --users 5000 --calls-per-user 20 --in-tokens 2000 --out-tokens 500 [--cache-hit 0.5] [--max-per-user 0.50]
"""
import argparse
import json
import sys

# Preços de referência aproximados em USD por 1M tokens (input, cached_input, output)
MODELS = {
    "flash-lite": (0.10, 0.025, 0.40),
    "flash": (0.30, 0.075, 2.50),
    "pro": (1.25, 0.31, 10.00),
    "haiku": (0.80, 0.08, 4.00),
    "sonnet": (3.00, 0.30, 15.00),
    "opus": (15.00, 1.50, 75.00),
    "gpt-5-mini": (0.25, 0.025, 2.00),
    "gpt-5": (1.25, 0.125, 10.00),
}


def main():
    parser = argparse.ArgumentParser(description="Estimador de custo mensal de features com IA")
    parser.add_argument("--model", choices=sorted(MODELS), default="flash")
    parser.add_argument("--users", type=int, required=True, help="Usuários ativos/mês usando a feature")
    parser.add_argument("--calls-per-user", type=float, required=True, help="Chamadas LLM por usuário/mês")
    parser.add_argument("--in-tokens", type=int, required=True, help="Tokens médios de entrada por chamada")
    parser.add_argument("--out-tokens", type=int, required=True, help="Tokens médios de saída por chamada")
    parser.add_argument("--cache-hit", type=float, default=0.0, help="Fração de input atendida por prompt cache (0..1)")
    parser.add_argument("--max-per-user", type=float, default=0.0, help="Teto opcional em USD por usuário/mês")
    args = parser.parse_args()

    in_price, cache_price, out_price = MODELS[args.model]
    total_calls = args.users * args.calls_per_user
    cached_frac = max(0.0, min(1.0, args.cache_hit))
    fresh_in = args.in_tokens * (1.0 - cached_frac)
    cached_in = args.in_tokens * cached_frac

    cost_per_call = (fresh_in * in_price + cached_in * cache_price + args.out_tokens * out_price) / 1_000_000.0
    cost_per_user = cost_per_call * args.calls_per_user
    monthly_total = cost_per_call * total_calls
    over_budget = args.max_per_user > 0 and cost_per_user > args.max_per_user

    print(json.dumps({
        "model": args.model,
        "monthly_calls": int(round(total_calls)),
        "cost_per_call_usd": round(cost_per_call, 6),
        "cost_per_user_month_usd": round(cost_per_user, 4),
        "monthly_total_usd": round(monthly_total, 2),
        "cache_hit_rate": cached_frac,
        "over_budget": over_budget,
    }, ensure_ascii=False, indent=2))
    return 1 if over_budget else 0


if __name__ == "__main__":
    sys.exit(main())
