# Fase 2 — Plano da feature

Roda quando a feature começa: `devstate.py phase <dir> planning`. Nunca roda antes: o código envelhece.

1. Revalidação. Cruze os arquivos que as features anteriores alteraram (`git diff --name-only` das branches delas) com o mapeamento desta feature. Com interseção, as decisões da spec que dependem desses arquivos voltam ao Marcelo.
2. Branches. Crie `feat/<slug>` em cada repo a partir da base e registre em `state.json`.
3. Baseline de falhas. Use os comandos descobertos por `scripts/discover_commands.py` (nunca chute `npm` vs `pnpm` ou nome de script). Rode uma vez, na base, os testes da área que a feature toca (via `heavy_lock.sh`, workers limitados). Grave os que já falham: `devstate.py baseline <dir> '<json-list>'`. Task, testes finais e gate não reinvestigam essas falhas.
4. Plano. Dispare 1 agente com `prompts/plan-feature.md` passando o JSON do `discover_commands.py` para que toda task já nasça com o comando exato de verificação. Ele lê o código uma vez e grava `plan.json`, `plan.md` e o `steps.json` de cada task com UI. O baseline e o plano podem rodar na mesma mensagem. Modelo:
   - trilha curta: o mapeamento da Fase 1 cita até 5 arquivos num repo só e a spec não toca tema de risco 4 ou 5 (tabela abaixo). Plano em `sonnet` `medium`. Grave a decisão com o motivo;
   - senão, `opus` `high`.
5. Conferência. Leia o `plan.json`:
   - toda task toca um repo só;
   - `depends_on` cita só tasks anteriores na lista;
   - toda task com `has_ui` tem `tasks/<id>/steps.json`;
   - se a seção 6 ("Dado e medição") da `spec.md` lista eventos de analytics, existe task cobrindo a instrumentação deles com critérios de aceite verificáveis (sem PII e sem disparo duplicado, validados no gate pelo `review-observabilidade`);
   - se alguma task integra SDK ou API de terceiros com comportamento não comprovado no repo, o plano prevê um learning test mínimo na fronteira antes de implementar a integração completa;
   - plano da trilha curta sem task de risco 4 ou 5. Com uma, refaça o plano em `opus` `high` e grave a decisão.

   Erro: devolva ao mesmo agente (SendMessage) com a lista do que corrigir.
6. `devstate.py phase <dir> execution`. A execução começa sem esperar aprovação. Ao Marcelo vai 1 linha: número de tasks, repos e o tipo de gate (curto, lean ou full).

## Notas do plano

O plano escolhe o modelo de cada task e os overrides da review. O risco escolhe o tipo de gate.

| Nota | Complexidade | Risco |
|---|---|---|
| 1 | 1 arquivo, mudança local | copy, estilo, sem lógica |
| 2 | 2 a 3 arquivos no mesmo módulo | UI com lógica local |
| 3 | 4 a 8 arquivos ou 2 módulos | regra de negócio coberta por teste existente |
| 4 | 9 a 15 arquivos, 3+ módulos ou lógica nova não trivial | contrato entre serviços, autenticação, dinheiro, dado de usuário |
| 5 | mais de 15 arquivos ou mudança transversal | migration de schema, dado irreversível, segurança |

Modelo da task (tabela da SKILL.md, seção 4):

- Lógica: `haiku` `medium`. `sonnet` `medium` com complexidade 4 ou 5, lógica nova não trivial ou 5 ou mais regras de negócio.
- UI: `sonnet` `medium`. `sonnet` `high` ou `opus` `medium` com tela nova, estado de tela complexo ou animação.
- Task com lógica e UI conta como UI.

Review:

- Toda task com risco 1 ou 2: gate `curto` (`references/phase-3-execution.md`, seção 4). Maior risco 3: `lean`. Alguma task com risco 4 ou 5: `master-review` full.
- Tema crítico ou de alta complexidade: o plano grava o override daquele tema (`high` ou `xhigh`) com o motivo. Exemplo: migration irreversível → `migrations:xhigh`; mudança de autorização → `seguranca:high`.
- Scan da review: `low` só em diff pequeno sem tema crítico; senão `medium`.
