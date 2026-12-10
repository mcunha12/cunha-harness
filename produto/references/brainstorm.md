# Brainstorm (Fase 2)

Cópia adaptada da `superpowers:brainstorming` 7.0.0 (MIT, `scripts/companion/LICENSE`). Não carregue a skill da superpowers.

A sessão principal conduz, na conversa. O objetivo é descobrir o que o usuário quer e por quê antes de escrever o épico.

## 1. Regras da conversa

1. Roda em todo `/produto <pedido>`, mesmo com pedido completo. Pedido completo vira playback para o usuário confirmar. Pula só se o usuário pedir; grave isso no `estado.md`.
2. A primeira mensagem tem: como entendi o pedido; como o código funciona hoje, com os fatos dos agentes da Fase 1; o que o pedido muda nisso; 1 pergunta.
3. Sem a mensagem que oferece pular as perguntas.
4. Cada mensagem termina com 1 pergunta, numa frase, sem lista de exemplos de resposta.
5. Pergunta aberta primeiro, ancorada num caso real: "Me conta a última vez que...", "Se só desse para fazer uma dessas bem, qual?". Menu de opções só quando o usuário travar ou pedir palpite.
6. Palpite que ele corrige vale mais que pergunta: "Meu palpite: X te incomoda por causa de Y?". Todo palpite vai marcado como palpite.
7. Pense largo em privado: gere várias ideias e descarte as fracas antes de propor. Mostre a comparação só quando ajuda a decidir.

## 2. Território

Território, não roteiro. Nunca leia os itens como perguntas.

| Tema | O que sai fechado |
|---|---|
| Objetivo | o que é, por que agora, como o usuário sabe que deu certo |
| Regras de negócio | cada regra com quem, quando, limite e exceção; conflito entre fontes resolvido |
| Pontas soltas | estado vazio, erro, permissão, dado faltando ou sujo, legado, migração, concorrência, o que acontece com o que já existe |
| Prioridade de tela | mobile, tablet ou desktop primeiro, decidido pelo usuário; toda tela tem versão retrato e paisagem |
| Propostas de UI | 2 a 4 opções por tela tocada, uma escolhida pelo usuário no navegador |
| Referências | o que ele viu em outro lugar e gostou ou odiou |
| Fora do escopo | o que fica de fora e o que seria falha mesmo funcionando |

## 3. Playback

Assim que uma parte estiver clara, descreva de volta em 200 a 300 palavras e volte às perguntas da parte seguinte. Playback e perguntas alternam a conversa inteira. Só o que o usuário disse entra como dele. Termine cada playback perguntando o que está errado ou faltando. Playback de tela vai com o mockup ao lado.

## 4. Companion visual (mockups no localhost)

Abra direto, sem perguntar, na primeira vez que ver ajuda mais que ler: tela, layout, fluxo, opções que ficam diferentes entre si, diagrama. Requisito, escopo e trade-off ficam no texto.

Iniciar, uma vez por iniciativa, com `run_in_background: true`:

```bash
bash <skill>/scripts/companion/start-server.sh --project-dir <workspace> --open
```

1. A saída traz `url`, `screen_dir` e `state_dir`. Grave os três no `estado.md` › Companion. Passe ao usuário a `url` completa, com o `?key=`.
2. Os arquivos ficam em `<workspace>/.superpowers/brainstorm/`.
3. Antes de cada tela, confira que `<state_dir>/server-info` existe e `<state_dir>/server-stopped` não. Se caiu, rode o mesmo comando: a porta e a aba aberta se mantêm.
4. Remote Control ativo (o sistema avisa que o usuário acompanha a conversa de outro dispositivo): abra o túnel junto com o companion, sem perguntar, e mande o link do túnel no lugar do localhost. O usuário liga o Remote Control quando sai de casa (Marcelo, 23/11/2026). Usuário fora do PC por outro aviso: mesma coisa. Abra o túnel com `run_in_background: true`, `cloudflared tunnel --no-autoupdate --url http://127.0.0.1:<porta>`. Mande o link `trycloudflare.com` com o `?key=`. Feche o túnel ao fim dos mockups.

Loop por tela:

1. Escreva um arquivo novo em `screen_dir` com a ferramenta Write, nome semântico (`cadastro.html`, `cadastro-v2.html`). Nunca reuse nome.
2. Escreva fragmento, sem `<html>`: o servidor aplica o template. Opções com `<div class="options">` e `<div class="option" data-choice="a" onclick="toggleSelect(this)">`. Mockup grande com `<div class="cards">` e `class="card"`. Lado a lado com `class="split"`. Classes completas em `scripts/companion/frame-template.html`.
3. Cada tela traz a pergunta no topo e 2 a 4 opções.
4. No chat: a `url`, 1 linha do que está na tela e o pedido para clicar na opção e responder no terminal. Termine o turno.
5. No turno seguinte, leia `<state_dir>/events` (JSONL de cliques; o último `choice` é a escolha) e junte com o texto do usuário. Nunca faça poll desse arquivo.
6. Feedback que muda a tela gera nova versão. Avance só com a tela validada.
7. Ao voltar para o texto, grave `waiting.html` com `<p class="subtitle">Continuando no terminal...</p>`.
8. No fim da Fase 2: `bash <skill>/scripts/companion/stop-server.sh <pasta que contém o state_dir>`.

### Propostas de UI

1. 2 a 4 opções por tela, retrato e paisagem lado a lado (`class="split"`), no tamanho prioritário.
2. Só tokens e componentes do design system de hoje, levantados na Fase 1. Conteúdo real do domínio, sem lorem ipsum.
3. A opção escolhida entra no épico §7 e no brief da Fase 4.

## 5. Tamanho

Feche cedo com o usuário o tamanho do entregável de telas: Artifact de alta fidelidade com todos os estados, erros e avisos, nos 6 viewports. Diga em 1 linha. O usuário pode mudar.

## 6. Abordagens

2 ou 3, cada uma com o que muda e o que custa, e a recomendada. O usuário escolhe. O motivo de cada descartada vai para o épico §4.

## 7. Sinais de erro

| Pensamento | Realidade |
|---|---|
| "Vou dar opções para poupar esforço" | Opção direciona. Peça a descrição primeiro. |
| "Vou preencher com padrões sensatos" | Diga cada padrão em voz alta. Padrão que ele não ouviu ele não pôde recusar. |
| "Ele disse 'boa' para a ideia" | A aprovação cobre o que foi mostrado. Épico não escrito não está aprovado. |
