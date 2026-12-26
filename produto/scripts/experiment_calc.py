#!/usr/bin/env python3
"""Calculadora estatística e de priorização para a /produto (0 tokens, stdlib pura).

Comandos:
  experiment_calc.py sample-size --baseline 0.05 --mde 0.10 [--daily-traffic 1000] [--variants 2] [--alpha 0.05] [--power 0.80]
  experiment_calc.py srm --observed 10000,9600 [--expected 0.5,0.5]
  experiment_calc.py rice --items '[{"name":"A","reach":1000,"impact":2,"confidence":0.8,"effort":2}]'
"""
import argparse
import json
import math
import statistics
import sys


def norm_ppf(p: float) -> float:
    return statistics.NormalDist().inv_cdf(p)


def chi2_sf_1df(x: float) -> float:
    # Para 1 grau de liberdade (2 variantes): P(Chi2_1 >= x) = erfc(sqrt(x / 2))
    return math.erfc(math.sqrt(max(0.0, x) / 2.0))


def cmd_sample_size(args) -> int:
    p1 = args.baseline
    if not (0 < p1 < 1):
        print(json.dumps({"error": "baseline deve estar entre 0 e 1 (ex.: 0.05 para 5%)"}), file=sys.stderr)
        return 2
    mde_abs = p1 * args.mde if args.relative else args.mde
    p2 = p1 + mde_abs
    if not (0 < p2 < 1) or mde_abs == 0:
        print(json.dumps({"error": "MDE resulta em taxa inválida"}), file=sys.stderr)
        return 2

    z_alpha = norm_ppf(1.0 - args.alpha / 2.0)
    z_beta = norm_ppf(args.power)
    p_pool = (p1 + p2) / 2.0
    var_pool = 2.0 * p_pool * (1.0 - p_pool)
    var_ind = p1 * (1.0 - p1) + p2 * (1.0 - p2)
    n_per_variant = math.ceil(((z_alpha * math.sqrt(var_pool) + z_beta * math.sqrt(var_ind)) ** 2) / (mde_abs ** 2))
    total = n_per_variant * args.variants

    days = math.ceil(total / args.daily_traffic) if args.daily_traffic and args.daily_traffic > 0 else None
    viavel = days is None or days <= 45
    nota = (
        "Viável para Teste A/B." if viavel
        else f"Tráfego baixo ({days} dias > 45 dias). Evite A/B longo; valide com teste de usabilidade/qualitativo."
    )
    print(json.dumps({
        "baseline": p1,
        "target_rate": round(p2, 6),
        "mde_abs": round(mde_abs, 6),
        "variants": args.variants,
        "alpha": args.alpha,
        "power": args.power,
        "sample_per_variant": n_per_variant,
        "total_sample": total,
        "estimated_days": days,
        "ab_viable": viavel,
        "recommendation": nota,
    }, ensure_ascii=False, indent=2))
    return 0


def cmd_srm(args) -> int:
    obs = [float(x) for x in args.observed.split(",") if x.strip()]
    if len(obs) < 2:
        print(json.dumps({"error": "informe ao menos 2 grupos em --observed"}), file=sys.stderr)
        return 2
    total = sum(obs)
    if args.expected:
        exp_ratios = [float(x) for x in args.expected.split(",") if x.strip()]
        s = sum(exp_ratios)
        exp = [total * (r / s) for r in exp_ratios]
    else:
        exp = [total / len(obs)] * len(obs)

    chi2 = sum(((o - e) ** 2) / e for o, e in zip(obs, exp) if e > 0)
    p_val = chi2_sf_1df(chi2) if len(obs) == 2 else None
    srm_detected = (p_val < 0.01) if p_val is not None else (chi2 > 13.82)
    print(json.dumps({
        "observed": obs,
        "expected": [round(e, 2) for e in exp],
        "chi2": round(chi2, 4),
        "p_value": round(p_val, 6) if p_val is not None else None,
        "srm_detected": srm_detected,
        "verdict": "SRM DETECTADO: experimento enviesado, não tome decisão antes de corrigir o split." if srm_detected else "Split íntegro (sem SRM).",
    }, ensure_ascii=False, indent=2))
    return 1 if srm_detected else 0


def cmd_rice(args) -> int:
    items = json.loads(args.items)
    ranked = []
    for it in items:
        effort = max(0.1, float(it.get("effort", 1)))
        score = (float(it.get("reach", 1)) * float(it.get("impact", 1)) * float(it.get("confidence", 1))) / effort
        ranked.append({**it, "rice_score": round(score, 2)})
    ranked.sort(key=lambda x: x["rice_score"], reverse=True)
    print(json.dumps(ranked, ensure_ascii=False, indent=2))
    return 0


def main():
    parser = argparse.ArgumentParser(description="Calculadora de experimentos A/B, SRM e priorização RICE")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("sample-size")
    p1.add_argument("--baseline", type=float, required=True)
    p1.add_argument("--mde", type=float, required=True)
    p1.add_argument("--absolute", action="store_true", help="Trata --mde como diferença absoluta em vez de relativa")
    p1.add_argument("--daily-traffic", type=int, default=0)
    p1.add_argument("--variants", type=int, default=2)
    p1.add_argument("--alpha", type=float, default=0.05)
    p1.add_argument("--power", type=float, default=0.80)

    p2 = sub.add_parser("srm")
    p2.add_argument("--observed", required=True)
    p2.add_argument("--expected", default="")

    p3 = sub.add_parser("rice")
    p3.add_argument("--items", required=True)

    args = parser.parse_args()
    if args.cmd == "sample-size":
        args.relative = not args.absolute
        return cmd_sample_size(args)
    if args.cmd == "srm":
        return cmd_srm(args)
    return cmd_rice(args)


if __name__ == "__main__":
    sys.exit(main())
