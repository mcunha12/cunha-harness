# Mapa dos repos (Fase 1)

Agente: `model: "haiku"`, `effort: "medium"`. Um agente por grupo de repos (ex.: front + BFF + API de um produto; backoffice). Disparo em paralelo, antes da primeira pergunta ao usuário.

Preencha os colchetes. As perguntas saem do pedido: cada uma cobre uma parte que o pedido muda.

```
Read-only research. Repos (fresh clones, main branch) under:
[PASTA DOS CLONES]
- [repo-1]
- [repo-2]

Context: [2 a 5 frases: o que o time de produto quer mudar, em termos do pedido do usuário. Cite o PRD ou épico anterior quando existir e o que ele planejava.] Find out what the code ACTUALLY does today.

Answer each question with file:line evidence and short code snippets (max ~10 lines each). Say "not found" explicitly when something does not exist. Do not speculate.

1. [Quem é o usuário e o que ele pode ver: auth, papéis, guards, escopo. Termos para grep.]
2. [A entidade que liga usuário ao objeto do pedido: schema e a query da listagem.]
3. [Como o objeto é criado hoje: endpoint, quem chama, campos obrigatórios.]
4. [Leitura e edição: endpoints, onde o dado mora, edição por outra pessoa.]
5. [Telas e navegação: onde o menu é definido, como itens aparecem e somem (flag, papel).]
6. [Design system: pacotes e versões, componentes importados, como o tema é aplicado.]
7. [Serviços externos chamados, com o nome da env da URL base.]
8. [Analytics e medição hoje: ferramenta/SDK usado (PostHog, Amplitude, Mixpanel, GA4, Segment ou próprio), convenção de nomes de eventos e propriedades existentes, e onde eventos são disparados.]

Output: a compact report, one section per question, each with findings + file:line. Max ~900 words.
```
