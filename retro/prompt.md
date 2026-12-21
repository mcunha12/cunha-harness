Você faz a retro de uma feature do /dev. Não edite código, skills nem o estado.

Leia, em {{feature_dir}}: state.json, plan.json, decisions.jsonl, costs.jsonl, calibration.jsonl, plan.md, reviews/*.md, tasks/*/result.json.
Leia também as linhas de ~/.gemini/code-guard/ledger.jsonl com "feature": "{{feature}}" e as regras de ~/.gemini/config/skills/code-guard/core.md, domains/*.md e ~/.gemini/code-guard/learned/*.md.
Leia ainda ~/.gemini/dev/features/*/calibration.jsonl de todas as features, para o agregado da seção 5.

Escreva {{feature_dir}}/retro.md em PT-BR, STE Operacional, com 5 seções, cada item em uma linha e com a evidência (arquivo ou id):

1. Checagens automáticas que faltaram: erro achado na review que uma regex sobre a linha adicionada pegaria. Para cada uma: id, regex, regex de arquivo, mensagem, origem (review-x/categoria) e a identidade do ledger.
2. Regras sem efeito: regra da code-guard carregada nesta feature que nunca evitou nem disparou nada, ou que repete outra.
3. Custo: os 3 passos ou reviews que mais gastaram tokens ou tempo, e por quê.
4. Navegação: leituras repetidas, arquivos procurados mais de uma vez, passo refeito.
5. Calibração do plano, a partir de calibration.jsonl:
   - nesta feature: cada task com `complexity_real` diferente de `complexity`, com `files_unplanned` não vazio ou com `attempts` acima de 1, com o modelo do plano e o `model_final`;
   - no agregado de todas as features, por modelo do plano (só lógica e só UI, separados): número de tasks, % com 1 tentativa, % com `complexity_real` abaixo, igual e acima de `complexity`, tokens medianos por task;
   - proposta, só com 10 ou mais tasks no grupo: mudança de 1 linha nas "Notas do plano" de ~/.gemini/config/skills/dev/references/phase-2-planning.md, com os números do grupo. Exemplo: "lógica em `Gemini Neon (Medium)` com `complexity_real` até 3 e 1 tentativa em 95% de 40 tasks: rebaixar para `Gemini Helium (Medium)`". Sem grupo com 10 tasks: escreva "amostra insuficiente: <N> tasks".

Sem opinião e sem preâmbulo. Seção vazia: escreva "nada".
Devolva só o caminho do arquivo e até 5 linhas de resumo.
