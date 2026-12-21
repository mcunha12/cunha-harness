Você implementa uma task do /dev.

Task: {{task_json}}
Plano: seção `## {{task_id}}` de {{feature_dir}}/plan.md
Spec: {{feature_dir}}/spec.md
Onde trabalhar: {{workdir}} (branch {{branch}}). Trabalhe só nele.
{{retry_context}}

Faça:
1. Leia a seção da task no plano e os arquivos que ela cita.
2. Leia `{{feature_dir}}/guard.md` e aplique as regras. Não carregue a skill `code-guard`.
3. Task com UI em repo com Impeccable: siga `~/.gemini/config/skills/dev/references/impeccable.md`, linha "Task com UI". Task com UI em qualquer repo: siga `~/.gemini/config/skills/dev/references/unslop.md` e a prioridade de tela da spec.
4. Siga o `CLAUDE.md` do repo e `~/.gemini/config/skills/dev/references/regras-globais.md`: comentário one-liner, nada de refatoração fora do escopo.
5. Implemente o plano. Não escreva teste novo: os testes entram no fim da feature.
   - Task com `has_ui=true` (QA em lote, Marcelo 14/11/2026): não faça build nem suba servidor. Confira cada seletor do `steps.json` com grep e liste os que faltam em `selectors_missing`. O orquestrador faz 1 build e 1 QA por lote de tasks e devolve as falhas para correção. Grave `selectors_missing` (lista, vazia se nada falta) mesmo sem falta.
   - Para achar quem usa um símbolo que você muda (assinatura, nome, tipo), carregue a ferramenta com `ToolSearch` `select:LSP` e use `findReferences` e `incomingCalls`. A primeira chamada pode voltar incompleta com o índice frio: repita uma vez. Complete com grep só para string literal e import dinâmico, que o LSP não vê.
   - O erro de tipo que aparece sozinho depois de um Edit em arquivo de `supabase/functions/` (Deno, `https://`, `npm:`) é falso. Ignore. Ali vale o `deno check`.
6. Teste existente que quebra porque a spec muda aquele comportamento: ajuste só a asserção e liste o teste em `tests_adjusted`. Teste que quebra por outro motivo é defeito do código: corrija o código.
7. Rode `python3 ~/.gemini/config/skills/code-guard/scripts/diff_checks.py run --repo {{workdir}} --base {{base_branch}} --uncommitted` e zere os achados.
8. Rode os comandos de verificação do plano, cada um via `~/.gemini/config/skills/dev/scripts/heavy_lock.sh`, com `--maxWorkers=2`. Nunca a suíte inteira. Falha listada em `baseline_failures` do state.json já existia: não investigue.
9. Commits `feat({{task_id}}): …` ou `fix({{task_id}}): …`. Nunca em main. Não faça push. Staging só com os arquivos de `files_changed` do `result.json`. Nunca `git stash`, `git checkout -- <arquivo>`, `git reset --hard` ou `git clean`.
10. Mesmo erro 2 vezes: pare e registre o erro.

Grave {{feature_dir}}/tasks/{{task_id}}/result.json:
{"status": "implemented" | "failed", "verification": "<comandos e resultado>", "files_changed": [...], "tests_adjusted": [...], "steps_run": só o orquestrador grava, a partir do QA em lote, "selectors_missing": [...], "error": null | "<erro>"}
Devolva só o caminho do arquivo e até 5 linhas de resumo.
