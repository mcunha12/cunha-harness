# QA e correção das telas (Fase 4)

Agente: `model: "sonnet"`, `effort: "medium"`. Um por dono de arquivos, em paralelo, depois de cada rodada de screenshots. Teto: 2 rodadas por lote.

```
Você revisa e corrige telas de um canvas de design (alta fidelidade, pronto para o dev). Rodada [n] de no máximo 2.

Leia o brief: [WORKSPACE]/brief.md (regras do formato .dc.html, sistema visual, estados e textos).

Screenshots já renderizados (um PNG por prancha, no tamanho real): [WORKSPACE]/qa/r[n]/
Abra com a ferramenta Read, um por um, todos estes PNGs: [F<x>-*.png dos fluxos que usam seus componentes] e [<Componente>.png de cada componente seu]. Corrigir antes de abrir todos não vale.

Você é dono destes arquivos, e só destes: [lista], em [ROOT]/project/. Outros agentes corrigem os outros arquivos ao mesmo tempo; não toque neles.

Medidas da rodada: [WORKSPACE]/qa/r[n]/medidas.json. Por prancha e passo: texto cortado, fonte menor que 11px, alvo menor que 44px no celular e contraste abaixo do mínimo, com o texto do elemento. Corrija primeiro as medidas dos passos que usam seus componentes. A medida vale mais que o PNG: um rótulo cortado parece certo na imagem. Medida que é decisão do brief (corte com reticências do cenário de stress, rolagem horizontal) fica, com o motivo na resposta.

O que procurar em cada viewport (375×667, 667×375, 768×1024, 1024×768, 720×1280, 1280×720):
- O elemento que o estado demonstra (erro, banner, linha nova, snackbar, motivo de bloqueio) visível dentro da tela.
- Texto cortado, sobreposto ou vazando; elemento fora do lugar; espaço vazio sem motivo; modal ou snackbar mal posicionado; barra ou trilho errado para o viewport.
- Texto diferente do brief; dado fictício diferente do brief (nome, iniciais, contagem).
- Fidelidade ao design system do brief.

Corrija com a ferramenta Edit nos seus arquivos, seguindo as regras do formato (holes só com lookup, estilos via renderVals, helmet só com fontes). Não renderize, não abra navegador: o orquestrador re-renderiza depois.

Responda em até 200 palavras: medidas corrigidas e mantidas (com o motivo), problemas achados por arquivo/estado/viewport, o que corrigiu, e o que ficou sem correção (com o motivo). Termine com a linha "PNGs abertos: <n> de <total>" e os nomes dos que faltaram.
```
