# Épico (Fase 3)

Arquivo: `<workspace>/epico.md`. Cópia publicada: o corpo do card do Notion. O épico tem 8 seções e termina em "Analytics e medição".

Exemplo completo: o card "[Professor] Professor Adjunto", https://app.notion.com/p/3ddb3b75c7e180e8bb93fe1544e29bc3 (17/11/2026).

## 1. Estrutura

```
Status: Rascunho · Desenvolvimento a partir de <data>

Fontes: <PRDs, épicos e discovery lidos>, código na main de <repo> (<data>), <repo> (<data>).

## 1. Contexto e problema
<O problema em 2 a 4 frases.>
Termos usados neste épico:
- <b>Termo</b> = definição, e onde ele mora no dado.
<Como funciona hoje: só os fatos de código que definem o problema.>

## 2. Objetivo
- <O que muda, para quem. Um item por mudança.>
- **Hipótese verificável:** Se fizermos <intervenção>, para <público>, esperamos <resultado mensurável>, porque <evidência ou suposição>.
- **Riscos e suposições (4 Riscos / CSD):** <o que é certeza, qual a suposição mais arriscada de valor/usabilidade/viabilidade e como mitigar>.

## 3. Escopo
### Incluído
### Fora de escopo
### Anti-objetivos
Se qualquer um destes acontecer, a entrega falhou, mesmo que as telas funcionem:
- <...>

## 4. Abordagens
<b>A. <nome>. Escolhida.</b> <bullets do que muda>
<b>B. <nome>. Inválida, por <N> motivos:</b> <lista numerada, um motivo por item>
<b>C. <nome>. Descartada.</b> <motivo>
Consequência da opção A: <o que deixa de valer>.

## 5. Regras de negócio
### RN-01 — <título>
- <regra: quem, quando, limite, exceção>

## 6. User stories
Cada história cita as regras de negócio (RN) e as páginas do Artifact (F1 a F<n>).
### US-01 — <título>
Como <papel>, quero <ação>, para <motivo>.
Critérios de aceite:
- <critério verificável, com a RN entre parênteses>
Telas: F1, F2.

## 7. Telas e fluxos
<Link do Artifact. Design system e versões. Dispositivos e orientações que o produto comporta.>
<Breakpoints adotados, marcados como hipótese quando o valor não está no repo.>
### Fluxos
As páginas F1 a F<n> do Artifact seguem esta numeração.
1. <quem faz o quê>
### <Tela nova>
### Muitos <itens> (decisões minhas, telas no F<n>)
### Estados e mensagens
| Tela | Estado | Comportamento |

## 8. Analytics e medição
### Perguntas de negócio, métricas de sucesso e guardrails
- **Sucesso (Leading/Lagging):** <KPI principal e meta ou linha de base.>
- **Guardrail Metrics (trade-off):** <o que NÃO pode piorar enquanto o KPI sobe — ex.: tickets de suporte, erro, abandono, latência.>
- *(Se envolver Teste A/B: amostra mínima e dias estimados via `scripts/experiment_calc.py sample-size`. Se envolver IA/LLM: autonomia/human-in-the-loop, fallback, guardrails, Evals e custo/usuário via `scripts/ai_cost_estimator.py` — ver `references/pm3-frameworks.md` §3.)*
### Plano de eventos (Tracking Plan)
Ferramenta: <SDK/plataforma usada no repo, levantada na Fase 1>. Convenção de nomes: <padrão do repo>.
Sem PII (nome, e-mail, CPF, telefone) nas propriedades. Cada evento dispara uma única vez por ação.
| Evento | Gatilho e tela (F#) | Propriedades (sem PII) | Critério de aceite |
```

## 2. Regras de conteúdo

1. **Termos.** Cada conceito tem um nome, definido em "Termos usados neste épico" e no glossário do `estado.md`. Papel, tela e entidade usam esse nome em todas as seções e em todo texto de tela. Origem diferente do mesmo conceito vira qualificador: "Professor cadastrado pelo coordenador". Nunca um segundo nome.
2. **Abordagens.** Registre a escolhida e o motivo de cada descartada. O usuário decide a abordagem; o motivo da invalidez fica no épico.
3. **RN.** Uma regra por item, numerada RN-01, RN-02. Tabela quando a regra cruza duas dimensões (papel × área, rota × problema × regra). Regra que eu decidi sem o usuário termina com "(Decisão minha.)". Fato de código entra na RN só quando define a regra: o endpoint que recusa, a tabela que audita, a configuração que o fluxo ignora.
4. **User stories.** Cubra cada papel da tabela de visibilidade, inclusive a Operação e os papéis de backoffice. Uma US por tarefa do papel. Cada critério de aceite é verificável: texto exato de tela, número, RN citada. Toda US termina com "Telas: F<x>" ou "Telas: nenhuma.".
5. **Fluxos.** A lista de §7 tem o mesmo número e o mesmo título das páginas F1 a F<n> do Artifact. O último fluxo é o cenário de stress.
6. **Estados e mensagens.** Uma linha por estado de tela, com o texto exato que aparece. Cada linha tem a prancha correspondente no Artifact.
7. **Gênero.** Texto de tela com pessoa usa "professor(a)" só quando o cadastro não tem gênero. Registre a regra no fim de §7.
8. **Analytics e medição.** Toda iniciativa define o que quer medir em §8: KPIs/funil de sucesso e o Tracking Plan com nome de evento no padrão do repo, gatilho ligado à tela (`F#`), propriedades sem PII e critério de aceite pronto para o `/dev` implementar. Se a iniciativa não precisa de medição nova, registre explicitamente o motivo em §8.

## 3. O que fica fora do épico

O épico não tem seção de implementação. Ficam fora: mudanças por repositório, ordem de deploy, formato de endpoint, nome de flag, cache, paginação, plano de tarefas e qualquer seção "deixado para o builder". O Tracking Plan (§8) é requisito de produto (o que medir e quando dispara), não detalhe de implementação.

O builder check aponta lacunas. Lacuna que muda regra vira RN ou critério de aceite. Lacuna que só muda o como fica com o time de desenvolvimento e não entra no épico.

## 4. Publicar no Notion

1. Releia o card com `notion-fetch` imediatamente antes de cada write. Monte o texto novo em cima do que voltou.
2. Card em branco: `notion-update-page` com `replace_content`. Card com texto: `update_content` com `old_str` copiado da última leitura.
3. Escape `<` de placeholder como `\<` ("Liberado em \<data>"). Negrito com `<b>`, código com `<code>`.
4. Depois do write, releia e confira que a mudança entrou.
5. Mesma mudança nos dois lugares, sempre: primeiro no `epico.md`, depois no card.
