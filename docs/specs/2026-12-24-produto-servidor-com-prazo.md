# /produto: servidor e túnel com prazo

## Problema

A `/produto` subiu um servidor local e um túnel público numa entrega. A iniciativa foi gravada como `entregue`. O servidor e o túnel ficaram no ar por 3 dias e 11 h, com a pasta das telas pública e sem senha.

Três causas: o fechamento dependia da memória do agente, nada registrava processo e porta, nada tinha prazo.

## Comportamento

`produto/scripts/servir.py` é o único caminho para servidor de pasta e túnel. O registro fica em `~/.local/state/produto-servir/` e vale para o Claude Code e para o Gemini.

| Comando | Resultado |
|---|---|
| `subir <pasta> --projeto <slug> [--tunel] [--nome <n>]` | Serve a pasta em `127.0.0.1`, porta livre, `no-store`. Imprime JSON com `url`, `url_publica` e `expira_em`. Repetir para a mesma pasta fecha o anterior. |
| `tunel --projeto <slug> --url <http://127.0.0.1:porta>` | Abre só o túnel para um servidor que já existe (companion). |
| `listar` | JSON com o que está no ar. |
| `parar <slug>` | Fecha servidor e túnel do projeto. Sai com 0 só quando os processos morreram. |
| `conferir <workspace>` | Sai com 0 se nada da iniciativa está no ar. Sai com 1 e lista o que falta fechar. |
| `entregar <workspace>` | Roda a conferência. Limpo: grava `Fase: entregue` no `estado.md`. Com algo no ar: sai com 1 e não toca no arquivo. |
| `faxina` | Fecha o registrado que venceu ou ficou órfão. Sobre o não registrado, só avisa. |
| `trava` | Hook `PreToolUse` do Claude Code: recusa `python -m http.server` e `cloudflared` com `--url`, e indica o script. |

Prazo: 4 h para o servidor, 1 h para o túnel. `--horas` só reduz.

A conferência olha quatro fontes: o registro, o companion, processo que escuta porta e tem o workspace como pasta de trabalho ou no comando, e túnel que aponta para uma dessas portas.

## Falhas e resposta

| Falha | Resposta |
|---|---|
| O túnel ignora o pedido de encerramento | Encerramento forçado depois de 5 s; 8 s quando o vigia já morreu |
| O vigia morre e o túnel sobra | Um segundo processo, a sentinela, nota em até 2 s e fecha o túnel |
| O vigia trava e passa do prazo | A `faxina` encerra à força |
| A pasta pedida é a home, uma pasta acima dela ou não existe | Recusa; nada sobe |
| O endereço pedido é uma pasta sem `index.html` | 404, sem lista de arquivos |
| O sistema reusa o PID do registro | O processo só é encerrado se a linha de comando traz o id do registro |
| O túnel não devolve URL em 40 s | Nada fica no ar; sai com 1 e o motivo |
| `lsof` ou `ps` falha | A conferência sai com 1: sem prova, não há entrega |
| Comando que só cita o texto (`grep`, mensagem de commit, heredoc) | A `trava` deixa passar |
| Comando que a `trava` não consegue ler | Passa. A faxina e a conferência cobrem |

## Limites

- O Gemini tem o script e a conferência. A faxina e a trava automáticas são hooks do Claude Code.
- O `tunel` publica qualquer porta local que o agente passar. O script não confere de quem é a porta.
- A URL do túnel continua sem senha durante a 1 h de prazo.
