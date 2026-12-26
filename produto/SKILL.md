---
name: produto
description: Use quando o usuário pedir para escopar ou documentar uma iniciativa de produto (épico, user stories, regras de negócio, storyboards e telas de alta fidelidade) a partir de um card do Notion, de um PRD ou de um pedido, sem desenvolver. Também para aplicar comentários do Artifact de telas de uma iniciativa entregue, e com /produto, /produto <pedido ou link>, /produto resume <slug>.
argument-hint: "[<pedido, link do Notion ou do Artifact> | resume <slug> [instrução]]"
model: opus
effort: medium
---

# /produto

O entregável é documentação de produto pronta para o dev, em cinco peças: épico, user stories, regras de negócio, telas (no Design Canvas Viewer 1:1) e plano de analytics (Tracking Plan). O trabalho termina na entrega dessas peças. Nada de plano de desenvolvimento, código ou lista de mudanças por repositório.

`<skill>` é a pasta desta skill. O Claude Code mostra o caminho em "Base directory for this skill" quando a skill carrega. Todo comando abaixo usa esse caminho.

## 0. Requisitos

| Requisito | Uso | Sem ele |
|---|---|---|
| Runtime com subagentes e shell (Claude Code, Gemini/AGY ou Codex) | todas as fases | a skill não roda |
| `python3` | canvas, Viewer 1:1 (`export_viewer.py`) e QA | a Fase 4 para |
| `node` | companion da Fase 2 | mockups saem em texto |
| Playwright para Python (`pip install playwright`, depois `playwright install chromium`) | screenshots e medidas da QA | QA sem screenshot; o limite entra na entrega |
| `portless` (Node 24, `npm i -g portless`) | servidor da QA em `http://produto-qa-<slug>.localhost` | `servir.py` devolve a URL com porta |
| Artifact tipo Design (Claude) | publicação extra opcional no Claude | opcional; o Viewer HTML 1:1 é o entregável padrão em todos os runtimes |
| Notion MCP | ler e publicar o card | entrada pelo pedido; o épico fica só no `epico.md` |
| `cloudflared` | mockups e Viewer 1:1 fora do PC | opcional |

## 1. Comandos

| Comando | Efeito |
|---|---|
| `/produto <pedido, link do Notion ou arquivo>` | Abre a iniciativa e roda as fases 1 a 6. |
| `/produto --growth <pedido>` | Mesmo fluxo acrescido de checklist SEO + GEO (`references/growth-geo-seo.md` + `scripts/geo_seo_check.py`). |
| `/produto <pedido 1> ; <pedido 2> ; ...` | Várias iniciativas em paralelo, 1 worker por iniciativa (seção 7). |
| `/produto <link do Artifact> [instrução]` | Lote pós-entrega da iniciativa dona do Artifact (seção 4, "Lote pós-entrega"). |
| `/produto` | Lista as iniciativas em `~/.claude/produto/`: fase, card, Artifact. |
| `/produto resume <slug> [instrução]` | Lê `estado.md` e continua da fase gravada. Com instrução, aplica a instrução primeiro. |

## 2. Workspace

Uma pasta por iniciativa, fora dos repos: `~/.claude/produto/<slug>/`.

| Caminho | Conteúdo |
|---|---|
| `estado.md` | fase, links, decisões do usuário com data, glossário, pendências |
| `epico.md` | o épico (cópia local do card) |
| `ui-real.md` | UI de hoje, coletada do código |
| `evidencias.md` | dados reais de analytics/PostHog e links de Session Replay coletados na Fase 1 (quando houver acesso) |
| `brief.md` | brief comum dos agentes de UI |
| `referencias/` | referências de UI coletadas (`referencias-ui.md` e `img/`) |
| `canvas/` | `fluxos.json` e `project/` (fonte do Artifact) |
| `qa/` | runtime, pasta servida e screenshots por rodada |
| `.superpowers/brainstorm/` | mockups do companion |
| `prints/` | prints do usuário, com `prints.md` (1 linha por print) |

Modelo do `estado.md`:

```
# <Iniciativa>
Fase: <1 a 6 | entregue | entregue · lote <n> em curso>
Card: <url do Notion> · Artifact: <url> · Repos: <lista>
Orientações: celular <retrato, paisagem>; tablet <...>; desktop <...>
Direção (Impeccable): Produto <...>; Caráter <...>; Mundo <...>; Momentos <...>; Assinatura <...>
## Decisões do usuário
- <dd/mm, fuso local>: <decisão>
## Glossário
- <Termo>: <definição>
## Companion
url, screen_dir, state_dir
## Rodadas de QA
- <lote>: <n de 2>; verificações: <pranchas>
## Pendências
## Pendências do dev
- <ponto só de implementação do builder check; não entra no épico>
```

## 3. Regras

1. `references/escrita.md` vale em todo texto e em toda mensagem ao usuário. Um `CLAUDE.md` do usuário vale junto e vence em conflito.
2. O épico termina na seção 8, "Analytics e medição". O que fica fora está em `references/epico.md` §3.
3. Nunca invoque `superpowers:writing-plans`, `/dev` nem skill de implementação. Depois da Fase 6, a iniciativa fica `entregue`.
4. Um nome por conceito. Antes de nomear papel, tela ou entidade, confira o glossário do `estado.md`. Origem diferente vira qualificador ("Professor cadastrado pelo coordenador").
5. Grave cada decisão do usuário no `estado.md` na mesma resposta em que ela chega. Decisão minha vai marcada "(Decisão minha.)" no épico.
6. Notion e Artifact: releia imediatamente antes de cada write. Se escrever sem reler, diga na hora e aponte o caminho de recuperação (no Notion, `...` → Histórico da página).
7. Só a sessão principal dispara agentes. Todo `Agent` leva `model` e `effort` da tabela da seção 6.
8. Print do usuário: copie para `prints/` no mesmo turno e grave 1 linha em `prints.md`.
9. Horário vindo de ferramenta (comentário do Artifact, Notion, git) está em UTC. Converta para o fuso local antes de gravar data. Exemplo: 01:36 UTC de 18/11 é 22:36 de 17/11 em Brasília.
10. Servidor de pasta e túnel só pelo `<skill>/scripts/servir.py`. Ele registra o processo e fecha sozinho: servidor em 4 h, túnel em 1 h. Venceu com o trabalho em curso: rode o mesmo comando de novo. Nunca rode `python -m http.server` nem `cloudflared` direto. Com os hooks do README no `settings.json`, a sessão abre com a faxina e o Bash recusa `http.server` e `cloudflared --url` soltos.
11. Iniciativa em app da nimbe: todo mockup e toda tela usam a UI real, os componentes reais (`@nimbe/ui`), os padrões reais do design system, o CSS do app e o menu e o rodapé que já existem. Primeiro, veja como o app monta a tela hoje. Passos em `references/brainstorm.md` §4, "Mockup no contexto da nimbe".

## 4. Fases

### Fase 1 — Abertura (antes da primeira pergunta)

1. Crie o workspace e o `estado.md`.
2. Leia o card com `notion-fetch` e as fontes que ele cita: PRDs, épicos anteriores, discovery. Card em branco: siga com o pedido. Card sem acesso: peça ao usuário para compartilhar ou colar o texto.
3. Os repos vêm do pedido ou do card. Se nenhum dos dois cita repo, pergunte quais são, em 1 linha, antes do passo 4. Clone raso na scratchpad (`git clone --depth 1`). O clone local pode estar velho.
4. Dispare `prompts/mapa-repos.md` (Haiku), um agente por grupo de repos, em paralelo. Espere os relatórios.
5. **Evidence-First Discovery (quando houver analytics/PostHog/Metabase conectado)**: puxe funil atual, taxas de atrito (`dismiss` × `edit` × conclusão) e links de Session Replay relevantes, gravando `<workspace>/evidencias.md` antes da primeira pergunta. Para explorar dados qualitativos em lote (ex.: dismiss/feedback), gere o HTML interativo com `python3 <skill>/scripts/qual_report.py <dados.jsonl|csv> ~/Downloads/<slug>-qualitativo.html`.

### Fase 2 — Brainstorm

Siga `references/brainstorm.md`. O passo seguinte é sempre a Fase 3.

### Fase 3 — Épico

1. Escreva `<workspace>/epico.md` por `references/epico.md`.
2. **Gate determinístico antes do LLM (0 tokens)**: rode `python3 <skill>/scripts/epico_audit.py <workspace>/epico.md` e corrija qualquer erro de estrutura, rastreabilidade (`US → RN → F#`) ou PII antes de disparar agentes.
3. **Gate probabilístico**: avise em 1 linha que revisores leem o épico e que pode voltar 1 vez com perguntas. Dispare em paralelo `prompts/builder-check.md` (Opus — focado em contradições, qualidade semântica da hipótese/guardrails e fallback de IA) e `prompts/persona-stress.md` (Opus — simula 3 personas adversárias percorrendo os fluxos para cortar fricção e jargão antes das telas).
3. Separe o retorno em 4 pilhas:
   - já respondido: a resposta entra no épico;
   - menor: decido e marco "(Decisão minha.)";
   - do usuário: muda regra e só ele responde;
   - só de implementação (formato de endpoint, deploy, cache): vai para `estado.md` › Pendências do dev e não entra no épico.
4. As perguntas do usuário vão numa mensagem só, a mais importante primeiro. Cada uma tem opções A, B, C, o que cada opção muda e a recomendada. É a única rodada.
5. Enquanto ele responde, comece a Fase 4. Resposta que muda tela: atualize o épico e o brief, e mande a mudança ao agente de UI dono do arquivo (por `SendMessage`, se ele ainda roda) ou inclua no prompt da rodada de QA e correção.
6. Com as respostas, atualize o épico e publique no card (`references/epico.md` §4).

### Fase 4 — Telas

Siga `references/telas.md`. O último fluxo é sempre o cenário de stress.

### Fase 5 — Conferência

Roda logo depois da última rodada de QA, sem esperar aprovação do usuário. Item que falha volta para a fase dele.

| Item | Como conferir |
|---|---|
| Fluxos do épico = páginas do Artifact | §7 do épico × `pages` do `canvas.json`, sem Capa e Componentes: a página `f<n>` tem o nome `<n> · <título do fluxo n>` |
| User stories completas | cada papel da tabela de visibilidade tem US; cada US tem critérios, RN citada e "Telas:" com F# que existe |
| Um nome por conceito | `grep` de cada sinônimo do glossário no épico e em `canvas/project/` |
| Dados fictícios iguais | nomes, iniciais e contagens iguais em todas as telas e legendas |
| Estados cobertos | cada linha de "Estados e mensagens" tem prancha no Canvas |
| Analytics planejados | §8 tem métricas de sucesso, Guardrail Metrics (trade-off) e Tracking Plan ligado aos fluxos `F#`, sem PII e no padrão do repo |
| Auditoria determinística | `epico_audit.py <workspace>/epico.md` e `ux_copy_lint.py <workspace>/canvas/project` com zero erros (0 tokens) |
| Épico sem implementação | nenhuma seção depois da 8 |
| Notion = local | releia o card e compare com o `epico.md` |
| Canvas válido e Viewer 1:1 | `canvas.py checar` com zero problemas e `export_viewer.py standalone` gerado sem erro |

### Fase 6 — Entrega

1. Mensagem final: link do card, do Viewer 1:1 (`~/Downloads/<slug>-telas.html`, com Modo Protótipo Clicável e Modo Apresentação) e do Artifact (se publicado); o que cada um tem, com números (US, RN, fluxos, pranchas, eventos de analytics); as decisões minhas para o usuário conferir; limites conhecidos, 1 linha cada. Opcional: grave vídeo demo com `python3 <skill>/scripts/record_demo.py --url <url> --out <workspace>/qa/demo` e salve componentes aprovados no Taste Vault (`python3 <skill>/scripts/taste_vault.py save ...`). Com `--growth`, anexe o score do `scripts/geo_seo_check.py`.
2. Feche o que ainda estiver aberto: `python3 <skill>/scripts/servir.py parar <slug>` (servidor e túnel) e o companion (`stop-server.sh`).
3. Memória do projeto: 1 arquivo da iniciativa com decisões, links e o caminho do workspace, mais a linha no `MEMORY.md`.
4. `python3 <skill>/scripts/servir.py entregar <workspace>`. O comando confere que nada da iniciativa está no ar e grava `Fase: entregue` no `estado.md`. Saiu com erro: feche o que ele listou e rode de novo. Nunca grave essa linha à mão.

### Lote pós-entrega (pedido de mudança ou comentários no Artifact)

1. `estado.md`: `Fase: entregue · lote <n> em curso`.
2. Comentários: leia `<workspace>/canvas/comments.json` (salvos pelo Viewer 1:1 via `servir.py`) ou threads coladas pelo usuário do botão "Copiar threads"; se houver Artifact do Claude no `estado.md`, leia também `ArtifactComments` com a `url`. Monte a tabela thread → decisão → onde muda (épico, card, prancha). Resposta do dono numa thread é decisão do usuário: grave com a data local (regra 9). Pergunta sem resposta vai ao usuário numa mensagem só, com opções A, B, C, como na Fase 3.
3. O Claude só responde e resolve thread enviada a ele ("Send to Claude" ou menção a @claude). Thread não enviada: avise no começo, em 1 linha, para o usuário enviar enquanto o lote roda.
4. Aplique no `epico.md`, no card e no Artifact, nessa ordem. Mudança numa RN: confira também as US que citam a RN e as pranchas dos estados que ela muda. Mudança que toca tela é um lote de QA (`references/telas.md` §7), com até 2 rodadas.
5. Fase 5 do lote: Canvas válido, Fluxos = páginas, Um nome por conceito, Notion = local, e Estados cobertos das telas mudadas.
6. Depois do publish, feche cada thread enviada ao Claude: responda em 1 ou 2 frases o que mudou e onde (F#, RN), depois resolva. Thread não enviada fica aberta e entra na mensagem final.
7. Mensagem final como Fase 6, passo 1, mais a tabela de threads (aplicada, respondida, aberta). Feche o que estiver aberto e grave a fase com `servir.py entregar` (Fase 6, passos 2 e 4).

## 5. Sinais de erro

| Pensamento | O que fazer |
|---|---|
| "Agora escrevo o plano de desenvolvimento" | Pare na Fase 6. O trabalho fecha em épico, US, RN e telas. |
| "O builder check trouxe pontos técnicos; abro uma seção para o builder" | Ponto que muda regra vira RN. O resto fica fora do épico. |
| "Escrevo 'mudanças por repositório' para ajudar o dev" | Fica fora. Fato de código entra só dentro de RN ou de abordagem. |
| "Chamo de 'professor convidado' para diferenciar" | Mesmo papel, mesmo nome. A origem vira qualificador. |
| "As user stories ficam para depois" | US é peça do entregável. O épico sem §6 não está pronto. |
| "Stress é extra" | O cenário de stress é o último fluxo, sempre. |
| "Mais uma rodada de QA resolve" | Teto de 2 por lote. Depois da 2ª, só verificação filtrada da prancha corrigida. A 3ª rodada precisa do usuário. |
| "Re-renderizo tudo para conferir 1 correção" | Render filtrado dos fluxos e componentes corrigidos. |
| "Ele disse 'ficou ótimo', então acabou" | Elogio no meio da Fase 4 não encerra a QA. Termine a rodada, rode a Fase 5 e entregue. |
| "Uso o card que li antes" | Releia imediatamente antes de cada write. |
| "Iniciais e nomes eu ajusto tela a tela" | Os dados fictícios moram numa tabela do brief. Corrija lá e nos componentes. |
| "Fechei o servidor, posso gravar `entregue`" | Quem grava é o `servir.py entregar`, depois de conferir os processos. |
| "A data do comentário é a data da decisão" | O horário da ferramenta é UTC. Converta antes de gravar. |
| "Apliquei os comentários; as threads se resolvem sozinhas" | Responda e resolva cada thread enviada ao Claude. Liste as abertas na entrega. |
| "Desenho a tela direto sem olhar referências" | Rode `/referencias-ui` antes de propor qualquer tela ou fluxo novo. |
| "Coloco um subtítulo/helper explicando como usar a tela" | Texto explicativo é sintoma de hierarquia fraca. Conserte o desenho e delete o texto (`references/principios-ui.md`). |
| "Coloco badge de 'Ativo' / 'Normal' em cada linha" | Badge é só para exceções. Dado normal vai em texto simples. |
| "Uma rodada de roast já basta" | O roast roda em pelo menos 2 passadas por lote para deletar lixo acumulado. |
| "Analytics fica para depois do lançamento" | Medição faz parte do entregável (§8). Sem Tracking Plan não dá para saber se a iniciativa funcionou. |

## 6. Modelos

A seção "Model routing" do `~/.claude/CLAUDE.md` vale sobre esta tabela e sobre todo modelo citado nesta skill. A tabela daqui vale só para o trabalho que aquela seção não cobre.

| Trabalho | Agente |
|---|---|
| Brainstorm (Fase 2) | a sessão principal, `opus`, `medium` (frontmatter) |
| Mapa dos repos, UI real | `haiku`, `medium` |
| Builder check | `opus`, `medium` |
| Agentes de UI, QA e correção (Fase 4) | `opus`, `medium` (usuário, 18/12/2026) |
| Roast subtrativo de UI (Fase 4) | `opus`, `medium` |
| Escalar UI depois de 1 falha | `opus`, `high` |

## 7. Várias iniciativas em paralelo

A sessão que recebe o pedido é o despachante. Ela não roda fase nenhuma.

1. Separe o pedido em iniciativas. Uma iniciativa por card, PRD ou pedido independente.
2. Rode `python3 ~/.claude/recurso/recurso.py worker`. O campo `livres` diz quantos workers cabem agora, no pior caso: todo build, QA e sessão Claude que já roda cresce até o pico medido, e 1 GB fica para o sistema (usuário, 18/12/2026). Limite de CPU: 1 worker por core, `cores − 2` no total, contando as sessões abertas. Swap acima de 6 GB zera as vagas.
3. Dispare `min(livres, iniciativas)` workers, 1 por iniciativa, com `delegate_task` (`model` `opus`, `effort` `medium`). O `task` de cada um é `/produto <pedido da iniciativa>`. O worker roda as fases 1 a 6 sozinho, no workspace da iniciativa, com os próprios subagentes.
4. O usuário responde os lotes de perguntas de cada worker na thread dele.
5. Iniciativa que não coube fica na fila. A cada worker que termina, rode `recurso.py worker` de novo e dispare a próxima. Sem vaga e sem worker rodando: diga ao usuário o `motivo` do JSON em 1 linha.
6. Ao usuário, 1 linha por worker: iniciativa e link da thread. No fim, a tabela iniciativa → card → Artifact → fase.
