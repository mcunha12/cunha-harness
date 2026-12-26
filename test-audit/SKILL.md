---
name: test-audit
description: Política agressiva de testes para desenvolvimento 100% agêntico. Poucos testes, apenas de alto sinal; padrão é NÃO escrever teste salvo risco real que compilador/linter/review não pegam. Use ao decidir se uma mudança precisa de teste (Mode A), no conference gate antes de MR/PR (Mode B) e para podar suítes inchadas (Mode C). Em português: "audita a suíte de testes", "precisa de teste?", "conference gate antes do MR", "esse teste vale a pena?".
---

# Test Audit (100% Agentic)

Código é barato e reescrito por agentes o tempo todo. **Cada teste é imposto permanente**: custa tokens de leitura, tempo de CI e falso-positivo em refactors.

**Padrão = ZERO testes.** Um teste só entra (ou sobrevive) se impedir um bug caro que TypeScript/tipos, linter, schema e code review não pegam sozinhos.

Quando `superpowers:test-driven-development` conflitar com esta skill, esta skill vence.

## As 6 regras invioláveis

1. **Orçamento rígido: 0 a 5 testes por feature.** Acima de 5 exige justificativa de risco distinto por teste. **0 testes** é o veredito correto para copy, layout/CSS, glue code trivial, CRUD simples sem regra nova ou comportamento já coberto por fluxo existente.
2. **Só 4 motivos justificam um teste:**
   - **Dinheiro, acesso ou dado irreversível**: cobrança, cálculo financeiro, authZ / isolamento de tenant, escrita destrutiva ou migration de dados.
   - **Fluxo crítico na fronteira real**: 1 happy path + 1–2 falhas caras integrando a fronteira de verdade (HTTP, banco, fila ou navegador real).
   - **Lógica pura não-trivial**: parser, cálculo, fuso/data ou máquina de estados — apenas nos casos de borda reais.
   - **Bug real de produção ou fronteira externa (Learning Test)**: 1 teste que reproduz a causa real ou prova o contrato de um SDK/API de terceiros de comportamento duvidoso.
3. **Proibido mockar a fronteira que o teste diz testar.** Teste de "integração" que mocka DB, HTTP ou todos os serviços vira lixo descartável.
4. **Dado real anonimizado só onde importa**: obrigatório para bug de produção, parser ou query sobre dado legado/sujo (sempre read-only, nunca escreve em produção). Para fluxo novo sem dado em prod, use fixture mínima realista. **Zero PII crua** (nome real, CPF, e-mail, telefone, endereço).
5. **Sem cerimônia de commit separado.** Não exija commit de TDD antes da implementação — o que importa é o teste falhar sem o fix/feature e passar com ele.
6. **Delete sem dó.** Teste redundante, frágil ou cosmético é removido no ato, junto com helpers/mocks órfãos.

## Mode A: decidir e escrever testes (enxuto)

1. **Filtro de existência (antes de escrever qualquer linha):** pergunte *"se esse código quebrar amanhã num refactor de agente, o que custa caro e o compilador/linter não pega?"*. Se a resposta for "nada" ou "já está coberto", pare com **0 testes** e registre o motivo em 1 linha.
2. **Escolha no máximo 1 a 5 casos** dentro dos 4 motivos da regra 2 (1 caminho crítico + falhas caras; nunca 1 teste por linha de spec).
3. **Escreva na fronteira real** (integração/E2E real ou função pura de cálculo/parsing). Cada teste afirma um resultado observável pelo usuário ou pelo sistema externo — nunca chamadas internas.
4. **Rode só os testes tocados**, com paralelismo limitado (`--maxWorkers=2`).

## Mode B: conference gate antes de MR/PR

Rode no diff antes de abrir ou atualizar MR/PR:

1. **Orçamento e necessidade:** se o diff adicionou >5 testes, corte ou exija justificativa de risco distinto. Se a mudança não entra nos 4 motivos, delete os testes desnecessários.
2. **Execução:** rode só os testes alterados com workers limitados. Nunca reporte teste não executado como passado (`not_run`).
3. **PII:** zero nome real, CPF, e-mail, telefone ou endereço em fixtures.
4. **Classificação:** classifique cada teste adicionado ou alterado pela tabela abaixo e **delete todo veredito de corte**.
5. **Resumo curto no MR (3 linhas):** quantos testes mantidos (`Behavior`), quantos deletados (com veredito) e motivo se 0 testes.

## Classify every test case

| Verdict | O teste… | Ação | Exemplos |
|---|---|---|---|
| **Tautological** | passa por construção; testa o próprio setup/mock | **DELETE** | mock retorna X e afirma X; `expect(true).toBe(true)`; reimplementa a lógica no teste; afirma só que stub foi chamado com os args passados |
| **Change-detector** | quebra em refactor que preserva comportamento | **DELETE** | ordem/args exatos de colaboradores internos; helpers privados; snapshot de HTML/CSS/copy/SQL/prompt; espelha lista/config literal |
| **Type/Schema-redundant** | retesta o que TS, Zod, DTO, Prisma ou linter já garantem | **DELETE** | "rejeita campo string quando espera number"; "campo obrigatório ausente retorna 400" sem regra de negócio extra; testa getters/setters triviais |
| **UI-wiring / trivial** | testa fiação óbvia de UI ou CRUD sem regra | **DELETE** | "renderiza título X"; "clicar no botão chama `onClick` mockado"; "componente monta sem crash"; happy path de CRUD já coberto em fluxo maior |
| **Regression without gap** | repete cenário que outro teste já cobre | **DELETE** | `it('FIX-123')` duplicando caso já coberto por teste de fluxo existente |
| **Mock-heavy unit** | mocka DB/HTTP/serviços para simular integração | **DELETE** (ou trocar por 1 integração real se houver risco) | componente renderizado com todos os hooks/services mockados; controller testado com repositório inteiro mockado |
| **Dead** | não roda, está `skip` ou importa módulo morto | **DELETE** | `.skip`/`.only`, arquivo fora do glob do runner, import quebrado |
| **Behavior** | cobre 1 dos 4 motivos de alto risco na fronteira real (ou lógica pura não-trivial) com resultado observável | **KEEP** | fluxo E2E/integração de cobrança/authZ/persistência real; parser/cálculo em edge case real; learning test de SDK externo; repro de bug de prod |

Arquivo misto perde só os casos cortados. Helper, fixture ou mock que ficar órfão é deletado junto.

## Mode C: poda agressiva de suíte existente

1. Trabalhe em branch/worktree isolada.
2. Classifique os arquivos de teste em paralelo (subagentes read-only) usando a tabela acima.
3. **Delete todos os vereditos de corte** (`Tautological`, `Change-detector`, `Type/Schema-redundant`, `UI-wiring / trivial`, `Regression without gap`, `Mock-heavy unit` sem risco real, `Dead`). Só mantenha um teste fraco se ele for a única rede de segurança de um fluxo crítico de dinheiro/authZ/dado irreversível — e liste-o como candidato a substituição.
4. Rode type-check, lint e apenas os arquivos restantes tocados (`--maxWorkers=2`).
5. No MR, liste o saldo: quantos testes deletados por veredito, quanto tempo de execução caiu e eventuais lacunas críticas reais.

## Red flags: pare e corte

- "Vou adicionar testes para aumentar cobertura / completude." → **Corte.** Cobertura % é métrica inútil em código agêntico.
- "Vou testar cada prop / estado visual / `onClick`." → **Corte.** QA visual/navegador cobre isso sem manter teste frágil.
- "Vou mockar o banco e o client HTTP para ficar rápido." → **Corte.** Se não testa a fronteira real, não testa nada.
- "Mais de 5 testes para uma feature simples." → **Corte** até sobrar só o que protege contra bug caro.
- "Snapshot trava o markup/prompt." → **Corte.** Snapshot só gera ruído em todo PR de agente.
