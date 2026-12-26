# Modo Fast-Track (`/dev --fast <pedido>`)

Rota enxuta para mudanças triviais e bem delimitadas: menos tempo e menos tokens, mantendo branch isolada, verificação real e gate curto.

## 1. Critérios de elegibilidade (todos obrigatórios)

Só use `--fast` quando **todos** os critérios abaixo forem verdadeiros:
1. **1 repositório só**.
2. **Até 3 arquivos** alterados (estimativa inicial e conferida no diff final).
3. **Sem tema de risco 4 ou 5**: nada de migration de schema, autenticação/autorização, dinheiro/cobrança, PII/LGPD, contrato breaking entre serviços ou tela nova complexa.
4. **Escopo claro**: sem ambiguidade de regra de negócio que exija brainstorm longo.

## 2. Trava de promoção automática

Se durante a execução a mudança:
- ultrapassar **3 arquivos**, ou
- tocar qualquer arquivo de risco 4 ou 5, ou
- revelar ponta solta de regra de negócio,

**pare o `--fast` imediatamente**, avise o usuário em 1 linha (`[fast → completo] escopo cresceu (<motivo>); promovendo para /dev completo`) e entre na Fase 1/2 normal sem descartar o trabalho já feito.

## 3. Fluxo do `--fast`

1. **Comandos estáticos (0 tokens)**: rode `python3 ~/.claude/skills/dev/scripts/discover_commands.py <repo>` para pegar os comandos exatos de `test`, `lint` e `typecheck`.
2. **Branch**: crie `feat/<slug>` ou `fix/<slug>` a partir da base (nunca em `main`/`master`).
3. **Implementação direta**: sem gerar `plan.json`, sem worktree extra e sem subagente de planejamento. Aplique o `code-guard` dos domínios tocados e implemente.
4. **Verificação real (com `not_run` proibido como `pass`)**: rode testes dos arquivos alterados + typecheck/lint (via `heavy_lock.sh --kind build`, workers limitados).
5. **Gate curto**: rode `master-review --curto` no diff e emita o bloco ```` ```gate-result ```` validado por `scripts/gate_contract.py`.
6. **Entrega**: apresente o resumo em até 5 linhas e peça confirmação antes de push/MR.
