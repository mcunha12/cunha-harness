# Frameworks de Produto (destilados dos 33 cursos da PM3)

Use sob demanda na Fase 2 (Brainstorm) e Fase 3 (Épico). Nunca despeje frameworks genéricos; aplique apenas o que resolve risco real da iniciativa.

## 1. Enquadramento, Hipótese e 4 Riscos (obrigatório em toda iniciativa)
- **Sintoma vs. Causa Raiz**: antes de propor tela, separe o sintoma relatado da causa raiz (use 5 Porquês quando o pedido chegar como "quero um botão X").
- **Hipótese Verificável** (entra em §1/§2 do épico): *"Se fizermos [intervenção], para [público], esperamos [métrica/resultado mensurável], porque [evidência ou suposição]."*
- **Matriz CSD + 4 Riscos**: separe o que é **Certeza** (dado/código) do que é **Suposição** (precisa validar) e cheque os 4 riscos: *Valor* (alguém quer?), *Usabilidade* (consegue usar?), *Viabilidade Técnica* (dá para construir?) e *Negócio* (compensa?).

## 2. Ativação e Service Blueprint (onboarding, cadastro e produtos com Operação)
- **Ativação**: mapeie **Setup Moment** (mínimo obrigatório para funcionar) → **Aha Moment** (primeiro valor real sentido) → **Time to Value (TTV)**. Corte tudo que atrasa o Aha Moment.
- **Service Blueprint (Frontstage × Backstage)**: quando há Operação/backoffice/suporte por trás (como cadastros, aprovações ou atendimento), mapeie no fluxo o que o usuário vê (Frontstage) e o que a Operação/sistema executa (Backstage) para não esquecer telas de backoffice.

## 3. AI Product Blueprint — Metodologia CORE (quando a iniciativa usa IA/LLM)
1. **Escolha a interface certa (4 Interfaces de IA)**: *Invisível* (automática no fundo) · *Insight* (sugestão/card) · *Conversacional* (chat) · *Agêntica* (executa passos). Nunca force chat onde botão ou sugestão inline é mais rápido.
2. **Trava de complexidade**: comece por prompt simples → workflow em blocos → RAG → agente só quando necessário.
3. **CORE** (entra no épico §5/§8):
   - **C**hoose: nível de autonomia da IA e onde há revisão/confirmação humana (*human-in-the-loop*).
   - **O**perate: transparência (mostrar o que a IA faz, citação de fonte, SLA de espera explícito).
   - **R**educe: guardrails de entrada/saída, proteção contra PII/injeção e **fallback explícito** quando a IA errar ou não souber.
   - **E**valuate: dimensões de qualidade, conjunto mínimo de **Evals** (5–10 casos reais), métrica de ganho real (taxa de edição/`dismiss` × tempo economizado) e estimativa de custo mensal com `scripts/ai_cost_estimator.py`.

## 4. Métricas em 3 Camadas e Experimentação (§8)
- **Sucesso (Leading/Lagging)** + **Experiência** + **Guardrail Metrics (trade-off — o que NÃO pode piorar**, ex.: suporte, erro, churn, latência).
- Se a iniciativa prevê **Teste A/B**, rode `scripts/experiment_calc.py sample-size` antes de fechar §8: se exigir >45 dias, troque A/B por teste qualitativo/usabilidade. Ao analisar resultado, rode `experiment_calc.py srm` para descartar Sample Ratio Mismatch.

## 5. Priorização de Escopo e Pricing
- Pedido inchado (>8 itens): rode `scripts/experiment_calc.py rice` ou corte via **MoSCoW** para definir o que vai para "Fora de escopo" no épico.
- Iniciativa de monetização/planos: defina **métrica de valor (value metric)**, **empacotamento (packaging)** e teste de disposição a pagar antes de travar preços.
