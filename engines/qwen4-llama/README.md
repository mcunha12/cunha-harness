# qwen4-llama — Engine local otimizada para Qwen4-35B-A3B

Módulo de engine `llama.cpp` compilado sob medida para rodar **Qwen4-35B-A3B (`UD-IQ4_XS`)** localmente com ativação/desativação sob demanda (zero consumo de VRAM/RAM quando ocioso).

## Hardware alvo calibrado

| Componente | Especificação | Otimização aplicada |
|---|---|---|
| **CPU** | AMD Ryzen 7 5700X (8C/16T, Zen 3) | `-O3 -march=znver3 -mtune=znver3 -Wa,-muse-unaligned-vector-move`, OpenMP, `-t 8 -tb 8` (cores físicos) |
| **GPU** | AMD Radeon RX 6750 XT (12 GB GDDR6, RDNA 2) | `-DGGML_VULKAN=ON` (Vulkan 1.4 + `shaderc` JIT), `-ngl 999`, `-fa on`, KV cache `q8_0` |
| **RAM** | 32 GB DDR4 (auto-ajusta para `48gb` se >= 44 GB) | Engram de 10.73 GB fora da VRAM (`-ot per_layer_token_embd=CPU`) + `-ncmoe 24` |
| **Disco** | SATA SSD (`C:`) | Modelo + engram em `C:\llm\qwen4\models` (somente leitura via `mmap`) |

> **Dica de BIOS (ganho grátis):** se os pentes DDR4 estiverem rodando em 2400 MT/s (padrão JEDEC), ativar **XMP/DOCP para 3200 MT/s** dá +33% de largura de banda de RAM, acelerando diretamente as 24 camadas MoE que rodam na CPU.

## Benchmarks reais (RX 6750 XT 12 GB + Ryzen 7 5700X + 32 GB DDR4 @ 2400 MT/s)

Modelo: `unsloth/Qwen4-35B-A3B-GGUF` (`UD-IQ4_XS`: 19.11 GB main + 10.73 GB engram), contexto `32768`, FlashAttention `on`, KV `q8_0`, MTP speculative decoding (`--spec-type draft-mtp --spec-draft-n-max 3`):

| Configuração | Prompt (t/s) | Geração (t/s) | Observação |
|---|---:|---:|---|
| `-fit on` (padrão) | 3.9 | 10.3 | Subutiliza a VRAM / divide camadas inteiras |
| `-ncmoe 20` | 13.0 | 16.8 | Leve spillover de VRAM para RAM compartilhada |
| `-ncmoe 22` | 19.4 | 22.6 | Rápido em prefill, VRAM no limite |
| **`-ncmoe 24` (padrão)** | **17.2** | **23.1** | **Melhor velocidade de geração + folga segura de VRAM** |
| `-ncmoe 26` | 17.6 | 21.2 | Menos experts na GPU |

## Instalação do zero (Windows)

```powershell
# 1. Instala CMake, Ninja, WinLibs GCC, Vulkan SDK e aria2 + compila llama.cpp para Zen 3 + Vulkan
powershell -ExecutionPolicy Bypass -File engines/qwen4-llama/scripts/build-engine.ps1 -InstallDeps

# 2. Baixa o Qwen4-35B-A3B UD-IQ4_XS (29.84 GB total) com 16 conexões paralelas e resume
powershell -ExecutionPolicy Bypass -File engines/qwen4-llama/scripts/download-model.ps1 -Quant UD-IQ4_XS
```

## Uso sob demanda (`qwen4-ctl.ps1`)

```powershell
# Subir servidor e aguardar ficar pronto (auto-detecta perfil 32gb vs 48gb+)
powershell -ExecutionPolicy Bypass -File C:\llm\qwen4\scripts\qwen4-ctl.ps1 start -Wait

# Consultar status
powershell -ExecutionPolicy Bypass -File C:\llm\qwen4\scripts\qwen4-ctl.ps1 status

# Gerar código (modo rápido sem thinking)
powershell -ExecutionPolicy Bypass -File C:\llm\qwen4\scripts\qwen4-ctl.ps1 ask `
  -Prompt "Implemente um LRU cache em TypeScript." -Thinking off

# Chamada única com start/stop automático
powershell -ExecutionPolicy Bypass -File C:\llm\qwen4\scripts\qwen4-ctl.ps1 ask `
  -Prompt "Escreva testes unitários para..." -AutoLifecycle

# Desligar e liberar 100% da VRAM e RAM
powershell -ExecutionPolicy Bypass -File C:\llm\qwen4\scripts\qwen4-ctl.ps1 stop
```

## Integração com agentes

A skill [`qwen4-coder`](../../qwen4-coder/SKILL.md) ensina o agente (Neon / Claude) a ativar, delegar geração de código e desativar esta engine automaticamente sob demanda.
