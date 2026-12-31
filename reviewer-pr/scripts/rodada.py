#!/usr/bin/env python3
"""Mecânica das rodadas do reviewer-pr: abrir, montar, postar, revisado, limpar, novo."""
import argparse
import json
import re
import subprocess
import sys
import time
import urllib.parse
from datetime import date
from pathlib import Path

RAIZ = Path.home() / ".claude/reviews"
PARADO_S = 480
GRAVES = ("BLOCKER", "MAJOR")


def sh(*cmd, cwd=None, entrada=None):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, input=entrada, capture_output=True, text=True, errors="replace")
    if r.returncode:
        raise SystemExit(f"falhou: {' '.join(map(str, cmd[:6]))}\n{r.stderr.strip() or r.stdout.strip()}")
    return r.stdout


def ler(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def gravar(p, dado):
    p = Path(p)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(dado, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


def da_url(url):
    m = re.search(r"https?://([^/]+)/(.+?)/(?:-/)?(pull|merge_requests)/(\d+)", url)
    if not m:
        raise SystemExit("URL de PR ou MR não reconhecida")
    return {"host": m[1], "repo": m[2], "tipo": "github" if m[3] == "pull" else "gitlab", "numero": int(m[4])}


def api(loop, sufixo="", paginado=False):
    if loop["tipo"] == "github":
        cmd = ["gh", "api", "--hostname", loop["host"], f"repos/{loop['repo']}/{sufixo}"]
    else:
        projeto = urllib.parse.quote(loop["repo"], safe="")
        cmd = ["glab", "api", "--hostname", loop["host"], f"projects/{projeto}/{sufixo}"]
    if not paginado:
        return json.loads(sh(*cmd))
    texto, itens, pos = sh(*cmd, "--paginate"), [], 0
    while pos < len(texto.rstrip()):
        pagina, fim = json.JSONDecoder().raw_decode(texto, pos)
        itens += pagina
        pos = fim + len(texto[fim:]) - len(texto[fim:].lstrip())
    return itens


def situacao(loop):
    if loop["tipo"] == "github":
        d = api(loop, f"pulls/{loop['numero']}")
        return {"head": d["head"]["sha"], "base": d["base"]["ref"], "aberto": d["state"] == "open",
                "merge": d["merge_commit_sha"] if d["merged"] else None,
                "titulo": d["title"], "autor": d["user"]["login"], "corpo": d["body"] or ""}
    d = api(loop, f"merge_requests/{loop['numero']}")
    return {"head": d["sha"], "base": d["target_branch"], "aberto": d["state"] == "opened",
            "merge": d.get("merge_commit_sha") if d["state"] == "merged" else None,
            "titulo": d["title"], "autor": d["author"]["username"], "corpo": d["description"] or ""}


def conversa(loop):
    n = loop["numero"]
    if loop["tipo"] == "github":
        return {nome: api(loop, rota, paginado=True) for nome, rota in (
            ("comentarios", f"issues/{n}/comments"), ("na_linha", f"pulls/{n}/comments"),
            ("reviews", f"pulls/{n}/reviews"))}
    return {"discussions": api(loop, f"merge_requests/{n}/discussions", paginado=True)}


def pasta_da_rodada(pasta, loop):
    return pasta / f"r{loop['rodada']}"


def anteriores(pasta, rodada):
    antes = pasta / f"r{rodada}"
    minors = antes / "minors.json"
    return {"graves": ler(antes / "verified.json"), "minors": ler(minors) if minors.exists() else [],
            "resumo": (antes / "resumo.md").read_text(encoding="utf-8")}


def abrir(a):
    alvo = da_url(a.url)
    clone = Path(sh("git", "rev-parse", "--show-toplevel", cwd=a.clone).strip())
    if alvo["repo"].lower() not in sh("git", "remote", "-v", cwd=clone).lower():
        raise SystemExit(f"{clone} não é um clone de {alvo['repo']}")
    pasta = RAIZ / alvo["repo"].split("/")[-1] / f"pr{alvo['numero']}"
    arq = pasta / "loop.json"
    loop = ler(arq) if arq.exists() else {**alvo, "url": a.url, "rodada": 0, "revisado": None, "historico": []}
    if (loop["host"], loop["repo"]) != (alvo["host"], alvo["repo"]):
        raise SystemExit(f"{pasta} é de {loop['host']}/{loop['repo']}")
    pr = situacao(loop)
    if not pr["aberto"] and not pr["merge"]:
        raise SystemExit("o PR foi fechado sem merge")
    if pr["head"] == loop["revisado"]:
        raise SystemExit(f"o head {pr['head'][:9]} já foi revisado")
    loop["rodada"] = len(loop["historico"]) + 1
    r = pasta_da_rodada(pasta, loop)
    if (r / "wt").exists():
        raise SystemExit(f"{r} já está aberta; retome por ela ou rode `limpar`")
    for sub in ("out", "proofs"):
        (r / sub).mkdir(parents=True, exist_ok=True)
    ref = f"refs/review/pr{loop['numero']}-r{loop['rodada']}"
    origem = f"refs/pull/{loop['numero']}/head" if loop["tipo"] == "github" else f"refs/merge-requests/{loop['numero']}/head"
    sh("git", "fetch", "--no-tags", "origin", f"+{origem}:{ref}", f"+refs/heads/{pr['base']}:{ref}-base", cwd=clone)
    head = sh("git", "rev-parse", ref, cwd=clone).strip()
    sh("git", "worktree", "add", "--detach", r / "wt", head, cwd=clone)
    # Com merge feito, a base já contém o head: o ponto de partida é o primeiro pai do commit de merge.
    alvo_base = f"{pr['merge']}^1" if pr["merge"] else f"{ref}-base"
    base = sh("git", "merge-base", alvo_base, head, cwd=clone).strip()
    (r / "diff.patch").write_text(sh("git", "diff", base, head, cwd=clone), encoding="utf-8")
    if loop["revisado"]:
        existe = subprocess.run(["git", "cat-file", "-e", loop["revisado"]], cwd=clone, capture_output=True)
        if existe.returncode:
            sh("git", "fetch", "--no-tags", "origin", loop["revisado"], cwd=clone)
        (r / "fix.patch").write_text(sh("git", "diff", loop["revisado"], head, cwd=clone), encoding="utf-8")
        gravar(r / "anteriores.json", anteriores(pasta, loop["rodada"] - 1))
    elif a.corrige:
        origem_pasta = Path(a.corrige).expanduser()
        gravar(r / "anteriores.json", anteriores(origem_pasta, len(ler(origem_pasta / "loop.json")["historico"])))
    gravar(r / "pr.json", {**pr, "head": head, "merge_base": base})
    gravar(r / "conversa.json", conversa(loop))
    loop.update(clone=str(clone), head=head, autor=pr["autor"], merge=pr["merge"])
    gravar(arq, loop)
    print(sh("git", "diff", "--shortstat", base, head, cwd=clone).strip())
    print(f"rodada {loop['rodada']} do #{loop['numero']} ({pr['titulo']}), head {head[:9]}\n{r}")


def linhas_no_diff(patch):
    achadas, arquivo, n = {}, None, 0
    for linha in patch.split("\n"):
        if linha.startswith("diff --git "):
            arquivo, n = None, 0
        elif n == 0 and linha.startswith("+++ "):
            arquivo = linha[6:].rstrip("\t") if linha.startswith("+++ b/") else None
        elif linha.startswith("@@"):
            n = int(re.match(r"@@ -\S+ \+(\d+)", linha)[1])
        elif arquivo and n and linha[:1] in ("+", " "):
            achadas.setdefault(arquivo, set()).add(n)
            n += 1
    return achadas


def montar(a):
    pasta = Path(a.pasta).expanduser()
    loop = ler(pasta / "loop.json")
    r = pasta_da_rodada(pasta, loop)
    no_diff = linhas_no_diff((r / "diff.patch").read_text(encoding="utf-8"))
    comentarios, conferidos, minors, fora, conta = [], [], [], [], {}
    for x in ler(r / "achados.json"):
        sev, ini, fim = x["severity"], int(x["start"]), int(x["end"])
        if sev not in (*GRAVES, "MINOR"):
            raise SystemExit(f"severidade {sev} não é postada: {x['title']}")
        if sev == "BLOCKER" and x["proof_level"] < 4:
            raise SystemExit(f"BLOCKER sem script que o mostre: {x['title']}")
        texto = (r / "wt" / x["file"]).read_text(encoding="utf-8").split("\n")
        if not 1 <= ini <= fim <= len(texto):
            raise SystemExit(f"linhas {ini}-{fim} não existem em {x['file']}")
        conta[sev] = conta.get(sev, 0) + 1
        ident = f"R{loop['rodada']}-{'m' if sev == 'MINOR' else sev[0]}{conta[sev]}"
        corpo = f"**[{sev}] {ident} · {x['title']}**\n\n{x['problem']}\n\n**Correção:** {x['fix']}"
        if sev == "MINOR":
            pass
        elif {ini, fim} <= no_diff.get(x["file"], set()):
            c = {"path": x["file"], "side": "RIGHT", "line": fim, "body": corpo}
            comentarios.append({**c, "start_line": ini, "start_side": "RIGHT"} if ini < fim else c)
        else:
            fora.append(f"`{x['file']}:{ini}-{fim}`\n\n{corpo}")
        (minors if sev == "MINOR" else conferidos).append({
            "id": ident, "agent": "master-review", "severity": sev, "confidence": x.get("confidence", "alta"),
            "category": x["title"], "evidence": "\n".join(texto[ini - 1:fim]), "problem": x["problem"],
            "location": {"repo": loop["repo"].split("/")[-1], "file": x["file"], "lines": f"{ini}-{fim}"},
            "fix": x["fix"], "introduced_by_diff": True, "verification": "confirmado",
            "proof_level": x["proof_level"]})
        print(f"{ident} {x['file']}:{ini}-{fim} {x['title']}")
    corpo = (r / "resumo.md").read_text(encoding="utf-8")
    if fora:
        corpo += "\n\n### Fora das linhas do diff\n\n" + "\n\n---\n\n".join(fora)
    if minors:
        corpo += f"\n\n<details><summary>MINOR ({len(minors)})</summary>\n\n" + "\n".join(
            f"- **{m['id']}** `{m['location']['file']}:{m['location']['lines']}` {m['category']}. {m['problem']} "
            f"**Correção:** {m['fix']}" for m in minors) + "\n\n</details>"
    evento = "REQUEST_CHANGES" if conferidos else "COMMENT"
    gravar(r / "review.json", {"commit_id": loop["head"], "event": evento, "body": corpo, "comments": comentarios})
    gravar(r / "verified.json", conferidos)
    gravar(r / "minors.json", minors)
    print(f"{evento}: {conta or 'nenhum BLOCKER ou MAJOR'}; {len(comentarios)} na linha, {len(fora)} no resumo")


def fechar(pasta, loop, link):
    r = pasta_da_rodada(pasta, loop)
    graves = [x["severity"] for x in ler(r / "verified.json")]
    loop["historico"].append({"rodada": loop["rodada"], "head": loop["head"], "dia": date.today().isoformat(),
                              "link": link, **{s: graves.count(s) for s in GRAVES}})
    loop["revisado"] = loop["head"]
    loop["postado_em"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    gravar(pasta / "loop.json", loop)


def postar(a):
    pasta = Path(a.pasta).expanduser()
    loop = ler(pasta / "loop.json")
    if loop["tipo"] != "github":
        raise SystemExit("GitLab: siga references/postagem.md e depois rode `revisado`")
    if loop["revisado"] == loop["head"]:
        raise SystemExit("esta rodada já foi postada")
    r = pasta_da_rodada(pasta, loop)
    agora = situacao(loop)
    if agora["head"] != loop["head"]:
        raise SystemExit(f"o head mudou para {agora['head'][:9]}; a rodada foi feita sobre {loop['head'][:9]}")
    review = ler(r / "review.json")
    base = f"repos/{loop['repo']}/pulls/{loop['numero']}/reviews"
    envio = ("gh", "api", "--hostname", loop["host"], "-X", "POST", base, "--input", r / "review.json")
    try:
        feita = json.loads(sh(*envio))
    except SystemExit as erro:
        if not agora["merge"] or review["event"] != "REQUEST_CHANGES" or "422" not in str(erro):
            raise
        print(f"o GitHub recusou Request changes em PR com merge; saindo como comentário\n{erro}")
        gravar(r / "review.json", {**review, "event": "COMMENT"})
        feita = json.loads(sh(*envio))
    fechar(pasta, loop, feita["html_url"])
    no_pr = len(api(loop, f"pulls/{loop['numero']}/reviews/{feita['id']}/comments", paginado=True))
    print(f"{feita['state']}: {no_pr} de {len(review['comments'])} comentários no PR\n{feita['html_url']}")
    if no_pr != len(review["comments"]):
        raise SystemExit("a contagem não bate: confira no PR")


def revisado(a):
    pasta = Path(a.pasta).expanduser()
    loop = ler(pasta / "loop.json")
    if loop["revisado"] == loop["head"]:
        raise SystemExit("esta rodada já está fechada")
    fechar(pasta, loop, loop["url"])
    print(f"head {loop['head'][:9]} gravado como revisado")


def limpar(a):
    pasta = Path(a.pasta).expanduser()
    loop = ler(pasta / "loop.json")
    wt, ref = pasta_da_rodada(pasta, loop) / "wt", f"refs/review/pr{loop['numero']}-r{loop['rodada']}"
    if wt.exists():
        sujo = sh("git", "status", "--porcelain", cwd=wt)
        if sujo:
            raise SystemExit(f"{wt} tem mudança; nada foi removido:\n{sujo}")
        sh("git", "worktree", "remove", wt, cwd=loop["clone"])
    for alvo in (ref, f"{ref}-base"):
        sh("git", "update-ref", "-d", alvo, cwd=loop["clone"])
    print("worktree e refs da rodada removidos")


def resposta_ao_merge(loop, avisados):
    """Resposta do autor ou PR que cita este, depois da última review."""
    n, desde, itens = loop["numero"], loop["postado_em"], []
    for e in api(loop, f"issues/{n}/timeline", paginado=True):
        fonte = (e.get("source") or {}).get("issue") or {}
        do_autor = (e.get("actor") or {}).get("login") == loop["autor"]
        if e.get("event") == "cross-referenced" and do_autor and fonte.get("pull_request") and e["created_at"] > desde:
            itens.append((fonte["html_url"], f"PR que cita o #{n}: {fonte['html_url']}"))
    for rota in (f"issues/{n}/comments", f"pulls/{n}/comments"):
        for c in api(loop, rota, paginado=True):
            if c["user"]["login"] == loop["autor"] and c["created_at"] > desde:
                itens.append((c["html_url"], f"resposta do autor no #{n}: {c['html_url']}"))
    return [(chave, texto) for chave, texto in itens if chave not in avisados]


def novidade(arq):
    loop = ler(arq)
    if loop.get("encerrado") or not loop["revisado"]:
        return None
    agora = situacao(loop)
    if agora["merge"] and loop["tipo"] == "github" and loop.get("postado_em"):
        itens = resposta_ao_merge(loop, loop.get("avisados", []))
        if not itens:
            return None
        loop["avisados"] = loop.get("avisados", []) + [chave for chave, _ in itens]
        gravar(arq, loop)
        return "\n".join(texto for _, texto in itens)
    if not agora["aberto"]:
        loop["encerrado"] = True
        gravar(arq, loop)
        return f"#{loop['numero']} fechado"
    if agora["head"] == loop["revisado"]:
        return None
    if agora["head"] != loop.get("visto"):
        loop.update(visto=agora["head"], visto_em=int(time.time()))
        gravar(arq, loop)
        return None
    if time.time() - loop["visto_em"] < PARADO_S:
        return None
    return f"head novo no #{loop['numero']}: {agora['head'][:9]}"


def novo(a):
    """Condição do vigia: 0 quando alguma das pastas tem o que fazer; 1 enquanto nenhuma tem."""
    achadas = []
    for pasta in (Path(p).expanduser() for p in a.pastas):
        texto = novidade(pasta / "loop.json")
        if texto:
            achadas.append(texto)
            # O vigia descarta a saída deste comando: o texto fica também no arquivo.
            with open(pasta / "novidades.txt", "a") as f:
                f.write(f"{time.strftime('%Y-%m-%d %H:%M')} {texto}\n")
    print("\n".join(achadas), end="\n" if achadas else "")
    return 0 if achadas else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("abrir")
    p.add_argument("url")
    p.add_argument("--clone", required=True)
    p.add_argument("--corrige", metavar="PASTA", help="pasta do PR com merge cujos achados este PR corrige")
    sub.add_parser("novo").add_argument("pastas", nargs="+")
    for nome in ("montar", "postar", "revisado", "limpar"):
        sub.add_parser(nome).add_argument("pasta")
    a = ap.parse_args()
    return globals()[a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
