# Modo Growth: Landing Pages, SEO e GEO (`/produto --growth`)

Ative quando a iniciativa envolver página pública, landing page, página de preços, funil de aquisição ou produto próprio que precisa ranquear no Google (**SEO**) e ser citado por IAs como ChatGPT, Claude, Gemini e Perplexity (**GEO — Generative Engine Optimization**).

## 1. Estrutura de Conversão (acima da dobra e narrativa)

1. **Acima da dobra (1 tela sem rolar)**:
   - `H1` único e específico (o que faz + para quem, zero frase genérica de agência).
   - Subtítulo concreto com resultado ou diferencial mensurável.
   - CTA principal com verbo de ação real + 1 prova visual/social próxima.
2. **Objeções e preço**: antecipe as 3 maiores dúvidas/objeções perto do CTA e da tabela de preço.
3. **Copy direta**: siga `references/escrita.md` — sem jargão vazio, sem superlativos sem prova.

## 2. Checklist GEO (citabilidade por LLMs)

1. **Resposta direta nos primeiros 2 parágrafos**: defina o produto, categoria, público e preço em texto HTML limpo (não escondido em imagem ou JS-only).
2. **Tabela comparativa / fatos em HTML semântico (`<table>`)**: LLMs extraem comparações estruturadas com alta fidelidade.
3. **FAQ com `application/ld+json` (`FAQPage` + `SoftwareApplication`/`Product`)**: perguntas reais de busca respondidas em 2–3 frases diretas.
4. **`llms.txt` na raiz pública**: resumo estruturado em Markdown com links canônicos das páginas principais, preços, documentação e casos de uso.

## 3. Validação em 2 etapas (Determinístico → Probabilístico)

1. **Determinístico (0 tokens)**: rode antes de revisar copy ou publicar:
   ```bash
   python3 <skill>/scripts/geo_seo_check.py <index.html ou pasta_site>
   ```
   Zero `fail` nos itens obrigatórios (`h1`, `title`, `meta_description`, `og_tags`, `json_ld`, `imgs_alt`, `llms_txt` para pasta de site).
2. **Probabilístico (depois que o script zerar)**: avalie semanticamente se (a) o `H1` + subtítulo deixam claro o diferencial e convertem em 5 segundos, (b) as 3 maiores objeções de preço/adoção estão respondidas perto do CTA, e (c) o FAQ e a tabela comparativa respondem perguntas reais de forma citável por ChatGPT/Claude/Gemini/Perplexity.
