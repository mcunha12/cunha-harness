---
name: dev
description: Pipeline de desenvolvimento ponta a ponta, do pedido ao MR e à limpeza depois do deploy, com estado salvo para pausar e retomar. Use com /dev <pedido>, /dev, /dev stop, /dev resume <feature> [instrução], ou quando o Marcelo pedir para desenvolver uma feature a partir de um prompt, link do Jira, link do Notion ou arquivo.
argument-hint: "[<pedido> | stop | resume <feature> [instrução]]"
model: opus
effort: medium
---

# /dev

A sessão principal é o orquestrador. Ela guarda o estado, dispara os agentes e faz os merges. O conteúdo de cada fase vive em `references/`.

## 1. Comandos

| Comando | Efeito |
|---|---|
| `/dev <pedido>` | Fase 1 para todas as features do pedido, depois a primeira feature. |
| `/dev --fast <pedido>` | Fast-track para mudança trivial (≤3 arquivos, 1 repo, sem risco 4–5). Ver `references/fast-track.md`. |
| `/dev` | Lista as features em `~/.claude/dev/features/`: fase, repos, último checkpoint. |
| `/dev queue` | Lista a fila em Markdown (`~/.claude/dev/queue/`) de prompts aguardando recurso. |
| `/dev stop` | Para a feature ativa com segurança. Ver `references/pause-resume.md`. |
| `/dev resume <feature> [instrução]` | Retoma. Com instrução, refaz o plano antes. Ver `references/pause-resume.md`. |

A retro saiu do /dev (09/11/2026). O Marcelo chama a skill `/retro <feature>` quando quiser.

## 2. Regras invioláveis

1. As regras de `references/regras-globais.md` valem aqui e em todo subagent: escrita, código e git, testes, UI e QA, custo. Todo prompt de subagent cita o arquivo; todo prompt de UI carrega a seção "UI e QA". O `~/.claude/CLAUDE.md` de quem roda a /dev vale por cima.
2. Nada em `main` ou `master`: commit, push e merge só em branch de feature ou de task.
3. Só a sessão principal dispara agentes. Subagent não dispara subagent.
4. Todo agente grava a saída no arquivo indicado e devolve só o caminho e até 5 linhas de resumo.
5. Todo estado passa por `scripts/devstate.py`. Nunca edite `state.json` à mão.
6. Todo comando pesado passa por `scripts/heavy_lock.sh`: `--kind build` (type-check, lint, testes, build, `npm install`) e `--kind qa` (build de produção do QA, servidor e navegador). 1 slot por tipo na máquina.
7. Push e abertura de MR pedem confirmação do Marcelo.
8. Ao Marcelo vão só os marcos: task `done` ou `blocked`, task parada pelo vigia, gate com status novo, `AVISO teto de tokens` do `devstate.py cost`, decisão que muda o quê, pedido de confirmação. Cada marco é 1 linha, escrita pelo orquestrador.
9. O orquestrador manda no andamento. A feature na fila começa sozinha quando a que ela espera fecha. Decisão de como fazer vai ao Marcelo em 1 linha, sem pedir confirmação. Pergunta só o que muda o quê (escopo, regra de negócio, dado).
10. Roteamento no mesmo chat (`references/multi-topic-queue.md`): sugestões e adições no **mesmo tema X** ficam no mesmo worker/feature ativa (até 3 tasks em paralelo, ou mais quando `recurso.py` libera). Assunto novo **Y** no mesmo chat vai para um **worker isolado** (se `recurso.py worker` liberar) ou para a **fila em `.md`** (`scripts/devqueue.py`), disparando sozinho assim que liberar recurso. Agente que só lê ou escreve fora do repo não conta no teto.
11. Uma review só: o gate final, depois das tasks e dos testes finais.
12. Testes só no fim da feature, seguindo a política agressiva da `/test-audit` (padrão 0 testes; orçamento de 0 a 5 testes de alto sinal com veredito "Behavior"). No /dev, esta regra substitui o item da code-guard que pede testes antes do código.
13. Impeccable: repo com `PRODUCT.md` ou `DESIGN.md` na raiz tem setup. Com setup, plano, task de UI e gate usam os recursos dele (`references/impeccable.md`). Sem setup, o /dev segue sem ele e avisa o Marcelo em 1 linha que `/impeccable init` cria o setup. O /dev nunca roda o `init`. Exceção: toda proposta de UI do brainstorm passa pelo Impeccable, com ou sem setup.
14. Brainstorm: todo `/dev <pedido>` passa pelo `references/brainstorm.md` na Fase 1 (cópia adaptada da `superpowers:brainstorming`; não carregue a skill da superpowers) para fechar regras de negócio, pontas soltas e propostas de UI. Nenhuma feature entra na Fase 2 sem a `spec.md` aprovada pelo Marcelo.
15. Toda pendência vira issue no GitHub ou GitLab, citada na seção `## Pendências` do MR. Nenhuma pendência fica só em relatório ou conversa.
16. Todo MR aberto ganha um scout em background. Depois do merge com CI verde e deploy provado, a feature some do disco: worktrees, branches locais e branch remota (`references/phase-4-closing.md`).
17. Recurso antes de abrir trabalho: worker, branch, worktree, build e QA só depois de `python3 ~/.claude/recurso/recurso.py <tipo>`, o mesmo script da /produto. Com recurso, liberado sem perguntar, mesmo acima do teto de paralelismo. Sem recurso, libere processos parados, peça às outras sessões (ListAgents + SendMessage) e espere. Ver `references/regras-globais.md` §3b.

## 3. Fluxo

1. Fase 1, requisitos e brainstorm: `references/phase-1-requirements.md`.
2. Fase 2, plano: `references/phase-2-planning.md`.
3. Fase 3, execução, testes finais e gate: `references/phase-3-execution.md`.
4. Fase 4, fechamento: issues das pendências, scout do MR, prova de deploy e limpeza: `references/phase-4-closing.md`.
5. Antes da primeira task, um agente carrega a skill `code-guard` com a união dos domínios do plano, mais overlay e regras aprendidas, e grava `<feature_dir>/guard.md` só com as regras (sem explicação). Em seguida roda `python3 ~/.claude/skills/code-guard/scripts/ledger.py guard-rules --guard <feature_dir>/guard.md --domains <união dos domínios>`, que grava `guard-rules.json`. Fica fora a regra cujo alvo não existe nos arquivos do plano: regra de backend, SQL, webhook ou CORS em plano só de tela; regra de LLM em plano sem chamada de LLM; regra de migration em plano sem migration. As tasks leem esse arquivo e não carregam a skill.
6. O orquestrador lê só o JSON que cada agente devolve. Não abre arquivo de código nem log inteiro.

Custo de contexto e modelo mais barato: `references/regras-globais.md`, seção 5.

Fila entre features, inclusive de outra sessão:

1. `devstate.py wait <dir> <dir da feature esperada>` grava a espera.
2. Dispare em background: `~/.claude/skills/dev/scripts/wait_until.sh --max 86400 --every 300 -- python3 ~/.claude/skills/dev/scripts/devstate.py ready <dir>`.
3. Saída 0: comece a Fase 2 da feature na hora, sem perguntar. Saída 124 (24 h sem a outra fechar): avise o Marcelo em 1 linha e relance a espera.

## 4. Modelos e esforço (fixos, 12/11/2026)

A seção "Model routing" do `~/.claude/CLAUDE.md` vale sobre esta tabela e sobre todo modelo citado nesta skill. A tabela daqui vale só para o trabalho que aquela seção não cobre. Toda chamada Agent passa `model` e `effort` explícitos.

| Trabalho | Padrão | Quando o plano decide outro |
|---|---|---|
| Orquestrador | a sessão, `model: opus` e `effort: medium` no frontmatter | não muda |
| Mapeamento do código (Fase 1) | `haiku`, `medium` | o orquestrador usa `low` em pedido de 1 módulo |
| Brainstorm (Fase 1) | o orquestrador, na conversa | não muda |
| Builder check da spec (Fase 1) | `opus`, `medium` | não muda |
| Plano da feature (Fase 2), `prompts/plan-feature.md` | `opus`, `high` | trilha curta: `sonnet`, `medium` (`references/phase-2-planning.md`, passo 4) |
| Task de lógica, `prompts/task.md` | `haiku`, `medium` | `sonnet`, `medium` |
| Task de UI, `prompts/task.md` | `sonnet`, `medium` | `opus`, `low` |
| Resumo da code-guard (Fase 3, antes da 1ª task) | `haiku`, `low` | não muda |
| Testes finais, 1 por repo, `prompts/final-tests.md` | `haiku`, `medium` | `sonnet`, `medium` |
| Prova de deploy (Fase 4) | `haiku`, `low` | não muda |
| Gate final | Skill `master-review` com a tabela de modelos dela: `--curto` quando toda task tem risco 1 ou 2, `--lean` quando a maior nota é 3, full quando alguma task tem risco 4 ou 5, `--overrides` do plano. Decisão de modelo do Marcelo em `decisions.jsonl` vale sobre a tabela da master-review | o plano grava os overrides por tema |

`subagent_type: "general-purpose"` e `run_in_background: true` em todos. Todo modelo acima do padrão vira decisão em `decisions.jsonl` com o motivo.

Decisão de modelo do Marcelo em `decisions.jsonl` vale sobre esta tabela e sobre a da master-review, no gate inclusive. Grave-a com o campo `models`: `devstate.py decision <dir> '{"origin": "Marcelo", "decision": "<texto>", "models": ["opus", "sonnet"]}'`. `devstate.py cost` recusa a linha de agente cujo modelo não está na última decisão com `models`.

Ao receber a notificação de cada agente, grave o custo, uma linha por agente (nunca somada; `tokens` e `duration_ms` vêm da notificação do agente, inclusive no gate): `devstate.py cost <dir> '{"agent_role": ..., "model": ..., "task": ..., "tokens": ..., "duration_ms": ...}'`.

Teto de tokens: `budget_tokens` do `plan.json`, padrão 6.800.000 (p90 de 61 features). Quando a soma da feature cruza um múltiplo do teto, `devstate.py cost` imprime `AVISO teto de tokens` com o total e os 3 agentes mais caros. Repasse a linha ao Marcelo como marco. A feature segue.

## 5. Arquivos

| Caminho | Conteúdo |
|---|---|
| `references/phase-*.md` | as três fases |
| `references/impeccable.md` | uso do Impeccable no plano, na task e no gate |
| `references/state-layout.md` | pastas e schemas de `plan.json` e `state.json` |
| `references/pause-resume.md` | `/dev stop` e `/dev resume` |
| `references/multi-topic-queue.md` | roteamento tema X vs. tema Y no mesmo chat e fila em `.md` sem recurso |
| `references/fast-track.md` | modo `/dev --fast` (trilha enxuta ≤3 arquivos com promoção automática) |
| `scripts/devqueue.py` | fila persistente em Markdown (`~/.claude/dev/queue/*.md`) com disparo automático ao liberar recurso |
| `scripts/discover_commands.py` | catálogo estático de comandos (`test`, `lint`, `typecheck`, `build`) em 0 tokens |
| `scripts/worktree_collisions.py` | detecção estática de colisões de porta/container entre worktrees paralelas em 0 tokens |
| `scripts/preflight_env.py` | checa envs faltando em `.env.example`/`.env` e no diff antes do build/QA (0 tokens, sem expor valores) |
| `scripts/gate_contract.py` | valida o bloco estruturado `gate-result` e barra falso-positivo com checks `not_run` |
| `prompts/plan-feature.md` | plano da feature inteira |
| `prompts/task.md` | implementação de uma task |
| `prompts/final-tests.md` | testes finais de um repo |
| `scripts/devstate.py` | estado atômico, checkpoints, fila, decisões, custos, aviso de teto de tokens, `calibration.jsonl` e as recusas de `task-status done`, `gate-status final passed` e `close cleaned` |
| `scripts/task_watch.py` | vigia das tasks `running`: sai com 3 quando uma fica 20 min sem atividade |
| `~/.claude/recurso/recurso.py` | gestão de recurso comum à /dev e à /produto: vagas de worker, build e QA no pior caso, com 1 GB para o sistema |
| `scripts/gate_scope.py` | especialistas do gate curto, por regex no diff |
| `scripts/fixture_pii.py` | barra dado pessoal em teste e fixture |
| `scripts/heavy_lock.sh` | trava global de processo pesado |
| `references/phase-4-closing.md` | issues, scout, prova de deploy e limpeza |
| `scripts/mr_scout.sh` | vigia MR/PR até merge com CI verde |
| `scripts/cleanup.sh` | apaga worktrees e branches da feature mergeada |
