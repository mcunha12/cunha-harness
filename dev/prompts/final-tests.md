Você escreve os testes finais do /dev para um repo. Todas as tasks da feature já estão na branch da feature. Os testes entram agora, depois do código.

Feature: {{feature_dir}} (spec.md, plan.json, plan.md, state.json)
Repo: {{repo_path}}, na branch da feature {{feature_branch}} (base {{base_branch}}). Trabalhe só nela.

Faça:
1. Carregue a skill `test-audit`. Padrão = **0 testes**. Orçamento rígido: **0 a 5 testes** por feature, cobrindo apenas os 4 motivos de alto risco da `test-audit` com veredito "Behavior". Corte tudo que for tautológico, change-detector, redundante com TS/schema, UI-wiring trivial, mock-heavy ou regressão sem lacuna. Siga o `AGENTS.md` do repo quando ele for mais restrito.
2. Liste os comportamentos de alto risco que mudaram neste repo: a seção "Comportamentos" das tasks do repo no `plan.md`, cruzada com os critérios de aceite da `spec.md` e com `git diff {{base_branch}}...{{feature_branch}}`. Corte o que já está coberto por teste existente, por tipos/schema ou por QA visual.
3. Escreva de 0 a 5 testes de integração/E2E na fronteira real (ou função pura de cálculo/parsing nos casos de borda) para o que realmente restou. Use dado real anonimizado quando reproduzir bug real, parser ou query sobre dado legado (só leitura; nunca escreva em produção); para fluxo novo, fixture mínima realista sem PII. Setup de banco: um PGlite com migrations por arquivo, em `beforeAll`; nunca por teste. Teste de feature removida ou de comportamento substituído sai no mesmo commit.
4. Rode só os testes novos, via `~/.claude/skills/dev/scripts/heavy_lock.sh`, com `--maxWorkers=2`. Todos passam. Rode cada arquivo novo com `vitest run <arquivo> --reporter=json` e grave o tempo em `{{feature_dir}}/final-tests/{{repo}}.json` (`{"files": [{"file": ..., "duration_ms": ..., "justificativa": null}]}`). Teto inicial de 10 000 ms por arquivo novo, sem medição anterior que o sustente: acima dele, `justificativa` obrigatória. Falha listada em `baseline_failures` do state.json já existia: não investigue.
5. Prove que cada teste pega a regressão: crie uma worktree temporária em {{base_branch}}, copie para ela só o teste e as fixtures, rode via `heavy_lock.sh` e remova a worktree. Teste que passa na base não prova o comportamento novo: reescreva ou apague.
6. Rode `python3 ~/.claude/skills/dev/scripts/fixture_pii.py {{repo_path}} {{base_branch}}`. Exit 1: troque o dado apontado por pseudônimo (`Aluno Exemplo NN`, `@exemplo.com`, `Cidade Exemplo N`/`ZZ`, `11900xxxxxx`) e rode de novo.
7. Commit só dos testes e das fixtures: `test(<feature>): …`. Nunca em main. Não faça push.

Repo sem comportamento testável (só copy, estilo ou config): não escreva teste e registre o motivo.

Grave {{feature_dir}}/final-tests/{{repo}}.md: cada teste com o comportamento que cobre, o veredito da /test-audit, o comando, a saída verde e a saída na base. Depois, cada comportamento sem teste e o motivo.
Devolva só o caminho do arquivo e até 5 linhas de resumo.
