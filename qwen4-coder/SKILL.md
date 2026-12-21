---
name: qwen4-coder
description: >
  Ativa, usa e desativa sob demanda o modelo local Qwen4-35B-A3B (via engine llama.cpp customizada
  em Vulkan + Zen 3) para delegar geracao de codigo, refatoracao, testes e analise local sem
  manter VRAM/RAM ocupadas. Acione quando o usuario pedir para usar o Qwen4, delegar codigo ao
  modelo local, rodar inferencia local de codigo ou economizar tokens em tarefas pesadas de codigo.
  NAO cobre code review multi-especialista (master-review) nem pipeline completo de feature (dev).
---

# qwen4-coder — Delegacao de codigo para o Qwen4 local sob demanda

Esta skill ensina o agente (Neon / Claude) a **subir o servidor local do Qwen4-35B-A3B apenas quando precisa**, delegar geracao/refatoracao de codigo para a API local OpenAI-compatible (`http://127.0.0.1:8084/v1`) e **desligar o servidor imediatamente ao terminar**, liberando 100% da VRAM (RX 6750 XT 12 GB) e RAM.

## Regras de ouro

1. **Nunca deixe o servidor rodando ocioso.** Todo fluxo termina com `stop`, inclusive em caso de erro, cancelamento ou bloqueio.
2. **Batch na mesma sessao.** Se houver varias subtarefas de codigo na mesma requisicao, ligue o servidor **uma vez**, execute todas as chamadas `ask` enquanto o modelo esta quente, e desligue **no final**.
3. **Para uma chamada isolada**, use `-AutoLifecycle` (liga -> responde -> desliga automaticamente).
4. **Voce continua sendo o arquiteto.** O Qwen4 gera/refatora trechos focados; voce valida o resultado, aplica nos arquivos e roda testes/lint.

## Comandos

Use sempre o wrapper `scripts/qwen4.ps1` (ele localiza automaticamente a engine instalada em `C:\llm\qwen4` ou o modulo `engines/qwen4-llama` no repo).

### 1. Checar status
```powershell
powershell -ExecutionPolicy Bypass -File scripts/qwen4.ps1 status
```

### 2. Ativar sob demanda (aguarda ficar saudavel)
```powershell
powershell -ExecutionPolicy Bypass -File scripts/qwen4.ps1 start -Wait
```
- O perfil de memoria e detectado automaticamente (`32gb` vs `48gb+` de RAM).
- Para forcar contexto ou perfil: `-Profile 32gb -CtxSize 32768`.

### 3. Delegar codigo ao Qwen4
**Modo rapido (padrao — geracao direta de codigo, testes, boilerplate, refatoracao clara):**
```powershell
powershell -ExecutionPolicy Bypass -File scripts/qwen4.ps1 ask `
  -Prompt "Implemente em TypeScript uma funcao parseCron(expr: string) com testes Vitest." `
  -Thinking off -MaxTokens 4096
```

**Modo raciocinio (algoritmos complexos, debugging dificil, arquitetura):**
```powershell
powershell -ExecutionPolicy Bypass -File scripts/qwen4.ps1 ask `
  -PromptFile C:\temp\prompt.txt `
  -Thinking on -Effort medium -MaxTokens 8192
```

**Chamada unica com liga/desliga automatico:**
```powershell
powershell -ExecutionPolicy Bypass -File scripts/qwen4.ps1 ask `
  -Prompt "Converta este schema JSON para Zod..." `
  -Thinking off -AutoLifecycle
```

### 4. Desativar obrigatoriamente ao terminar
```powershell
powershell -ExecutionPolicy Bypass -File scripts/qwen4.ps1 stop
```

## Boas praticas de prompt para o Qwen4-35B-A3B

- Passe **apenas o contexto necessario** (assinaturas, tipos, arquivo-alvo e restricoes) para manter o prefill rapido e caber folgado no contexto ativo.
- Peca saida objetiva (ex.: "Retorne apenas o bloco de codigo final sem explicacoes").
- Para prompts grandes (arquivos inteiros), grave o prompt em um arquivo temporario e passe `-PromptFile` em vez de escapar strings gigantes no PowerShell.

## Troubleshooting rapido

- **Engine nao instalada em `C:\llm\qwen4`:** rode `engines/qwen4-llama/scripts/build-engine.ps1 -InstallDeps` e `engines/qwen4-llama/scripts/download-model.ps1`.
- **OOM ou lentidao apos mudar RAM/VRAM:** rode `scripts/qwen4.ps1 bench` para recalibrar `-ncmoe` no `config.json`.
- **Logs do servidor:** `C:\llm\qwen4\runtime\server.log` e `C:\llm\qwen4\runtime\server.err.log`.
