# Fase 3 — Execução

## 1. Loop do orquestrador

```
enquanto houver task pending ou running:
    prontas = tasks pending com todo depends_on em done, na ordem do plan.json
    dispare prontas até 3 tasks em running, na mesma mensagem
    sem vigia vivo e com task running: dispare o vigia (seção 2c)
    ao receber a notificação de uma task:
        devstate.py cost
        implemented → merge na branch da feature, devstate.py task-status <dir> <task> done
        failed → regra de falha (seção 2)
    ao receber a saída 3 do vigia: task parada (seção 2c)
```

## 2. Uma task

1. `devstate.py task-status <dir> <task> running`. O comando grava `git stash list` e o ramo do repo no `state.json`.
2. Lugar de trabalho:
   - só esta task rodando no repo: a task roda na branch da feature, sem worktree;
   - 2 ou mais tasks no mesmo repo ao mesmo tempo: `git worktree add ~/worktrees.noindex/<repo>-<slug>-<task> -b dev/<slug>/<task> feat/<slug>`. Sem mudança de `package.json`, `ln -s <repo>/node_modules <worktree>/node_modules`. Em monorepo com workspace local, siga o `CLAUDE.md` do repo.
3. Dispare o agente com `prompts/task.md`. Modelo: os campos `model` e `effort` da task no `plan.json`.
4. `implemented`: com worktree, merge de `dev/<slug>/<task>` na branch da feature, `git worktree remove` e `git branch -d dev/<slug>/<task>`. Depois `task-status done`. Task `blocked` com worktree: a worktree fica até a Fase 4. O `task-status done` recusa a task nestes casos:
   - `has_ui=true` e `result.json` sem `selectors_missing`, ou com `selectors_missing` não vazio, ou com `steps_run` falho vindo do QA em lote;
   - `data-testid`, `data-tour` ou `data-coach-*` do `tasks/<id>/steps.json` sem ocorrência no código do repo (`git grep`);
   - `git stash list` ou ramo diferente do gravado no `running`.

   Aceita, a task ganha 1 linha em `calibration.jsonl`: modelo, complexidade e arquivos previstos contra os reais, tentativas, tokens e duração. A `/retro` lê esse arquivo.
5. Falha:
   - 1ª falha: redisparo um degrau acima, com o erro no prompt. Degraus: `haiku` `medium` → `sonnet` `medium` → `sonnet` `high` → `opus` `medium`. Registre a decisão.
   - 2ª falha: `devstate.py task-status <dir> <task> blocked "<motivo>"`. Avise o Marcelo. As outras tasks seguem.

## 2c. Vigia de task parada

Medido em 350 tasks: mediana de 6,7 min, p90 de 26,7 min, 13 tasks acima de 45 min (máximo 377 min).

1. Com a primeira task `running`, dispare em background, 1 por feature: `python3 ~/.claude/skills/dev/scripts/task_watch.py <dir>`. Não faça poll: a notificação chega na saída.
2. O vigia olha cada task `running` a cada 60 s, na worktree da branch `dev/<slug>/<task>` ou no repo. Atividade: arquivo alterado, commit novo, ou `heavy_lock.sh` vivo na pasta (na fila ou rodando). A espera pela trava não conta como parada.
3. Saída 0: a fase saiu de `execution`, nenhuma task está `pending` ou `running`, ou passaram 20 min sem task `running` (QA em lote, por exemplo). Nada a fazer; o loop da seção 1 relança o vigia quando houver task `running` de novo.
4. Saída 3, com `PARADA <task>: …` por task: pare o agente da task (TaskStop) e aplique a regra de falha da seção 2, passo 5. O `retry_context` diz "a tentativa anterior parou sem atividade por 20 min; o working tree guarda o que ela fez". Avise o Marcelo em 1 linha e relance o vigia.

## 2b. QA em lote (Marcelo, 14/11/2026)

1. Tasks de UI voltam `implemented` sem build e sem QA. O plano não escreve comando de build nem de QA na task.
2. Com até 5 tasks `implemented` (ou a fila vazia), rode `python3 ~/.claude/skills/dev/scripts/preflight_env.py <repo> --base <base>` (0 tokens; trava se faltar env nova do diff antes de subir o servidor) e `devstate.py qa-round <dir> <task>` por task do lote. O orquestrador faz 1 build de produção (reaproveitado entre rodadas, Fast QA 1) e 1 QA: abas no Chrome que o Marcelo já tem aberto, uma por vez (regras-globais, Fast QA 14), fluxo inteiro no dispositivo prioritário, nas orientações da spec, screenshots de tela parada nos outros dispositivos e orientações da spec, estado semeado direto no passo, batalha acelerada. Em qualquer passo que falhe, registre `console_errors` e `failed_requests` (`4xx/5xx`, só método/path/status) no `qa_events.py event` para o fixer receber a causa raiz na primeira tentativa. Ele grava os `steps_run` de cada task no `result.json` a partir do `qa-events.jsonl`.
3. Todo QA segue "QA observável" de `references/regras-globais.md`: plano, eventos e vigia em background.
4. Falhas voltam aos fixers em paralelo, 1 por task, roteadas pela causa (`app` ou `roteiro`; `carga` não gera correção). Depois, QA só dos scripts e viewports que falharam, com rebuild só se o código do app mudou. Teto de 2 rodadas por lote. Na 3ª falha, o orquestrador mostra ao Marcelo cada check com a causa.

## 3. Testes finais

Rodam quando todas as tasks estão `done`.

1. Base fresca: `git merge-base --is-ancestor <base> feat/<slug>` em cada repo. Se a base andou, junte a base na branch da feature e rode os testes da área. Conflito ou teste vermelho: pare e mostre ao Marcelo.
2. `devstate.py gate-status <dir> final testing`.
3. Dispare na mesma mensagem 1 agente por repo com `prompts/final-tests.md`. Cada um trabalha na branch da feature e grava `final-tests/<repo>.md`.
4. Todos os repos fechados: `devstate.py gate-status <dir> final tested`.

## 4. Gate final

1. Antes de gerar qualquer relatório do gate, `devstate.py gate-status <dir> final running`. O comando cria `reviews/` e `final-tests/`. `devstate.py status <dir>` avisa quando o relatório do gate é mais novo que o checkpoint.
2. Em cada repo, na branch da feature, pelo `gate` do `plan.json`:
   - `curto`: rode `python3 ~/.claude/skills/dev/scripts/gate_scope.py --repo <repo> --base <base>` e passe a lista `only` da saída: `master-review --curto --only <lista> --base <base> --spec <dir>/spec.md --overrides <review.overrides do plano>`. Lista vazia: omita `--only`. Os `motivos` da saída vão para `decisions.jsonl`;
   - `lean`: `master-review --lean --base <base> --spec <dir>/spec.md --overrides <review.overrides do plano>`;
   - `full`: o mesmo comando sem `--lean`.

   Nos três, passe `--scan-effort <review.scan_effort>` e `--feature-dir <dir>`. Cada agente do gate (scan por especialista, verificação, QA, ux, correção, conferência) grava a própria linha de `devstate.py cost` com a duração dele (passo 9c da master-review). Antes de cada agente, `devstate.py gate-agent <dir> <agente>`. Antes de `gate-status passed`, `costs.jsonl` tem uma linha `task: gate` por agente registrado. Os modelos são os da tabela da master-review, salvo decisão de modelo do Marcelo em `decisions.jsonl` (SKILL.md, seção 4). Feature com vários repos: uma review por repo, com os outros em `related_repos`.
3. Antes dos especialistas rodam `fixture_pii.py` e, em repo com setup do Impeccable, o `impeccable detect` (`references/impeccable.md`). O que eles acham não é reportado de novo.
4. QA (`devstate.py qa-round <dir> gate`): passo 8b da master-review, com os `tasks/*/steps.json`, regras do "Fast QA" de `references/regras-globais.md` com a prioridade de tela da spec no lugar da ordem fixa (fluxo inteiro no dispositivo prioritário nas orientações da spec, screenshot das telas alteradas nos outros dispositivos e orientações da spec), dentro de `heavy_lock.sh --kind qa`.
5. O test-audit da master-review roda sem o item 1 do Mode B (ordem dos commits): no /dev, os testes entram depois do código.
6. Uma rodada de correção: lote com BLOCKER ou MAJOR em Sonnet `medium` (Marcelo, 18/12/2026), conferido por Opus `high` (passo 11 da master-review). Sem BLOCKER e sem MAJOR depois dela: `gate-status passed`, só com `gate-qa.json` do commit HEAD (master-review, passo 11.6). O `gate-status final passed` recusa: mais de 3 rodadas em `gate-qa.json`, `commit` diferente do HEAD, menos linhas `task: gate` que agentes, menos linhas da feature no ledger que BLOCKER e MAJOR confirmados, e falta de `reviews/<repo>.md` ou `final-tests/<repo>.md`. O que sobrar: `gate-status blocked` e a lista vai ao Marcelo.
7. Grave o relatório em `reviews/<repo>.md` terminando com o bloco JSON padronizado ```` ```gate-result ```` (`schema_version: 1`, `gate`, `status: pass|warn|fail|not_run`, `blocking`, `checks[]`, `blockers[]`, `affected_files[]`). Valide com `python3 ~/.claude/skills/dev/scripts/gate_contract.py extract <dir>/reviews/<repo>.md`. Regra inviolável: comando que não rodou ou foi negado entra como `status: "not_run"` (nunca `pass`), e `gate_contract.py` bloqueia o `pass` do gate enquanto houver check obrigatório `not_run` ou `fail`. O orquestrador lê apenas esse bloco JSON.
8. Teto de 3 rodadas de QA por gate (task e lote: 2). Na quarta falha do gate, o orquestrador para e mostra ao Marcelo cada passo que falha, marcado como `app`, `roteiro` ou `carga`.

## 5. Fim da feature

1. Crie as issues das pendências (`references/phase-4-closing.md`, seção 1).
2. Mostre o resumo e peça confirmação para push da branch e abertura de 1 MR por repo. Cada MR cita os outros, a ordem de deploy (quem fornece o contrato sobe primeiro) e a seção `## Pendências` com as issues.
3. `devstate.py phase <dir> done`. A próxima feature da fila começa sem esperar a confirmação.
4. Aberto o MR, a Fase 4 roda em background: scout, prova de deploy e limpeza (`references/phase-4-closing.md`).
