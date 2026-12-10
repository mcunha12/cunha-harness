#!/usr/bin/env python3
"""Especialistas do gate curto do /dev, escolhidos por regex nas linhas adicionadas e nos caminhos do diff."""
import argparse
import json
import re
import subprocess
import sys

SKIPPED_PATH = re.compile(
    r"(^|/)(__tests__|tests?|e2e|fixtures?)/|\.(test|spec)\.[cm]?[jt]sx?$"
    r"|\.(md|css|scss|json|lock|lockb|snap|svg|png|jpe?g|webp)$")
LINE_TRIGGERS = {
    "seguranca": re.compile(
        r"\b(auth|login|logout|password|passwd|senha|token|secret|segredo|credential|api[_-]?key|apikey|session|sessao"
        r"|jwt|oauth|cookie|cors|crypto|hmac|eval|exec|subprocess|child_process|dangerouslySetInnerHTML)\b"
        r"|authenticat|authoriz|autentic|autoriz|service_role|permiss", re.I),
    "queries": re.compile(
        r"\.(from|rpc)\(\s*[\"'`]|\bselect\s+[\w*,.\s]+\s+from\b|\binsert\s+into\b|\bupdate\s+\w+\s+set\b"
        r"|\bdelete\s+from\b|\.query\(|\bprisma\.", re.I),
    "resiliencia": re.compile(r"\b(fetch|axios|got|ky)\s*\(|\bfunctions\.invoke\(|\bhttps?\.request\(|XMLHttpRequest"),
    "ia": re.compile(
        r"openrouter|openai|anthropic|@ai-sdk|langchain|gemini|deepseek|chat/completions|messages\.create"
        r"|generateText|streamText|\bllm\b|\bprompt\b", re.I),
}
PATH_TRIGGERS = {"migrations": re.compile(r"(^|/)(migrations?|alembic)/|schema\.prisma$|\.sql$")}


def _git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True, timeout=60).stdout


def _added_lines(repo, base):
    path = None
    for line in _git(repo, "diff", "--unified=0", "--no-color", f"{base}...HEAD").splitlines():
        if line.startswith("+++ "):
            path = line[len("+++ b/"):] if line.startswith("+++ b/") else None
        elif line.startswith("+") and path:
            yield path, line[1:]


def scope(repo, base):
    motivos = {}
    for path in _git(repo, "diff", "--name-only", f"{base}...HEAD").splitlines():
        for name, pattern in PATH_TRIGGERS.items():
            if name not in motivos and pattern.search(path):
                motivos[name] = path
    for path, line in _added_lines(repo, base):
        if SKIPPED_PATH.search(path):
            continue
        for name, pattern in LINE_TRIGGERS.items():
            if name not in motivos and pattern.search(line):
                motivos[name] = f"{path}: {line.strip()[:120]}"
    return {"only": sorted(motivos), "motivos": motivos}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Especialistas do gate curto do /dev.")
    parser.add_argument("--repo", required=True)
    parser.add_argument("--base", required=True)
    args = parser.parse_args(argv)
    try:
        result = scope(args.repo, args.base)
    except (subprocess.SubprocessError, OSError) as error:
        print(f"gate_scope: git falhou: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
