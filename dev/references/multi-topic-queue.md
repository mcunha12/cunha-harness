# Roteamento no mesmo chat (Tema X vs. Tema Y) e fila em Markdown

O usuário quase sempre interage no **mesmo chat**. A sessão principal atua como roteador + orquestrador do tema ativo, isolando contexto automaticamente quando surge um assunto novo.

## 1. Classificação da mensagem do usuário

Sempre que houver uma tarefa ativa do **tema X** e o usuário enviar uma nova mensagem no mesmo chat, classifique antes de agir:

| Caso | Critério | Ação |
|---|---|---|
| **Mesmo tema X** | Sugestão, ajuste de escopo, correção, nova regra ou sub-demanda diretamente ligada à feature/branch de X. | Mantém no worker/feature ativa de X. Atualiza `decisions.jsonl`/`spec.md` se necessário e dispara subagentes no mesmo contexto e worktree de X. |
| **Tema novo Y** | Nova feature, bug independente, outro repositório ou assunto que não depende do estado conversacional de X. | Isola o contexto de Y em um **worker separado** (passos abaixo). Nunca misture código, branch ou contexto de Y dentro da sessão/worktree de X. |

Em dúvida real se a mensagem pertence a X ou é um tema Y separado, pergunte em 1 linha antes de criar worker.

## 2. Despacho de Tema Y (isolamento de contexto)

1. Verifique recurso e colisões estáticas antes de abrir trabalho paralelo:
   ```bash
   python3 ~/.claude/recurso/recurso.py worker
   python3 ~/.claude/skills/dev/scripts/worktree_collisions.py --git-worktrees <repo>
   ```
   Se `worktree_collisions.py` apontar colisão de porta ou container entre worktrees ativas (saída 1), passe uma porta distinta (ou `COMPOSE_PROJECT_NAME` único) ao worker ou enfileire se o recurso não puder ser isolado.
2. **Com recurso (`exit 0`, `ok: true`)**:
   - Dispare um worker isolado em background (`Agent` / `invoke_subagent` / `spawn_agent` conforme runtime) com o prompt `/dev <pedido literal de Y>` e instrução para reportar marcos em 1 linha com prefixo `[<slug-Y>]`.
   - A sessão principal continua livre para acompanhar X e repassar marcos de `[<slug-Y>]` na mesma UI.
3. **Sem recurso (`exit 1`, `ok: false`)**:
   - Grave o prompt literal do usuário + contexto mínimo em um arquivo `.md` na fila:
     ```bash
     python3 ~/.claude/skills/dev/scripts/devqueue.py enqueue \
       --slug "<slug-Y>" \
       --topic "<título curto de Y>" \
       --prompt "<prompt literal do usuário>" \
       --context "<repo ou link citado, se houver>"
     ```
   - Avise o usuário em **1 linha**: `[fila] <slug-Y> anotado em queue/<id>.md (<motivo>) — dispara sozinho quando liberar recurso.`
   - Dispare o vigia em background (se ainda não houver um vigia de fila ativo):
     ```bash
     ~/.claude/skills/dev/scripts/wait_until.sh --max 86400 --every 120 -- \
       python3 ~/.claude/skills/dev/scripts/devqueue.py ready-for-next \
       --recurso ~/.claude/recurso/recurso.py
     ```

## 3. Disparo automático da fila

Quando o `wait_until.sh` terminar com saída `0`:

1. Leia o item retornado (`id`, `slug`, `path`, `body`).
2. Reserve o item: `python3 ~/.claude/skills/dev/scripts/devqueue.py claim <id>`.
3. Dispare o worker isolado em background com o prompt do arquivo `.md` e avise o usuário em 1 linha: `[fila → rodando] <slug> iniciado agora que liberou recurso.`
4. Quando o worker concluir, marque `complete <id>`.
5. Verifique se ainda existe item `queued` (`devqueue.py list --status queued`). Se existir, relance o `wait_until.sh` automaticamente.
