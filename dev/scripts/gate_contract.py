#!/usr/bin/env python3
"""Valida o contrato estruturado de saída do gate final (gate-result) e impede falso-positivo com checks not_run.

Uso:
  gate_contract.py validate <arquivo.json | ->
  gate_contract.py extract <arquivo.md | ->
Sai 0 se válido e não-bloqueante, 1 se bloqueante/not_run em check obrigatório, 2 se contrato inválido.
"""
import json
import re
import sys

VALID_STATUS = {"pass", "warn", "fail", "not_run"}
VALID_CHECK_STATUS = {"pass", "fail", "not_run", "skipped"}
BLOCK_RE = re.compile(r"```gate-result\s*\n(.*?)\n```", re.S)


def extract_last_block(text: str) -> dict:
    matches = BLOCK_RE.findall(text)
    if not matches:
        raise ValueError("bloco ```gate-result ausente")
    return json.loads(matches[-1])


def validate_payload(data: dict) -> tuple[bool, list[str]]:
    errors = []
    if not isinstance(data, dict):
        return False, ["payload deve ser objeto JSON"]
    if data.get("schema_version") != 1:
        errors.append("schema_version deve ser 1")
    if data.get("status") not in VALID_STATUS:
        errors.append(f"status inválido: {data.get('status')}")
    if not isinstance(data.get("blocking"), bool):
        errors.append("blocking deve ser boolean")
    if not isinstance(data.get("blockers"), list):
        errors.append("blockers deve ser lista")
    if not isinstance(data.get("affected_files"), list):
        errors.append("affected_files deve ser lista")

    checks = data.get("checks", [])
    if not isinstance(checks, list):
        errors.append("checks deve ser lista")
    else:
        for i, chk in enumerate(checks):
            if not isinstance(chk, dict) or not chk.get("name"):
                errors.append(f"checks[{i}] sem name")
                continue
            st = chk.get("status")
            if st not in VALID_CHECK_STATUS:
                errors.append(f"checks[{i}].status inválido: {st}")
            # Regra inviolável: check obrigatório not_run ou fail não pode coexistir com status=pass
            if chk.get("required", True) and st in ("not_run", "fail") and data.get("status") == "pass":
                errors.append(f"check obrigatório '{chk['name']}' está '{st}', logo gate não pode ser 'pass'")

    if data.get("status") == "fail" and not data.get("blocking"):
        errors.append("status='fail' exige blocking=true")
    if data.get("blockers") and data.get("status") == "pass":
        errors.append("status='pass' não pode ter blockers")

    return len(errors) == 0, errors


def read_input(arg: str) -> str:
    if arg == "-":
        return sys.stdin.read()
    with open(arg, encoding="utf-8") as f:
        return f.read()


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("validate", "extract"):
        print("uso: gate_contract.py <validate|extract> <arquivo | ->", file=sys.stderr)
        return 2
    mode, src = sys.argv[1], sys.argv[2]
    try:
        raw = read_input(src)
        data = extract_last_block(raw) if mode == "extract" else json.loads(raw)
    except Exception as exc:
        print(json.dumps({"valid": False, "errors": [str(exc)]}, ensure_ascii=False))
        return 2

    ok, errors = validate_payload(data)
    out = {"valid": ok, "errors": errors, "status": data.get("status"), "blocking": data.get("blocking")}
    print(json.dumps(out, ensure_ascii=False))
    if not ok:
        return 2
    return 1 if data.get("blocking") or data.get("status") in ("fail", "not_run") else 0


if __name__ == "__main__":
    sys.exit(main())
