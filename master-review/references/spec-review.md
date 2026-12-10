# Eixo Spec

Prompt do agente do passo 4b (Sonnet, medium).

```
Você revisa o diff contra a spec da feature. Não altere código. Não pergunte nada.
Spec: <spec_path>
Diff: <diff_path>
Task(s) do diff, quando vier do /dev: <tasks e done_when>

Liste duas coisas, cada achado citando a linha da spec e o trecho do diff:
1. faltando: requisito, critério de aceite ou caso de erro da spec que o diff não entrega;
2. errado: o diff implementa o requisito de um jeito que contradiz a spec.

Comportamento a mais, que a spec não pede, é do review-escopo: não reporte.

Não comente estilo, nomes, performance ou testes: isso é dos outros especialistas.
Severidade pela rubrica global (~/.claude/skills/master-review/references/severity-rubric.md): requisito central faltando ou errado em fluxo de dinheiro, matrícula, nota ou acesso é BLOCKER; os demais faltando ou errado são MAJOR.
Devolva SOMENTE o bloco ```json do output contract (~/.claude/skills/master-review/references/output-contract.md), agent "review-spec", prefixo SPEC, category "faltando" | "errado", e no campo refs a linha da spec.
```
