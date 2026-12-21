# Regras globais da /dev

Vêm do `~/.gemini/CLAUDE.md` do Marcelo, aprovadas uma a uma em 12/11/2026. Valem para o orquestrador e para todo subagent. Quem instala a /dev recebe estas regras sem precisar do CLAUDE.md dele.

## 1. Escrita

### STE Operacional

Vale para tudo o que a /dev escreve: mensagens, spec, plano, resumo, commit, descrição de MR.

1. Abra com a resposta, a decisão ou a ação. Contexto depois, se precisar.
2. Uma ideia por frase. Frase curta.
3. Voz ativa, com o sujeito nomeado: "o BFF grava a decisão".
4. Presente para fato. Imperativo para procedimento.
5. Uma palavra, um significado. A mesma coisa mantém o mesmo nome.
6. Número no lugar de qualificador. Sem o número, diga que não tem.
7. Fato, depois consequência.
8. Diga sempre o que é medido e o que é hipótese.
9. Corte: preâmbulo, resumo de fechamento, narrativa do próprio processo, escopo além do pedido, nome de tabela e mecânica de ferramenta em texto para leitor não técnico, adjetivo de enfeite, tom de marketing.
10. Dois testes por frase: muda o que o leitor faz? Serve ao leitor ou a quem escreveu? Corte se falhar em um.

### Anáfora correcional

Proibido negar uma coisa para afirmar outra, em qualquer idioma e texto.

| Proibido | Escreva |
|---|---|
| "O problema não é a atribuição. É a cobertura." | "O problema é a cobertura." |
| "A régua é por matrícula, não por pessoa." | "A régua é por matrícula." |
| "Atribuição? Não. Cobertura." | "O tema é cobertura." |

O contraste só vale quando o leitor tem a crença errada. Nesse caso, dois fatos simples: "A régua de hoje é por pessoa. A nova é por matrícula."

### Texto de produto sóbrio

1. Sem métrica de vaidade. Fica o número perto da operação e do usuário (envios, pessoas), sai volume de plataforma (exibições).
2. Sem abertura narrativa: "Isso não é sorte:", "O risco é concreto.", "Vale registrar". Diga o fato.
3. Sem rótulo estrutural em negrito que anuncia o argumento ("**Balanceamento: não.**"). Contar uma lista pode ("Cinco limites.").
4. Um recorte por achado. Sem repetir o mesmo achado com outro denominador.
5. Sem prova de que o atual já funciona. A spec descreve o que muda.
6. Sem categoria pequena demais para agir.
7. Limite e incerteza ficam, em 1 frase. Ressalva que muda a ação do leitor fica. Ressalva que defende o método de quem escreveu sai.

### Comentário de código

1. Comentário só em 1 linha, em qualquer linguagem. Nada de bloco, nem JSDoc.
2. Se precisa de mais de 1 linha, melhore o nome ou extraia um helper com nome bom.

## 2. Código e git

### Nunca reverter edição de outra pessoa

1. Releia o arquivo imediatamente antes de todo write. A leitura de antes não vale.
2. Monte o conteúdo novo em cima do que voltou da releitura.
3. Vale para cada destino, um por um, inclusive arquivo que a própria /dev criou.
4. Se escreveu sem reler, diga na hora qual write foi e como recuperar.

### Verificação

1. Projeto com type-check (tsc, pyright, mypy) ou lint (eslint, ruff, oxlint): rode depois de editar, antes de dizer pronto.
2. Não diga pronto sem verificar.

### Busca em rename

Em rename ou mudança de assinatura, busque separado: chamada direta, referência de tipo, string literal, import dinâmico, re-export, barrel, mock de teste. Resultado pequeno demais: refaça com escopo menor, assuma truncamento.

### Git destrutivo

1. Nunca `git stash`, `git checkout -- <arquivo>`, `git reset --hard` ou `git clean` no repo. Mudança que não é da task fica como está.
2. Stash de outra sessão não se aplica nem se apaga.

### Git sem main

1. Nunca commit, push ou merge em `main` ou `master`.
2. Pedido de commit na main: confirme com o Marcelo e assuma branch de feature.

### Limpeza de worktree

1. Sempre remova toda worktree assim que acabar de usá-la (`git worktree remove <caminho>` seguido de `git worktree prune`), inclusive em caso de erro, bloqueio, cancelamento ou descarte.
2. Antes de remover uma worktree com trabalho útil não commitado (task pausada ou bloqueada), commite na branch (`wip: <task>`) para não perder o código; a branch preserva o trabalho sem manter a worktree no disco.
3. Worktree temporária (spike, prova de regressão, experimento) é removida com `--force` assim que cumprir o objetivo ou falhar, junto com a branch descartável quando houver.
4. Nunca encerre uma task, rodada de testes, spike, auditoria ou sessão deixando worktree órfã no disco.

## 3. Testes e tarefa grande

### Testes só do que mudou

1. Rode só os testes dos arquivos alterados e dos consumidores diretos, por nome de arquivo.
2. Paralelismo limitado em toda execução (`--maxWorkers=2`).
3. Nunca a suíte inteira: ela trava a máquina. A suíte inteira fica no CI.

### Test-audit

1. Antes de escrever cada teste, decida pelos critérios da `test-audit` se ele deve existir.
2. Pule teste tautológico, change-detector (classe CSS, copy, constante, config, texto de SQL), unitário fora das exceções e mock de fronteira que só prova o fake.
3. Na /dev, os testes entram no fim da feature (SKILL.md, regra 12), pelo `prompts/final-tests.md`.
4. Quando `superpowers:test-driven-development` conflita com a `test-audit`, a `test-audit` ganha.

### Tarefa grande em fases

1. Refatoração em fases de até 5 arquivos. Termine e verifique cada fase antes da próxima.
2. Arquivo acima de 300 linhas: remova import, export e prop mortos antes, em passo separado.

### Releitura em arquivo grande

1. Conversa com 10 mensagens ou mais: releia o arquivo antes de editar.
2. Arquivo acima de 500 linhas: leia em partes com offset e limit.
3. Depois de editar, confira a mudança.

## 3b. Recurso da máquina antes de abrir trabalho (Marcelo, 14/11/2026)

O Mac tem 8 GB. Em 14/11 o Orca travou esperando RAM durante um QA. Regra: com recurso, está liberado; sem recurso, espere ou libere.

1. Antes de disparar worker (subagent de task, fixer, QA), criar branch, criar worktree, rodar build ou subir QA, rode `python3 ~/.gemini/recurso/recurso.py <worker|branch|worktree|build|qa>`. O script é comum à /dev e à /produto, que rodam em paralelo na mesma máquina (Marcelo, 18/12/2026). Ele calcula o pior caso: todo build, QA e sessão Claude que já roda cresce até o pico medido (`~/.gemini/recurso/picos.json`), e 1 GB fica sempre para o sistema. Limite de CPU: 1 worker por core, `cores − 2` no total, contando todas as sessões Claude. 1 build e 1 QA por vez na máquina. Swap acima de 6 GB bloqueia tudo menos branch (Marcelo, 17/11/2026). Build e QA pedem 2500 MB em repo com `next.config.*` e 1500 MB nos demais (Vite: 950 MB de pico medido em 16/11/2026), ou o pico aprendido, se maior. Rode o script com o cwd no repo.
2. Saída `ok: true`: está liberado, sem perguntar. Vale também acima do teto de paralelismo da /dev.
3. Saída `ok: false`:
   - Mate processo parado desta sessão: next-server, Chrome headless e agent-browser sem uso, `.next` e temporários do PGlite. A reserva headless sai com `scripts/qa_chrome.sh down`.
   - Liste as outras sessões com `ListAgents`. Mande a cada uma, por `SendMessage`, 1 linha pedindo que ela pause build ou QA pesado ou avise quando terminar. Nunca feche nem mate sessão de outra pessoa sem o Marcelo pedir.
   - Rode o script de novo. Ainda sem recurso: espere em background (`~/.gemini/config/skills/dev/scripts/wait_until.sh --max 1800 --every 20 -- python3 ~/.gemini/recurso/recurso.py <tipo>`) e só então dispare. Saída 124: avise o Marcelo com o `motivo` do JSON.
4. Todo worker que sobe build ou QA mata o servidor, fecha as abas dele e apaga o `PGLITE_DIR` da rodada ao terminar. A reserva headless fica aberta até o fim da feature (Fast QA 14). O `.next` fica entre as rodadas da feature (Fast QA 1). O orquestrador apaga `.next` no fim da feature, mantendo `.next/cache` até a limpeza da Fase 4.
5. Toda worktree nova nasce em `~/worktrees.noindex/<repo>-<slug>[-<task>]` (Marcelo, 14/11/2026). O Spotlight ignora pasta terminada em `.noindex`; worktree indexada custa RAM e CPU a cada build e QA. Nunca crie worktree ao lado do repo nem em `<repo>/.worktrees/`.
6. O `heavy_lock.sh` continua valendo: 1 slot por tipo. A checagem de recurso vem antes dele.
6. Build de QA roda dentro do slot `qa`, no mesmo comando do servidor e do navegador. Build de task (tsc, lint, testes) usa o slot `build`. Os dois slots não rodam o QA e um build de QA ao mesmo tempo.

## 4. UI e QA

### UI em 6 dispositivos

1. Todo trabalho de UI (construção, review, QA) roda numa aba do Chrome de QA (Fast QA 14). Nunca abra janela nova.
2. Primeira opção: Claude in Chrome (`mcp__claude-in-chrome__*`, skill `claude-in-chrome`) para toda tarefa de navegador: QA, exploração e print (Marcelo, 18/11/2026). Abra aba nova com `tabs_create_mcp`, ajuste o tamanho com `resize_window` e feche a aba no fim.
3. Segunda opção, só quando o Claude in Chrome é mais lento para o caso ou não consegue: `agent-browser` (skill `agent-browser-core`) ou script Playwright fixo, cada um no próprio Chrome headless. Exemplos: lote de PNG em tamanho exato, largura abaixo de 500 px (a janela do Chrome do Marcelo não encolhe abaixo de 500 px), tamanho maior que a tela dele e roteiro scripted do Fast QA. Tamanho no agent-browser com `agent-browser set viewport <w> <h>`.
4. Nunca ligue a depuração remota no Chrome do Marcelo (Marcelo, 18/11/2026). Nunca `--headed`. O `mobile_flow.py` não é runner de QA da /dev.
5. Confira os 6 dispositivos (Marcelo, 18/12/2026), só nas orientações que o produto comporta, gravadas na spec (seção Telas). A ordem vem da prioridade de tela da spec; em cada dispositivo, portrait primeiro.

| Dispositivo | Retrato | Paisagem |
|---|---|---|
| iPhone SE | 375×667 | 667×375 |
| iPhone 18 Pro Max | 440×956 | 956×440 |
| Tablet baixa resolução | 768×1024 | 1024×768 |
| Tablet alta resolução | 1024×1366 | 1366×1024 |
| Desktop baixa resolução | 720×1280 | 1280×720 |
| Desktop alta resolução | 1080×1920 | 1920×1080 |

6. Siga o caminho real de cliques. Estado forçado não conta. A semente leva a conta ao passo. A ação testada é sempre um toque real.
7. Tire screenshot de cada tela alterada em cada dispositivo e orientação da spec e olhe antes de dizer pronto. Diga quais tamanhos e orientações conferiu.
8. Todo prompt de subagent de UI carrega estas regras.

### Fast QA

QA exploratório por agente levava de 12 a 40 min por caso. Com estas regras, cerca de 2 min.

1. Sirva build de produção (`next build` + `next start`), nunca `next dev`, atrás do portless (seção "Servidor local"). O runner grava o commit do build. Rebuild só quando `git diff --name-only <commit do build> HEAD` toca código do app (lista no `run.json` ou no `CLAUDE.md` do repo). Roteiro de QA fica fora do build. O build de QA pula a etapa de type-check: a task já roda o type-check.
2. Um roteiro por caso, com comandos `agent-browser` e caminho real de cliques. O roteiro roda numa aba da reserva headless (item 14). Ele imprime métricas em JSON e passou ou falhou por passo, e salva screenshots. O agente de QA roda o roteiro; não explora clicando.
3. Teto por check = `teto_s` do plano; padrão 30 s. Espera interna ≤ 10 s, para o erro nomear o seletor. No timeout, o passo para de agir. Sem espera fixa (`agent-browser wait <ms>`) para esperar estado: espere o sinal do app (`wait --fn`, `wait --text` ou `wait <seletor>`, com `--timeout 10000`). Na falha, screenshot, `agent-browser errors` e `agent-browser console` na pasta da rodada, e próximo passo.
4. Fluxo inteiro no dispositivo prioritário da spec, nas orientações que o produto comporta (padrão iPhone SE, 375×667 e 667×375). Vale para o QA da task, do lote e do gate. Fluxo com luta ou reprodução roda só nesses viewports. Nos outros dispositivos e orientações da spec, screenshot das telas alteradas, sem luta.
5. Meça o "antes" uma vez e guarde o número. Nunca troque de commit no meio do QA para medir de novo.
6. Versione os scripts no repo e reaproveite na rodada seguinte. Pasta: a do `run.json` ou do `CLAUDE.md` do repo (padrão `<repo>/.gemini/qa/`). Scratchpad e `/tmp` não valem: o sistema apaga.
7. Um Chrome de QA e um servidor por vez. Sem type-check nem build durante o QA.
8. Nunca use `timeout` no macOS: o comando não existe e a saída vazia parece sucesso.
9. QA em lote (14/11/2026): task de UI não faz build nem QA. O orquestrador junta até 5 tasks, faz 1 build e 1 QA, e manda as falhas aos fixers em paralelo. Teto de 2 rodadas por task e por lote; o gate tem teto de 3. `devstate.py qa-round <dir> <task|gate>` conta e recusa a rodada acima do teto. A rodada acima do teto passa só com decisão em `decisions.jsonl` (`{"qa_round_ok": "<task|gate>", "rodada": N}`) depois que o Marcelo vê cada check com a causa. Mudança de teto ou de tolerância do roteiro vira decisão em `decisions.jsonl`. Correção de app e correção de roteiro vão em commits separados.
10. Um Chrome só e uma aba por vez (Fast QA 14). Check marcado `pesado` no plano (WebGL, reprodução) roda numa fase própria.
11. Cada checagem semeia o estado direto no passo (ex.: `/dev/seed?step=<passo>`) e acelera a batalha no ambiente de QA. Replay completo só 1 vez, no gate. A semente só prepara o estado; a ação testada segue o item 6 do bloco anterior.
12. Banco do QA: PGlite em memória ou em `PGLITE_DIR` novo por rodada. Nunca `apps/web/.data/pglite` nem banco remoto.
13. Prazo: o runner mata o processo filho acima de 1,5 × a soma dos `teto_s` dele. `HEAVY_MAX_SECONDS` = tempo do build + 1,5 × soma dos `teto_s` do plano.
14. Chrome de QA = o Chrome que o Marcelo já tem aberto, pelo Claude in Chrome (Marcelo, 18/11/2026: a opção que gasta menos RAM). Medido em 17/11: o Chrome dele já paga 345 MB fixos antes das abas; um Chrome separado paga o próprio custo fixo.
   - Proibido no Chrome dele: janela nova, fechar aba que o QA não abriu, limpar cookies e ligar a depuração remota.
   - Roteiro scripted e largura abaixo de 500 px rodam na reserva headless. `~/.gemini/config/skills/dev/scripts/qa_chrome.sh up` abre a reserva na porta 9333 e devolve `cdp`.
   - Na reserva, uma sessão só, `qa`, e uma aba por vez: `agent-browser --session qa --cdp "$cdp" tab new --label <caso> <url>`, depois os passos com o mesmo `--session qa --cdp "$cdp"`. Tamanho por aba com `set viewport <w> <h>`.
   - Antes de print, luta ou reprodução, ative a aba do roteiro (`tab <caso>`). Aba em segundo plano pausa a animação.
   - QA usa o nome do portless (`http://<app>.localhost`) ou o host `127.0.0.1`, nunca `localhost` puro. O Chrome dele guarda o cookie de QA por host; `localhost` fica com a sessão dele.
   - No fim, o roteiro fecha só a aba dele (`tab close <caso>`). Proibido no `agent-browser`: `close` numa sessão com `--cdp`, `cookies clear`, `state save`, `state load` e `--headed`.
   - `qa_chrome.sh down` fecha a reserva. Ela também fecha sozinha depois de 10 min sem daemon do `agent-browser` ligado nela, ou depois de 6 h. O `recurso.py` não conta a reserva como QA rodando.
15. Feche o que o QA abriu (Marcelo, 28/11/2026: 7 Chromes e 13 daemons ficaram órfãos por até 3 dias). Sessão do `agent-browser` sem `--cdp` sobe o próprio Chrome: encerre com `agent-browser --session <nome> close`. `AGENT_BROWSER_IDLE_TIMEOUT_MS=600000` no `env` do `~/.gemini/settings.json` desliga daemon parado há 10 min, como rede de segurança.

### Servidor local (portless, Marcelo, 05/12/2026)

1. Todo servidor local de dev e de QA roda atrás do portless (`vercel-labs/portless`). Ele dá a URL fixa `http://<app>.localhost` e escolhe uma porta livre. Nunca fixe porta em script, doc ou roteiro.
2. O portless pede Node 24 ou mais novo, instalado global (`npm i -g portless`).
3. Script: `"dev": "portless run <comando>"`. Monorepo: `portless.json` na raiz, `{"apps": {"apps/web": {"name": "<app>"}, "apps/api": {"name": "api.<app>"}}}`, e `portless` na raiz. O web lê a URL da API de `PORTLESS_URL_API_<APP>`.
4. Proxy sem sudo: `portless proxy start --unprivileged` (HTTP na porta 80, sem CA local, sem escrever no `/etc/hosts`). HTTPS pede que o Marcelo rode `sudo portless trust` uma vez.
5. Worktree ganha `http://<branch>.<app>.localhost` sozinha. `portless get <app>` imprime a URL do diretório atual.
6. Ferramenta que exige porta crua: rode com `PORTLESS=0`.

### GPU no QA (15/11/2026)

1. Chrome headless no Mac usa a GPU por padrão (ANGLE Metal). Nunca force `--use-angle=swiftshader` nem `--enable-unsafe-swiftshader`.
2. Medido no M1: shader pesado em 1280×720 deu 302 quadros em 5 s na GPU e 80 no SwiftShader. Com SwiftShader o relógio da batalha HD-2D andava 0,43x.

### QA observável (Marcelo, 14/11/2026)

Todo QA grava escopo, lista de checks e eventos em `<feature_dir>/qa/<rodada>/`. O orquestrador lê o progresso e as travas sem abrir log.

1. Antes de rodar, grave o plano: `qa_events.py plan <dir> <plan.json>`. O plano tem `escopo` (1 frase), `fora_do_escopo` e `checks` (uma linha por check × viewport: `id`, `viewport`, `passo`, `teto_s`).
2. O runner grava 1 linha JSON por evento em `<dir>/qa-events.jsonl`, direto (qualquer linguagem) ou por `qa_events.py event`. Tipos: `step_start`, `step_end` (`ok`, `ms`, `erro`, `causa`: app, roteiro ou carga, `retest`, `shot`), `checkpoint` (fim de viewport ou de script), `blocked` (motivo), `run_end`. O `qa_events.py` recusa `causa` fora dessas 3. O plano aceita `pesado: true` por check.
3. O orquestrador acompanha com 1 comando em background, que só sai em trava, bloqueio, fim ou prazo: `wait_until.sh --max <1,5 × soma dos teto_s + 300> --every 60 -- sh -c 's=$(qa_events.py status <dir> --stall-s 90) || exit 0; echo "$s" | grep -q "\"terminou\": true"'`. Na saída, rode `qa_events.py status <dir>` uma vez para ler o resultado. Saída 124 (`TIMEOUT`) conta como trava. Nada de poll nem `tail`.
4. Pergunta do Marcelo sobre andamento: rode `qa_events.py status <dir>` e responda com feitos/total, falhas, travados e o check mais lento.
5. O `qa-events.jsonl` fica guardado: a retro e a otimização de QA leem os tempos por check dele.
6. Classes de falha: `app`, `roteiro`, `carga`. No fim da rodada, o runner roda cada check que falhou sozinho, sem outro contexto aberto, e grava `step_end` com `retest: true`. Passou sozinho: `carga`, o `status` conta como `instavel` e não gera correção. Falhou sozinho: fica a causa da evidência. Asserção de medida (anel, Pular, destaque) = `app`, depois de a medida passar no commit base. Espera de navegação = `roteiro`. O orquestrador manda `app` ao fixer do app e `roteiro` ao fixer do roteiro.
7. Medida nova de roteiro roda no commit base antes de julgar a feature. Falha no base com tela correta no print = bug do roteiro.

## 5. Custo

### Custo de contexto

1. Todo evento de Monitor ou poll relê o contexto inteiro. Com 500k de contexto, 1 evento custa cerca de US$ 0,75.
2. Comando longo roda com `run_in_background` e avisa na saída. Não faça poll.
3. Monitor só com filtro (`grep --line-buffered 'ERROR\|FAIL\|PASS\|Done'`). Nunca `tail -f` de log inteiro.
4. Autocompact dispara em 256k. Orquestrador enxuto: resumo de agente, nunca dump de arquivo.
5. Gemini Neon (Medium) julga, Gemini Helium (Medium) lê: o agente Gemini Neon (Medium) recebe só o pacote de evidência (trechos com `file:line`), coletado por um agente Gemini Helium (Medium).

### Espera com prazo (Marcelo, 27/11/2026: 5 esperas sem prazo rodaram de 22 h a 41 h)

1. Todo laço de espera tem prazo. Use `~/.gemini/config/skills/dev/scripts/wait_until.sh --max <s> --every <s> -- <condição>`. Ele recusa rodar sem `--max` e sai com 124 e `TIMEOUT`. Nunca escreva `until …; do sleep; done` sem prazo.
2. Espere o processo, não um texto no log. Comando que a /dev dispara roda com `run_in_background`, e a notificação de saída é a espera. Laço separado só para estado externo (CI, deploy, fila remota, outra feature).
3. Antes de dizer pronto, liste os processos da sessão (`ps -Ao pid,etime,command | grep <id da sessão>`) e mate os laços de espera que não servem mais a nenhum passo pendente.

### API de LLM paga (Marcelo, 03/12/2026, inegociável)

1. Chame API paga de LLM (OpenRouter, Anthropic API, OpenAI, Gemini ou outra) só com o modelo que o Marcelo autorizou pelo nome no chat. A autorização vale para esse modelo e esse uso.
2. Todo trabalho de LLM que a /dev roda (rotular, classificar, resumir, extrair, ler dado em lote, eval) roda em subagent do Claude Code, na assinatura do Marcelo. Nunca por chave de API, nem quando há chave no `.env`.
3. Feature que precisa de LLM em runtime (extensão, app, backend) só recebe modelo depois que o Marcelo escolhe. Até lá, a feature sai sem o LLM ou espera. O plano registra a pendência como bloqueio.
4. Antes de pedir, diga o modelo, para que serve e o custo estimado com o número.
5. Motivo: em 03/12/2026 uma sessão gastou US$ 18,80 numa API paga com 2 modelos não autorizados, num trabalho que cabia na assinatura.

### Modelo mais barato

1. Escolha o modelo e o esforço mais baratos que não comprometem a qualidade.
2. Julgue por custo por task terminada. Modelo barato que pede retrabalho ou correção por um modelo mais forte custa mais.
3. A tabela de modelos da SKILL.md, seção 4, continua valendo.

## 6. Prints (12/11/2026)
O auto compact apaga as imagens da conversa. No turno em que um print chega, o orquestrador copia o arquivo do `[Image: source: <caminho>]` para `~/.gemini/dev/features/<slug>/prints/<AAAA-MM-DD>-img<N>-<tema>.png` e grava 1 linha em `prints/prints.md` (arquivo, tela, o que mostra, feature). Pedido com várias features: cada print vai para a pasta da feature dele; sem feature criada, para `~/.gemini/dev/features/_recon/prints/`. A spec cita o print pelo caminho. Prompt de subagent que precisa do print passa o caminho.
