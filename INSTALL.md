# Instalação do cunha-harness (Claude Code, Gemini / AGY e Codex)

Este guia foi escrito para que **uma IA (Claude, Gemini/AGY ou Codex)** ou um humano instale o `cunha-harness` em qualquer ambiente, rodando o wizard de seleção de modelos.

## Fluxo recomendado para IA instaladora

Quando o usuário pedir para instalar este repositório:

1. **Inspecione os runtimes e presets disponíveis** (sem alterar nada):
   ```bash
   ./install.sh --describe
   ```
2. **Rode o wizard de seleção de modelos com o usuário** (usando a ferramenta de perguntas da sua plataforma ou uma única mensagem curta):
   - Confirme o(s) runtime(s) de destino (`claude`, `gemini`, `codex` ou `all`).
   - Pergunte qual preset de modelos usar (ou deixe o usuário customizar `orchestrator`, `smart`, `balanced`, `fast` e `effort`).
3. **Execute a instalação** com a escolha do usuário:
   ```bash
   # Exemplo com preset:
   ./install.sh --target gemini --preset padrao

   # Exemplo com modelos customizados:
   ./install.sh --target gemini --models '{"orchestrator":"Gemini 3.8 Flash (High)","smart":"Gemini 3.8 Flash (High)","balanced":"Gemini 3.8 Flash (High)","fast":"Gemini 3.8 Flash (High)","effort":"high"}'

   # Exemplo instalando em todos os runtimes detectados:
   ./install.sh --target all --preset padrao
   ```
4. **Atualizações futuras**: após `git pull`, basta rodar:
   ```bash
   ./install.sh --sync
   ```

## Fluxo interativo no terminal (humano)

```bash
./install.sh --wizard
```

## O que o instalador faz

| Runtime | Diretório de config | Diretório de skills | Modo padrão |
|---|---|---|---|
| `claude` | `~/.claude` | `~/.claude/skills` | `symlink` (ou `render` se modelos customizados) |
| `gemini` | `~/.gemini/config` | `~/.gemini/config/skills` | `render` (traduz caminhos, `invoke_subagent` e modelos) |
| `codex` | `~/.codex` | `~/.agents/skills` | `render` (traduz caminhos, `spawn_agent` e modelos) |

- Nunca apaga skills existentes: move para `<config>/skills-backup/<data>/`.
- Instala o `recurso.py` compartilhado em `<config>/recurso/recurso.py`.
- Grava `<config>/harness-models.json` com o mapeamento escolhido (usado pelo `--sync`).
- Liga os hooks de anonimização `.githooks/` na clone local.
