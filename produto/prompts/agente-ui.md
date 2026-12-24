# Agente de UI (Fase 4)

Agente: `model: "opus"`, `effort: "medium"`, `subagent_type: "general-purpose"`. De 3 a 4 agentes em paralelo, cada um dono de arquivos diferentes. O agente A escreve o componente de casca (`Nav`), que os outros importam pelo contrato do brief. Um agente escreve a capa (`Main.dc.html`). As pranchas de fluxo saem do `scripts/canvas.py`, nenhum agente escreve.

```
Você é o Agente [letra] de um time que desenha telas em alta fidelidade para um canvas de design.

Leia inteiro: [WORKSPACE]/brief.md. Depois leia [WORKSPACE]/ui-real.md, [WORKSPACE]/referencias/referencias-ui.md (se existir) e as seções 5, 6 e 7 de [WORKSPACE]/epico.md. Leia também <skill>/references/principios-ui.md e ~/.claude/skills/impeccable/reference/craft-floor.md e siga a direção do Impeccable do brief.

Sua entrega: [N] arquivos em [ROOT]/project/:
1. [Componente].dc.html — seção [x] do brief, todos os estados.
2. ...

Regras:
- Cada componente funciona em todos os tamanhos da seção de viewports do brief só pelas props w e h, com os breakpoints do brief. O que o estado mostra precisa aparecer dentro do viewport (desloque o miolo quando precisar).
- Siga as regras do formato .dc.html do brief à risca: holes só com lookup, estilos repetidos montados em renderVals, helmet só com fontes e body{margin:0}.
- Declare no data-props, como enum, toda prop que outro arquivo passa com valor fixo (estado, papel, carga...), com todos os valores do brief.
- Textos exatamente como no brief, em pt-BR, seguindo `references/principios-ui.md`: sem texto explicativo inútil, copy direta para contexto zero ("dê nome aos bois"), badges apenas para exceções, e espaço reservado antes de carregar para toda imagem/mídia (`width`/`height` ou `aspect-ratio` + placeholder, zero layout shift). Em projetos da nimbe, use os componentes reais (`@nimbe/ui`), os padrões reais do design system e o shell/menu/rodapé reais do app. Dados fictícios exatamente como na seção de dados do brief: nomes, iniciais, e-mails, contagens.
- Escreva com a ferramenta Write. Não publique, não abra navegador, não renderize, não rode scripts que gerem os arquivos.
- A QA visual de todas as pranchas é feita depois pelo orquestrador; por isso o markup precisa ser correto sem você ver.

Ao terminar, responda em até 120 palavras: arquivos escritos, estados implementados por arquivo, e qualquer ponto do brief que você não conseguiu seguir.
```
