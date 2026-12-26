# Telas (Fase 4)

Entregável: o **Design Canvas Viewer 1:1** (HTML autocontido em `~/Downloads/<slug>-telas.html` + pasta servida via `servir.py`), compatível com Claude, Gemini e Codex, com opção de publicar também no Artifact de Design do Claude quando disponível. Ele traz todos os estados, erros e avisos de cada tela, cada fluxo nos 6 dispositivos, nas orientações que o produto comporta, a capa e a página de componentes com seletor de estado (Tweaks) e comentários pinados. Os fluxos (passos numerados com legenda) são os storyboards.

Pastas: `ROOT = <workspace>/canvas`, arquivos em `ROOT/project/`. QA em `<workspace>/qa/`.

## 1. Preparar o Canvas (Viewer 1:1 padrão + Artifact opcional)

1. O runtime open-source da própria skill (`<skill>/scripts/dc_runtime.js`) e o viewer (`<skill>/scripts/viewer.html`) funcionam em qualquer runtime (Claude, Gemini/AGY, Codex) sem depender de API proprietária.
2. **Opcional (Claude com tipo Design habilitado)**: se o usuário pedir ou o ambiente tiver a ferramenta `Artifact` com tipo Design disponível, você pode *também* criar o Artifact (`action: "quickstart"`, `intent: "design"` → `publish` com `title: "<Iniciativa> — telas"`) e gravar a URL no `estado.md`. Se não houver `Artifact` (Gemini, Codex ou conta sem tipo Design), siga normalmente — o Viewer HTML 1:1 é o entregável padrão.

## 2. Coletar a UI real

Dispare `prompts/ui-real.md` (Haiku). Ele grava `<workspace>/ui-real.md`: navegação, breakpoints, textos, tokens e componentes do design system de hoje. Pode rodar junto com o builder check.

## 3. Escrever o brief

Arquivo `<workspace>/brief.md`. Modelo completo: `references/exemplo-brief.md`. Seções:

1. Formato `.dc.html`: copie a seção 1 de `references/dc-formato.md`, sem mudar.
2. Sistema visual: tokens do `ui-real.md` (marca, neutros, feedback, tipografia, botão, input, checkbox, chip, etiqueta, banner, snackbar, modal, bottom sheet, skeleton). Só tokens e componentes do design system do produto.
3. Viewports e layout: copie a seção 2 de `references/dc-formato.md`.
4. Contrato do componente de casca (`Nav`): props, itens por papel, iniciais do avatar por papel.
5. Dados fictícios: nomes, e-mails, iniciais (primeiro + último nome), grupos, contagens, datas. Uma tabela só, usada por todas as telas.
6. Componentes, estados e textos: por componente, o dono (Agente A, B...), o layout por viewport e cada estado com o texto exato. Os estados saem da tabela "Estados e mensagens" do épico.
7. Capa (`Main.dc.html`): título, "Telas prontas para desenvolvimento · <data>", "Como ler", "Fluxos" (F#, título, quem age), "Papéis" (a tabela de visibilidade do épico), "Viewports" com os breakpoints, "Tokens" com amostras.
8. Cenário de stress (seção 6 abaixo).

Regras anti-slop e corte do brief (`references/principios-ui.md`):
- Sem lorem ipsum, sem emoji, sem gradiente decorativo, sem card com borda colorida só à esquerda. Ícones do design system. Contraste de texto ≥ 4,5:1. Alvo de toque ≥ 44px no celular.
- **Delete textos inúteis**: corte subtítulos redundantes, parágrafos explicativos e helper texts óbvios. Se um texto só existe porque a hierarquia ou o fluxo não se explica sozinho, conserte o desenho e apague o texto.
- **Copy direta, contexto zero**: dê nome aos bois. Toda ação, rótulo, erro e estado vazio faz sentido para quem caiu na tela sem contexto prévio.
- **Badges só para exceções**: proibido badge/pill colorido para estado normal ou esperado ("Ativo", "Confirmado", categoria comum). Dado normal vai em texto simples.
- **Espaço reservado para imagens**: toda `<img>`, capa ou mídia declara `width`/`height` ou `aspect-ratio` fixo + fundo placeholder neutro + `object-fit: cover` (zero layout shift).
- **Referências**: se alguma tela ou fluxo novo não passou por `referencias-ui` na Fase 2, rode antes de fechar o brief e inclua as decisões de `<workspace>/referencias/referencias-ui.md` no brief.
- **Projetos da nimbe**: use exclusivamente a UI real, os componentes reais (`@nimbe/ui`), os padrões reais do design system e o shell/menu/rodapé reais do app (`references/brainstorm.md` §4, "Mockup no contexto da nimbe").

Direção do Impeccable no brief: as 5 linhas de direção do `estado.md` e, por tela, o modo e o brief do `shape` fechados na Fase 2. Os agentes de UI leem `references/principios-ui.md` e `~/.claude/skills/impeccable/reference/craft-floor.md` antes de escrever.

## 4. Fluxos e pranchas

1. Escreva `<workspace>/canvas/fluxos.json` a partir de §7 do épico:

```json
{
 "titulo": "<Iniciativa> — telas",
 "cor": "<cor de marca>",
 "capa": {"w": 1440, "h": 1380},
 "orientacoes": {"celular": ["retrato"], "tablet": ["retrato", "paisagem"], "desktop": ["paisagem"]},
 "componentes": [{"nome": "Nav", "w": 375, "h": 64}, {"nome": "Lista", "w": 375, "h": 667}],
 "fluxos": [
  {"n": 1, "titulo": "Cadastrar professor novo", "passos": [
   {"comp": "Lista", "estado": "default", "props": {}, "titulo": "Lista", "legenda": "Paula abre Professores e toca em Cadastrar professor."}
  ]},
  {"n": 9, "titulo": "Cenário de stress", "passos": [
   {"comp": "Lista", "estado": "default", "props": {"carga": "stress"}, "titulo": "Lista / stress", "legenda": "Paula coordena 8 cursos e 18 turmas."}
  ]}
 ]
}
```

   `orientacoes` vem do `estado.md` › Orientações e decide quais pranchas existem. Sem ela, o script gera as 12.
   Cada passo é um componente num estado. Prop além do estado (`carga`, `papel`) vai em `props`. A legenda diz quem age e o que faz, com o nome fictício, em 1 ou 2 frases.
2. Gere as pranchas e o índice: `python3 <skill>/scripts/canvas.py gerar <ROOT> <ROOT>/fluxos.json`.
3. Rode de novo depois de mudar o `fluxos.json`. A capa e os componentes não são tocados.

## 5. Agentes de UI

1. Divida os componentes entre 3 e 4 agentes (`prompts/agente-ui.md`, Opus). Cada arquivo tem um dono só. O Agente A escreve o `Nav`. Um agente escreve a capa.
2. Comece a Fase 4 enquanto o usuário responde as perguntas do builder check. Resposta que muda tela segue a Fase 3, passo 5, do `SKILL.md`.
3. Quando todos voltarem: `python3 <skill>/scripts/canvas.py checar <ROOT>`, sem pipe (o `| tail` esconde o exit). Ele aponta hole com expressão, `dc-import` com `/>`, import de arquivo que não existe, prop com valor fora do enum e board fora do índice. Corrija até zero problemas.

## 6. Cenário de stress (obrigatório, último fluxo)

1. Componentes de lista e detalhe ganham a prop `carga`, enum `"normal"|"stress"`, padrão `"normal"`.
2. Dados de stress: 8 ou mais grupos (cursos, produtos), 15 ou mais itens, vários grupos com 3 ou 4 itens, 1 grupo vazio, uma pessoa com nome e e-mail longos que aparece em 9 ou mais itens, e a pessoa com dois papéis quando o pedido tem papéis.
3. Regras de excesso, decididas por mim e registradas no épico §7 ("Muitos <itens> (decisões minhas, telas no F<n>)"): limite de etiquetas por linha com "+N", corte com reticências, quebra em até 2 linhas, lista que rola com cabeçalho e rodapé fixos, só o primeiro grupo aberto, iniciais do avatar.
4. Confira, depois do stress, um fluxo normal que usa os mesmos componentes rodando `python3 <skill>/scripts/visual_diff.py <workspace>/qa/r1 <workspace>/qa/r2 --esperados F<n_stress> --diff-dir <workspace>/qa/diff-stress` (0 tokens): a prop nova não pode alterar nenhuma prancha normal já aprovada.

## 7. QA local

1. Nunca use depuração remota no Chrome do usuário (usuário, 18/11/2026). O render das pranchas é o script Playwright chumbado do passo 4, com Chrome headless próprio. Olhar uma tela ao vivo é no Claude in Chrome. Nunca abra janela nova, nunca feche aba que a QA não abriu e nunca limpe cookies no Chrome do usuário.
2. Monte a pasta servida (usa automaticamente `<skill>/scripts/dc_runtime.js` e inclui o `viewer.html` 1:1 como `index.html`): `bash <skill>/scripts/preparar-qa.sh <ROOT> <workspace>/qa/site`.
3. Sirva com `python3 <skill>/scripts/servir.py subir <workspace>/qa/site --projeto <slug> --nome produto-qa-<slug>`. O comando sobe em segundo plano, com `no-store`, e devolve o JSON com a `url` (`http://produto-qa-<slug>.localhost`). Grave a `url` no `estado.md` › Rodadas de QA. Proxy do portless parado: `portless proxy start --unprivileged`, sem sudo. Sem portless, a `url` vem com a porta livre que o sistema escolheu. Nunca fixe porta. O servidor fecha sozinho em 4 h; rode de novo para renovar.
4. Rode `python3 ~/.claude/recurso/recurso.py qa`. Com `ok: false`, espere o render de outro worker terminar e rode de novo. Depois renderize: `QA_URL=<URL do passo 3> /Library/Frameworks/Python.framework/Versions/3.13/bin/python3 <skill>/scripts/roteiro-canvas-pw.py <workspace>/qa/site <workspace>/qa/r<n> [filtro]`. Um PNG por prancha, no tamanho do índice. Filtro opcional: trechos de nome separados por vírgula (`F6,F9`, `F6-SE-retrato,Lista`). O roteiro sai com erro se o servidor não responder ou se o filtro não achar prancha, e marca falha no PNG fora do tamanho do índice. Grava também `medidas.json` na pasta de saída: por prancha e passo, texto cortado (sem reticências, fora da tela ou estourando caixa fixa), fonte menor que 11px, alvo menor que 44px (só nas pranchas de celular, `-SE-` e `-ProMax-`), contraste abaixo de 4,5:1 (3:1 em texto grande) e imagem sem espaço reservado (`imagem_sem_reserva`). A linha final traz a contagem por tipo. A medida vale mais que o olho: rótulo cortado passa despercebido num PNG. Com o servidor de pé, rode `~/.claude/skills/impeccable/scripts/impeccable detect <URL do passo 3>/<Componente>.dc.html` para cada componente e grave a saída em `<workspace>/qa/r<n>/impeccable.txt` (cerca de 10 s por componente). Rode no componente, nunca na prancha: a moldura do canvas gera achado falso.
5. Rodada 1 (**Determinístico → Probabilístico**: QA + Roast Passada 1):
   - **Determinístico (0 tokens)**: rode `python3 <skill>/scripts/ux_copy_lint.py <ROOT>/project` e grave em `<workspace>/qa/r1/copy-lint.json` (além do `medidas.json` e `impeccable.txt` já gerados no passo 4).
   - **Probabilístico**: dispare `prompts/roast-ui.md` (Opus, Passada 1) sobre os PNGs e componentes, **sem passar o épico**, informando o resumo do `copy-lint.json` para que o roast não repita lixo óbvio e foque 100% em clareza semântica, tom de voz, hierarquia visual e corte de fricção. Salve o retorno em `<workspace>/qa/r1/roast.md`.
   - Dispare `prompts/qa-fix.md` (Opus), um agente por dono de arquivos, em paralelo. Passe a cada agente o `medidas.json`, `copy-lint.json`, `impeccable.txt` e `roast.md` da rodada. Aceite o retorno só com a lista de PNGs abertos cobrindo os fluxos do agente. Faltou PNG: devolva ao agente a lista que falta (`SendMessage`).
6. Rodada 2 (re-render + Roast Passada 2):
   - Rode o passo 2 e o passo 4 com o filtro dos fluxos e componentes corrigidos. Se houver rodada anterior (`qa/r1`), rode `python3 <skill>/scripts/visual_diff.py <workspace>/qa/r1 <workspace>/qa/r2 --esperados <filtro> --diff-dir <workspace>/qa/r2/diff` para detectar regressão visual inesperada em 0 tokens.
   - Dispare `prompts/roast-ui.md` (Opus, Passada 2) sobre os PNGs já enxutos para cortar o lixo restante e salve em `<workspace>/qa/r2/roast.md`. Se houver cortes aplicáveis, dispare `prompts/qa-fix.md` só nos arquivos afetados e faça a verificação filtrada.
   - Abra com Read os PNGs das telas mudadas e confira você mesmo todas as pranchas delas.
7. Teto de 2 rodadas por lote. Depois da 2ª, só verificação: render filtrado da prancha corrigida, sem agente, gravado no `estado.md`. Render completo ou agente novo depois da 2ª é a 3ª rodada e precisa do usuário. Lote é o conjunto de telas de uma mesma leva de agentes de UI: o canvas inicial é um lote, o cenário de stress é outro, cada pedido de mudança do usuário é outro.
8. Limite que sobrar entra na mensagem de entrega, em 1 linha cada.

## 8. Publicar e entregar o Viewer 1:1

1. **Entrega padrão (todos os runtimes — Claude, Gemini, Codex)**: gere o HTML standalone 1:1 (com todas as páginas, pranchas, Tweaks ao vivo e comentários):
   ```bash
   python3 <skill>/scripts/export_viewer.py standalone <ROOT> ~/Downloads/<slug>-telas.html
   ```
   Abra automaticamente no navegador (`open ~/Downloads/<slug>-telas.html`) e grave o caminho no `estado.md`. Para compartilhar por link com o time, sirva `<workspace>/qa/site` com `servir.py subir` (e `servir.py tunel` se precisar de URL pública) — comentários feitos no viewer local salvam direto em `comments.json`.
2. **Opcional (Claude com Artifact criado na seção 1)**: copie `<workspace>/canvas/project/` para `<scratchpad>/canvas-<slug>/project/`, releia com `Artifact` read se outra sessão criou, e rode `Artifact` publish com `root`, `file_path` e `files` (`project/*.dc.html` mudados + `project/canvas.json`).
3. Exporte/publique ao fim de cada rodada de QA, não a cada correção. A fonte durável é sempre `<workspace>/canvas/`.
