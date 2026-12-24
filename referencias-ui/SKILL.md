---
name: referencias-ui
description: Busca referências reais de UI na internet (apps grandes, Mobbin, Screenlane, Refero, concorrentes e busca de imagens) antes de desenhar qualquer tela ou fluxo novo. Use obrigatoriamente antes de propor layout, componente ou fluxo novo no /produto ou em qualquer tarefa de UI, e com /referencias-ui <tela ou fluxo>.
argument-hint: "<tela ou fluxo> [--plataforma mobile|web|ambos] [--apps App1,App2] [--out <pasta>]"
---

# /referencias-ui

Antes de desenhar qualquer tela ou fluxo novo, busque referências reais de produtos grandes e consolidados. Nunca desenhe do zero sem olhar como líderes de mercado resolvem o mesmo job.

`<skill>` é a pasta desta skill (`~/.claude/skills/referencias-ui` no Claude; `~/.gemini/config/skills/referencias-ui` no agy).

## Quando rodar

Obrigatório toda vez que:
- uma nova tela for proposta ou desenhada (Fase 2 e Fase 4 da `/produto`);
- um novo fluxo (onboarding, cadastro, lista, detalhe, checkout, configurações, estado vazio, erro) for desenhado;
- uma tela existente sofrer redesenho estrutural.

## Processo

### 1. Definir as referências-alvo

Escolha de 3 a 5 produtos grandes que resolvem o mesmo padrão de interação (mesmo de outro setor) + 1 ou 2 concorrentes diretos quando houver.

Exemplos por padrão:
- Lista, filtro e busca: Linear, Airbnb, Notion, Spotify, Uber
- Cadastro, formulário e onboarding: Stripe, Duolingo, Wise, Nubank, Clerk
- Checkout e cobrança: Stripe, Shopify, Mercado Livre, Nubank, Apple
- Detalhe, perfil e configurações: Linear, GitHub, Figma, Slack, Notion
- Dashboard e métricas: Stripe, Vercel, PostHog, Plaid, Apple Health
- Conteúdo e aprendizado: Duolingo, Coursera, MasterClass, Spotify, YouTube

### 2. Rodar o script de busca

```bash
python3 <skill>/scripts/buscar_referencias.py "<tela ou fluxo>" \
  --plataforma mobile|web|ambos \
  --apps "App1,App2,App3" \
  --out <workspace>/referencias
```

O script:
1. Busca imagens reais gratuitas (sem API paga, sem login, sem CAPTCHA) via busca de imagens para o padrão + cada app grande + galerias públicas (Mobbin, Screenlane, Refero).
2. Baixa até `--max` (padrão 8) imagens válidas em `<out>/img/` (filtrando arquivos quebrados ou ícones minúsculos).
3. Gera `<out>/referencias-ui.md` com:
   - links diretos de busca (Mobbin, Screenlane, Refero, Google Imagens) para consulta manual;
   - lista das imagens baixadas com fonte e título;
   - ficha de análise estruturada para preencher depois de olhar as imagens.

Se alguma fonte bloquear ou falhar, o script segue com as demais e registra o aviso. Nunca tente contornar CAPTCHA ou login.

### 3. Complementar com busca web (quando precisar)

Se o script trouxer poucas imagens úteis para um concorrente específico, rode 1 ou 2 buscas web (`WebSearch` no Claude / `search_web` no agy) mirando páginas públicas de produto, docs oficiais ou galerias gratuitas (`mobbin`, `screenlane`, `refero`, páginas de produto dos concorrentes).

### 4. Abrir as imagens e extrair lições concretas

Abra cada imagem baixada em `<out>/img/` com a ferramenta `Read`. Depois complete a seção **Análise das referências** em `<out>/referencias-ui.md`, respondendo objetivamente:

1. **Hierarquia e primeiro olhar**: o que o olho vê em 1 segundo? Onde está a ação principal?
2. **Quanto texto usam**: quantas palavras por tela/card? O que eles **não** explicam com texto porque o layout já resolve?
3. **Uso de badges**: onde usam badge (só exceções) e onde preferem texto simples?
4. **Mídia e imagens**: como reservam espaço e enquadram imagens/avatares sem quebrar o grid?
5. **O que adotar** (3 a 5 decisões concretas) e **o que evitar** (2 a 3 armadilhas vistas nas referências).

## Saída esperada

- `<out>/referencias-ui.md` preenchido com a análise real das imagens abertas.
- `<out>/img/*.png|jpg|webp` com as referências baixadas.
- Na `/produto`, as decisões de "O que adotar" entram no `brief.md` e orientam as propostas da Fase 2.
