# /dev: trilha curta, vigia de task, teto de tokens e calibração

Data: 16/11/2026. Origem: análise do repo ECC (affaan-m/ECC) contra os `costs.jsonl` de 61 features da /dev.

## 1. Trilha curta

Medido: nas 10 features de 1 a 3 tasks desde 09/11/2026, o gate gasta 52% dos tokens. Dentro do gate, os especialistas gastam 48%.

- O plano grava `gate: "curto"` quando toda task tem risco 1 ou 2. Risco 3: `lean`. Risco 4 ou 5 em alguma task: `full`.
- Gate curto: `master-review --curto --only <lista do gate_scope.py>`. Rodam spec, roast, test-audit, as checagens determinísticas, o QA e só os especialistas que o `gate_scope.py` aponta.
- `scripts/gate_scope.py --repo <path> --base <base>` lê as linhas adicionadas e os caminhos do diff e devolve `{"only": [...], "motivos": {...}}`.

| Especialista | Gatilho no diff |
|---|---|
| seguranca | auth, login, senha, token, segredo, sessão, cookie, CORS, cripto, `Authorization`, service role, permissão, `eval`, `exec`, `dangerouslySetInnerHTML` |
| queries | `.from("tabela")`, `.rpc("função")`, SQL (`select … from`, `insert into`, `update … set`, `delete from`), `.query(`, `prisma.` |
| migrations | caminho em `migrations/`, `alembic/`, `schema.prisma` ou `.sql` |
| resiliencia | `fetch(`, `axios(`, `functions.invoke(`, `http.request(` |
| ia | openrouter, openai, anthropic, SDK de LLM, `chat/completions`, `prompt` |

Fora da varredura: teste, fixture, `.md`, `.css`, `.json`, lockfile e imagem.

- Plano da trilha curta: o mapeamento da Fase 1 cita até 5 arquivos num repo só e a spec não toca tema de risco 4 ou 5. O plano roda em `sonnet` `medium`. Plano em Sonnet com task de risco 4 ou 5: o orquestrador refaz o plano em `opus` `high`.

Casos:

1. Diff só de texto de tela (commit real `ebb7ba8` do painel): `only` vazio.
2. Edge function com `fetch` para o OpenRouter e `.from("forum_thread_categoria")` (código real de `forum-categorizar`): `only` = `ia`, `queries`, `resiliencia`, `seguranca` (`Authorization`).
3. Migration nova em `supabase/migrations/`: `only` contém `migrations`.
4. Teste novo com a palavra `token`: `only` vazio.

## 2. Vigia de task parada

Medido: 13 de 350 tasks passaram de 45 min; a maior levou 377 min. A mediana é 6,7 min e o p90 é 26,7 min.

- `scripts/task_watch.py <feature_dir> [--stall-min 20] [--poll-s 60]` roda em background, 1 por feature.
- Para cada task `running`, a pasta de trabalho é a worktree da branch `dev/<slug>/<task>`, se existir, ou o repo da task.
- Atividade: mudança no HEAD, no `git status` ou no mtime de um arquivo listado nele, ou um `heavy_lock.sh` vivo com `cwd` dentro da pasta (espera na fila ou comando rodando).
- 20 min sem atividade: imprime `PARADA <task>: …` e sai com código 3.
- Sai com 0 quando a fase sai de `execution`, quando nenhuma task está `pending` ou `running`, ou depois de 20 min sem nenhuma task `running` (feature abandonada com task `pending`, ou QA em lote).
- Task parada conta como falha: o orquestrador para o agente e redispara um degrau acima.

Casos:

1. Task `running` sem nenhuma mudança por 20 min: saída 3 com o id.
2. Arquivo alterado a cada volta: nenhuma parada; a task vira `done`: saída 0.
3. Task numa worktree com mudança só na worktree: nenhuma parada.
4. `heavy_lock.sh` vivo com `cwd` na pasta da task: nenhuma parada.
5. Feature real `catalogo-telas`: fase `execution`, T4 `pending`, nenhuma task `running`. Saída 0 depois de 20 min.

## 3. Teto de tokens por feature

Medido: em 61 features, mediana de 2,4 milhões de tokens, p90 de 6,8 milhões, máximo de 19,6 milhões.

- Teto: `budget_tokens` do `plan.json`, padrão 6.800.000.
- `devstate.py cost` imprime `AVISO teto de tokens: …` com o total e os 3 agentes mais caros (papel e task) quando a soma cruza um múltiplo do teto. Nada para.

Casos (linhas reais de `ranking-fellowship/costs.jsonl`):

1. A linha que leva a soma a 6.890.679 imprime o aviso com `review T4`, `review T2` e `review T1`.
2. A linha seguinte, ainda abaixo de 13,6 milhões, não imprime.
3. Com `budget_tokens` 10.000.000, a mesma linha não imprime.

## 4. Previsto × real

Medido: das 350 tasks, 74% rodaram em Sonnet e 6 (1,7%) tiveram segunda tentativa. Hipótese: o plano escolhe modelo acima do necessário.

- `devstate.py task-status <dir> <task> done` grava 1 linha em `calibration.jsonl`: modelo e esforço do plano, modelo da última linha de custo, complexidade prevista, complexidade real pela contagem de `files_changed` (tabela de notas da Fase 2), risco, arquivos previstos e alterados, arquivos fora do plano (glob do plano vale), tentativas, tokens e duração somados.
- A `/retro` lê `calibration.jsonl` da feature e o agregado de todas as features e propõe mudança na tabela de notas como decisão.

Caso (real, `catalogo-telas` T2): plano com 3 entradas (uma é glob) e complexidade 3; `files_changed` com 25 arquivos. A linha grava `complexity_real` 5 e 0 arquivos fora do plano.
