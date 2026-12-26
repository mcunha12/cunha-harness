# Brainstorm (Fase 2)

Cópia adaptada da `superpowers:brainstorming` 7.0.0 (MIT, `scripts/companion/LICENSE`). Não carregue a skill da superpowers.

A sessão principal conduz, na conversa. O objetivo é descobrir o que o usuário quer e por quê antes de escrever o épico.

## 1. Regras da conversa

1. Roda em todo `/produto <pedido>`, mesmo com pedido completo. Pedido completo vira playback para o usuário confirmar. Pula só se o usuário pedir; grave isso no `estado.md`.
2. A primeira mensagem tem: como entendi o pedido; como o código funciona hoje, com os fatos dos agentes da Fase 1; o que o pedido muda nisso; o lote de perguntas.
3. Sem a mensagem que oferece pular as perguntas.
4. Perguntas em lote, para interromper o usuário o mínimo de vezes (usuário, 18/12/2026). Cada mensagem leva todas as perguntas abertas que não dependem de outra resposta, numeradas, a mais importante primeiro. Pergunta que depende de uma resposta pendente vai para o lote seguinte. Cada pergunta numa frase, sem lista de exemplos de resposta.
5. Pergunta aberta primeiro, ancorada num caso real: "Me conta a última vez que...", "Se só desse para fazer uma dessas bem, qual?". Menu de opções só quando o usuário travar ou pedir palpite.
6. Palpite que ele corrige vale mais que pergunta: "Meu palpite: X te incomoda por causa de Y?". Todo palpite vai marcado como palpite.
7. Pense largo em privado: gere várias ideias e descarte as fracas antes de propor. Mostre a comparação só quando ajuda a decidir.

## 2. Território

Território, não roteiro. Nunca leia os itens como perguntas.

| Tema | O que sai fechado |
|---|---|
| Objetivo | o que é, por que agora, hipótese verificável (`Se fizermos X, esperamos Y porque Z`), 4 Riscos / Matriz CSD e como o usuário sabe que deu certo (ver `references/pm3-frameworks.md`) |
| Regras de negócio | cada regra com quem, quando, limite e exceção; conflito entre fontes resolvido |
| Pontas soltas | estado vazio, erro, permissão, dado faltando ou sujo, legado, migração, concorrência, o que acontece com o que já existe |
| Prioridade de tela | celular, tablet ou desktop primeiro, decidido pelo usuário |
| Orientações | por tipo de dispositivo (celular, tablet, desktop), quais orientações o produto comporta: retrato, paisagem ou as duas. Entra no primeiro lote de perguntas e vai para o `estado.md` › Orientações |
| Propostas de UI | uma opção por solução diferente, por tela tocada, passadas pelo Impeccable, uma escolhida pelo usuário no navegador |
| Referências | o que ele viu em outro lugar e gostou ou odiou; consulte primeiro o Taste Vault (`python3 <skill>/scripts/taste_vault.py search <tema>`) |
| Arquitetura de informação | para formulários, cadastros, onboardings ou menus com >6 campos: proponha 2 opções de agrupamento por **ação → consequência (valor desbloqueado)** com matriz `campo atual → seção nova` garantindo 0 campos esquecidos, antes de desenhar tela |
| Analytics e medição | o que queremos medir para provar sucesso (KPIs, funil, adoção), quais eventos e propriedades precisam ser instrumentados (sem PII) e em qual ferramenta — fechado aqui para entrar no épico §8 e no dev |
| Fora do escopo | o que fica de fora e o que seria falha mesmo funcionando |

## 3. Playback

Assim que uma parte estiver clara, descreva de volta em 200 a 300 palavras. Cada mensagem leva o playback do que fechou e o lote de perguntas do que falta. Só o que o usuário disse entra como dele. Termine cada playback perguntando o que está errado ou faltando. Playback de tela vai com o mockup ao lado.

## 4. Companion visual (mockups no localhost)

Abra direto, sem perguntar, na primeira vez que ver ajuda mais que ler: tela, layout, fluxo, opções que ficam diferentes entre si, diagrama. Requisito, escopo e trade-off ficam no texto.

Iniciar, uma vez por iniciativa, com `run_in_background: true`:

```bash
bash <skill>/scripts/companion/start-server.sh --project-dir <workspace> --open
```

1. A saída traz `url`, `screen_dir` e `state_dir`. Grave os três no `estado.md` › Companion. Passe ao usuário a `url` completa, com o `?key=`.
2. Os arquivos ficam em `<workspace>/.superpowers/brainstorm/`.
3. Antes de cada tela, confira que `<state_dir>/server-info` existe e `<state_dir>/server-stopped` não. Se caiu, rode o mesmo comando: a porta e a aba aberta se mantêm.
4. Remote Control ativo (o sistema avisa que o usuário acompanha a conversa de outro dispositivo): abra o túnel junto com o companion, sem perguntar, e mande o link do túnel no lugar do localhost. O usuário liga o Remote Control quando sai de casa (Marcelo, 23/11/2026). Usuário fora do PC por outro aviso: mesma coisa. Abra o túnel com `python3 <skill>/scripts/servir.py tunel --projeto <slug> --url http://127.0.0.1:<porta>`. Mande a `url_publica` com o `?key=`. O túnel fecha sozinho em 1 h: rode de novo para renovar, e o link muda. Feche com `servir.py parar <slug>` ao fim dos mockups.

Loop por tela:

1. Escreva um arquivo novo em `screen_dir` com a ferramenta Write, nome semântico (`cadastro.html`, `cadastro-v2.html`). Nunca reuse nome.
2. Escreva fragmento, sem `<html>`: o servidor aplica o template. Opções com `<div class="options">` e `<div class="option" data-choice="a" onclick="toggleSelect(this)">`. Mockup grande com `<div class="cards">` e `class="card"`. Lado a lado com `class="split"`. Classes completas em `scripts/companion/frame-template.html`.
3. Cada tela traz a pergunta no topo e as opções. Lote com várias perguntas visuais: uma tela só, uma seção por pergunta, cada seção com o próprio `<div class="options">` e `data-choice` prefixado pelo número da pergunta (`p1-a`, `p2-c`).
4. No chat: a `url`, 1 linha do que está na tela e o pedido para clicar na opção e responder no terminal. Termine o turno.
5. No turno seguinte, leia `<state_dir>/events` (JSONL de cliques; o último `choice` de cada prefixo é a escolha daquela pergunta) e junte com o texto do usuário. Nunca faça poll desse arquivo.
6. Feedback que muda a tela gera nova versão. Avance só com a tela validada.
7. Ao voltar para o texto, grave `waiting.html` com `<p class="subtitle">Continuando no terminal...</p>`.
8. No fim da Fase 2: `bash <skill>/scripts/companion/stop-server.sh <pasta que contém o state_dir>`.

### Mockup no contexto da nimbe

Vale quando a iniciativa toca um app do monorepo da nimbe, na Fase 2 e na Fase 4 (Marcelo, 24/12/2026). O mockup é 1:1 com o código que iria para o repo.

1. Primeiro, veja como o app monta a tela hoje: shell, menu, rodapé, rota, CSS, padrões reais do design system e componentes da tela vigente.
2. Monte o mockup com a UI real, os componentes reais (`@nimbe/ui`), os padrões reais do design system, o CSS do app e o menu e o rodapé que já existem. HTML solto que imita o visual é recusado.
3. Trabalhe numa cópia do app em `<workspace>/app/`, com o `node_modules` do repo por link. O repo não muda.
4. Empacote a cópia sem mudanças e compare com a tela vigente. Aplique a proposta depois que as duas baterem.
5. Publique no companion o app empacotado, em iframe no tamanho real do dispositivo.
6. Na Fase 4, o Artifact segue os componentes, padrões, medidas e textos reais desse mockup e do design system (`@nimbe/ui`).

### Propostas de UI com Impeccable

Toda opção de UI passa por referências reais, princípios de corte (`references/principios-ui.md`) e Impeccable antes de ir ao navegador (usuário, 18/12/2026). A CLI é `~/.claude/skills/impeccable/scripts/impeccable`.

1. **Referências antes de desenhar (obrigatório para toda tela ou fluxo novo)**: rode a skill `referencias-ui` (`python3 ~/.claude/skills/referencias-ui/scripts/buscar_referencias.py "<tela ou fluxo>" --plataforma mobile|web|ambos --apps "<apps grandes>" --out <workspace>/referencias`). Abra as imagens baixadas com `Read`, preencha a análise em `<workspace>/referencias/referencias-ui.md` e use as decisões de "O que adotar" nas propostas.
2. Uma opção por solução diferente, sem teto de quantidade. Duas opções em que uma é a outra mais evoluída viram uma só: mostre a mais evoluída. Cada opção aparece no dispositivo prioritário, nas orientações que o produto comporta, lado a lado (`class="split"`).
3. Carregue a skill `impeccable`. Rode `impeccable context --target <rota ou arquivo>` uma vez por tela, com o cwd no repo clonado na Fase 1. Sem repo, rode sem `--target`.
4. Monte o brief da tela pelo `~/.claude/skills/impeccable/reference/shape.md`: 3 a 5 itens (job, modo da tela, estados, hierarquia, o que não muda). As perguntas do `shape` entram no lote de perguntas, sem rodada própria.
5. Escreva as 5 linhas de direção (`~/.claude/skills/dev/references/unslop.md`):
   - Produto: o que faz e para quem, em 1 frase.
   - Caráter: 2 a 3 palavras concretas. Proibido "clean", "moderno", "elegante", "minimalista", "premium".
   - Mundo: o lugar ou material de onde o produto vem. Define o tom dos neutros, o acento e o visual.
   - Momentos: os 1 ou 2 pontos onde a tela ganha cor e detalhe.
   - Assinatura: 1 detalhe que só esse produto teria, usado sempre igual.
   Produto com marca real mantém a marca e monta a direção em volta dela. A direção vale para a iniciativa inteira: escreva uma vez e grave no `estado.md`.
6. Leia `references/principios-ui.md` e `~/.claude/skills/impeccable/reference/craft-floor.md` antes do mockup. Só tokens e componentes do design system de hoje, levantados na Fase 1. Conteúdo real do domínio, sem lorem ipsum. Toda imagem/capa/mídia reserva espaço antes de carregar (`width`/`height` ou `aspect-ratio` fixo + placeholder).
7. **Roast subtrativo antes do navegador (2 passadas)**: antes de abrir o mockup no companion, faça 2 passadas de corte nele — delete textos inúteis (se o texto explica o campo ou a tela, conserte a hierarquia e apague o texto), troque copy vaga por plain copy ("dê nome aos bois", contexto zero), remova todo badge que não seja exceção real e corte caixas/divisórias redundantes.
8. Rode `impeccable detect <arquivo do mockup>` até zerar os achados. Achado que é decisão do design system fica, com o motivo em 1 linha.
9. A opção escolhida, o brief da tela, as decisões de `referencias-ui.md` e a direção entram no épico §7 e no brief da Fase 4.

## 5. Tamanho

Feche cedo com o usuário o tamanho do entregável de telas: Artifact de alta fidelidade com todos os estados, erros e avisos, nos 6 dispositivos (`references/dc-formato.md` §2), nas orientações que o produto comporta. Diga em 1 linha. O usuário pode mudar.

## 6. Abordagens

2 ou 3, cada uma com o que muda e o que custa, e a recomendada. O usuário escolhe. O motivo de cada descartada vai para o épico §4.

## 7. Sinais de erro

| Pensamento | Realidade |
|---|---|
| "Vou dar opções para poupar esforço" | Opção direciona. Peça a descrição primeiro. |
| "Vou preencher com padrões sensatos" | Diga cada padrão em voz alta. Padrão que ele não ouviu ele não pôde recusar. |
| "Ele disse 'boa' para a ideia" | A aprovação cobre o que foi mostrado. Épico não escrito não está aprovado. |
