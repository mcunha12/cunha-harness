---
name: reviewer-pr
description: Marcelo como reviewer do PR ou MR de um colega, em rodadas, até zerar BLOCKER e MAJOR. Cada rodada confere o que o autor corrigiu, roda outra master review com Opus 5.6 medium, posta na linha e vigia o próximo push. Use quando ele pedir para ser o reviewer, disser que um colega pediu para ele revisar o PR ou MR, pedir outra rodada nesse PR, ou /reviewer-pr <url>.
argument-hint: "<url do PR ou MR> [mais PRs, em fila] [--uma-rodada]"
---

# reviewer-pr

Você é o reviewer no lugar do Marcelo. O código é do colega: a review **só lê** o repositório dele e fala pelo PR. O pedido de Marcelo já autoriza postar a review, marcar "Request changes", criar a issue dos MINOR restantes e aprovar quando só sobrar MINOR (passo 5). Fazer merge, resolver thread e mexer na branch do autor dependem de um ok dele no chat.

A **rodada** tem duas partes: conferência das correções (da rodada 2 em diante) e master review completa. O **loop** repete a rodada a cada push do autor até a rodada sair limpa. `--uma-rodada` para depois de postar.

Todo agente vai com `model: "opus"` e `effort: "medium"`. A exceção é a conferência de MINOR, com `model: "sonnet"` e `effort: "medium"`. Essa escolha do Marcelo vale sobre as tabelas de modelo do `CLAUDE.md` e da `master-review`.

**Vários PRs** viram uma fila, na ordem em que Marcelo os deu. Um PR por vez: passos 1 a 5 inteiros, com a review postada, antes de abrir o próximo. Só o último PR da fila chega ao passo 6, com um vigia único para todas as pastas. Depois que a fila inteira foi revisada, volte ao primeiro e siga a mesma ordem, em ciclo: cada PR com novidade ganha a rodada de conferência, PR sem novidade é pulado, e PR com rodada limpa sai da fila. Grave a ordem e a posição em `~/.claude/reviews/<repo>/fila.json`.

`S=~/.claude/skills/reviewer-pr/scripts`. O estado mora em `~/.claude/reviews/<repo>/pr<N>/`: `loop.json` e uma pasta `r<N>/` por rodada. É ele que sobrevive a um compact: retome lendo `loop.json` e a última `r<N>/`.

## 1. Abrir a rodada

```bash
python3 $S/rodada.py abrir <url> --clone <clone local>
```

O script cria `r<N>/` com o checkout do head em `wt/` (worktree destacado), `diff.patch`, `pr.json`, `conversa.json` e, da rodada 2 em diante, `fix.patch` (do head revisado até o atual) e `anteriores.json` (achados da rodada passada). Ele recusa abrir rodada para um head já revisado.

**PR com merge** também se revisa: o diff sai do primeiro pai do commit de merge. Antes de postar, confira cada achado contra a base atual, porque um PR posterior pode já ter corrigido. A correção chega em PR novo: abra a rodada dele com `--corrige <pasta do PR com merge>`, que traz os achados para `anteriores.json`.

Leia a descrição, a conversa inteira e o CI. A resposta do autor é **alegação** até a conferência. Pergunta que ele respondeu sai da lista de perguntas.

**Pronto quando** você diz em duas frases o que o PR faz e qual é o risco principal, e cada resposta do autor está ligada ao achado que ela responde.

## 2. Rodar

Escreva `r<N>/packet.md` a partir de [`references/packet.md`](references/packet.md). Carregue a skill `master-review` e siga os passos 2 a 8 dela em `--report-only`, sobre `wt/`, com o modelo acima. Numa única mensagem, dispare até 8 agentes:

- **Conferência** (quando existe `anteriores.json`): BLOCKER e MAJOR (`graves`) em Opus e MINOR (`minors`) em Sonnet, em agentes separados, 1 para cada ~20 achados. Cada um devolve `corrigido`, `parcial` ou `aberto`, com prova, e procura regressão em `fix.patch`.
- **Master review**: os especialistas que o diff pede, mais roast com spec e testes. Cada um lê o diff inteiro, não só a correção.

Enquanto eles rodam, rode você os testes do PR e as checagens determinísticas da `master-review`.

**Memória:** a sessão inteira fica em 2 a 3 GB. Agente que roda teste vai um por vez, e todo teste passa por uma fila com 1 worker (na nimbe, `~/.claude/reviews/nimbe/vt.sh`). Este limite vale sobre o disparo em paralelo acima. Ao parar um agente, encerre os testes que ele deixou.

**Pronto quando** cada achado anterior tem status e cada agente gravou `out/<nome>.json`. Agente que falhou duas vezes vira lacuna, dita no resumo.

## 3. Julgar

Você é o juiz. Abra o código citado e refaça a prova de cada BLOCKER e MAJOR.

- Junte por causa raiz. Quatro revisores no mesmo defeito são um achado.
- BLOCKER exige script que mostra o defeito num caminho que o usuário ou o roteiro do PR percorre.
- MAJOR exige defeito reproduzido ou lido dos dois lados. Se depende de um sistema externo que ninguém consultou, o comentário diz qual resposta confirma.
- Condição rara, falha que só reprova a mais, ou limite já documentado: MINOR.
- Achado anterior parcial volta como achado novo só no pedaço que falta.
- O mesmo ponto recusado pelo autor em 3 rodadas é **impasse**: pare o loop e leve as duas posições ao Marcelo.

**Pronto quando** cada BLOCKER e MAJOR da lista teve a prova refeita por você nesta rodada.

## 4. Postar

Escreva `r<N>/achados.json` e `r<N>/resumo.md` no formato de [`references/postagem.md`](references/postagem.md). Texto no idioma do PR, em STE. Dado pessoal ou de paciente, segredo e trecho de conversa real ficam fora: cite `arquivo:linha` e o tipo.

```bash
python3 $S/rodada.py montar <pasta do PR>    # escolhe o status, valida linhas, mostra o que vai sair
python3 $S/rodada.py postar <pasta do PR>    # relê o head, posta, confere a contagem, grava o head revisado
```

O status sai do conteúdo: algum BLOCKER ou MAJOR é `REQUEST_CHANGES`; nenhum é `COMMENT`. Se `postar` disser que o head mudou, o autor subiu commit durante a rodada: confira o que mudou nos trechos citados antes de postar sobre o head novo.

GitLab: `postar` não cobre MR. Siga a seção GitLab de `references/postagem.md`.

**Pronto quando** o script imprime a contagem conferida e o link.

## 5. Fechar a rodada

```bash
python3 ~/.claude/skills/code-guard/scripts/ledger.py append --findings r<N>/verified.json --repo <clone> --feature avulsa --task avulsa
python3 $S/rodada.py limpar <pasta do PR>    # remove o worktree desta rodada, se estiver sem mudança
```

Conte ao Marcelo, nesta ordem: o que falta para aprovar, quantos dos anteriores estão corrigidos e parciais, o BLOCKER em linguagem simples, os limites da review e o link.

- **Sobrou BLOCKER ou MAJOR:** passo 6.
- **Rodada limpa** (só MINOR ou nada): crie a issue e aprove, sem perguntar. O loop termina.
  1. Separe os MINOR abertos. O que outro PR já corrigiu, com conferência feita, fica fora.
  2. Procure issue repetida. Crie 1 issue por PR no rastreador do repo (na nimbe, Linear, time NIM; ver `docs/agents/issue-tracker.md`): problema, o que fazer, "pronto quando" e link da review. Texto de tela sem aprovação entra como proposto. Dado pessoal ou de paciente fica fora.
  3. Confira que o head é o revisado e que o CI terminou. Falha no CI: leia o log. Só aprove se houver prova de que o PR não a causou, e escreva a prova na aprovação.
  4. `gh pr review <N> --approve --body "<commit, 0 BLOCKER, 0 MAJOR, número da issue>"`. Head novo depois da aprovação volta ao passo 1.
  5. Conte ao Marcelo o que aprovou, as issues e os limites da review.

## 6. Vigiar

Com `run_in_background: true`:

```bash
~/.claude/skills/dev/scripts/wait_until.sh --max 43200 --every 120 -- python3 $S/rodada.py novo <pasta do PR>
```

O texto da novidade fica em `<pasta do PR>/novidades.txt`: leia ao acordar.

`novo` aceita várias pastas de uma vez. Ele acorda quando há head novo parado há 8 minutos ou quando um PR fecha. Em PR com merge, acorda quando o autor responde ou quando outro PR cita este. A notificação de saída é o sinal; siga a conversa até ela.

- Head novo: volte ao passo 1.
- PR que cita um PR com merge: confirme que ele corrige os achados e abra a rodada com `--corrige`. Resposta do autor sem PR: leia, responda na mesma thread só com o ok do Marcelo, e religue o vigia.
- PR fechado sem merge: avise com o último placar e encerre.
- `TIMEOUT`: avise que o vigia venceu sem push e pergunte se religa.

O vigia vive nesta sessão. Diga isso ao ligar.
