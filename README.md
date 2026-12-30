# cunha-harness

Skills agnósticas de desenvolvimento e produto do Marcelo Cunha para **Claude Code**, **Gemini / Antigravity (AGY)** e **Codex**. Uma pasta por skill.

## Instalar (Humano ou IA)

Se você está pedindo para uma IA (Claude, Gemini ou Codex) instalar este repo, leia [INSTALL.md](INSTALL.md) e rode `./install.sh --describe` para conduzir o wizard de seleção de modelos.

```bash
./install.sh --wizard    # wizard interativo: escolhe runtime (claude/gemini/codex) e modelos
./install.sh --describe  # saída JSON para IAs conduzirem o wizard de modelos
./install.sh --dry-run   # mostra o que muda sem aplicar
./install.sh --sync      # re-sincroniza runtimes já instalados após git pull
```

O `install.sh` nunca apaga. Pasta existente vai para `<config>/skills-backup/<data>/` antes de instalar. No Claude padrão cria symlink; no Gemini/AGY e no Codex renderiza as skills traduzindo caminhos, ferramenta de subagente e modelos escolhidos no wizard, gravando `<config>/harness-models.json`.

### Dependências da /dev

O `install.sh` instala cada uma pelo instalador oficial, só se ainda não existe. Pré-requisito: Node.js e a CLI `claude`.

| Dependência | Para quê | Comando que o script roda |
|---|---|---|
| Impeccable | propostas de UI, task de UI, `detect` no gate | `npx impeccable install` |
| Superpowers | `systematic-debugging` na investigação de bug | `claude plugin install superpowers@claude-plugins-official` |
| agent-browser | QA e `review-ux` nas 3 telas | `npm i -g agent-browser` |

Flags: `--sem-deps` pula as 3. `--sem-impeccable` pula só o Impeccable. Para atualizar o Impeccable: `npx impeccable update`.

## Skills

| Skill | O que faz |
|---|---|
| `dev` | Pipeline de desenvolvimento: requisitos, um plano por feature, até 3 tasks em paralelo, testes e gate único com QA no fim (lean por padrão), Impeccable quando o repo tem setup, pausa e retomada. |
| `produto` | Escopo de uma iniciativa de produto sem desenvolver: épico, user stories, regras de negócio e telas de alta fidelidade. Aplica os comentários do Artifact de telas. |
| `referencias-ui` | Busca referências gratuitas de UI de apps grandes (Mobbin, Screenlane, Refero, concorrentes e imagens) antes de desenhar qualquer tela ou fluxo novo. |
| `retro` | Retro de uma feature do `/dev`, só quando chamada. |
| `master-review` | Swarm de code review pós-código. Modos full, `--lean` e `--curto`, roast opcional. |
| `reviewer-pr` | Você como reviewer do PR ou MR de um colega: conferência das correções, master review, postagem e vigia até a rodada sair limpa. Aceita uma fila de PRs. |
| `code-guard` | A master-review como diretriz de escrita, usada durante a implementação. Aprende com erros repetidos. |
| `review-*` | Especialistas da master-review, um tema cada. |
| `test-audit` | Spec e testes antes do código; gate de conferência antes do MR. |

## Hooks da /produto no Claude Code

O `produto/scripts/servir.py` abre servidor de pasta e túnel com prazo (4 h e 1 h). Dois hooks em `~/.claude/settings.json` cobrem o que escapa dele. O `install.sh` não escreve no `settings.json`: some estes itens aos que já existem.

```json
{
  "hooks": {
    "SessionStart": [{ "hooks": [{ "type": "command", "command": "python3 \"$HOME/.claude/skills/produto/scripts/servir.py\" faxina", "timeout": 30 }] }],
    "PreToolUse": [{ "matcher": "Bash", "hooks": [{ "type": "command", "command": "python3 \"$HOME/.claude/skills/produto/scripts/servir.py\" trava", "timeout": 5 }] }]
  }
}
```

- `faxina`: fecha servidor e túnel registrados que venceram. Sobre os sem registro, só avisa.
- `trava`: recusa `python -m http.server` e `cloudflared --url` no Bash do Claude.

## Dados fora do repo

- `~/.claude/overlays/`: regras de empresa, `overlays.json` (qual overlay vale para qual remote) e `forbidden-terms.txt`.
- `~/.claude/code-guard/`: ledger de achados e regras aprendidas.
- `~/.claude/dev/`: estado das features.
- `~/.local/state/produto-servir/`: servidores e túneis abertos pela `/produto`.

## Regra do repo

O repo é público. Nenhum arquivo, nome de arquivo ou mensagem de commit contém termo de `~/.claude/overlays/forbidden-terms.txt`. Os hooks versionados em `.githooks/` (pre-commit e commit-msg) rodam `scripts/check-anonymized.sh`. O `./install.sh` liga esses hooks na clone (`core.hooksPath`).

Testes: `python3 -m unittest <arquivo de teste>`.
