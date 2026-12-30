# Modelo do packet

Caminhos sempre absolutos. O agente só sabe o que está aqui.

```markdown
# Contexto
- PR <repo> #<N>, autor <nome> (use "o autor"), para <base>. Head <sha>. Commits novos desde a última rodada: <lista>.
- Checkout: <r>/wt. Diff inteiro: <r>/diff.patch. Só a correção: <r>/fix.patch. Descrição e conversa: <r>/pr.json, <r>/conversa.json. Achados anteriores: <r>/anteriores.json.
- Stack: <linguagens, versões, como os testes rodam>.
- Papel e risco principal: <2 frases>.
- Convenções: <CLAUDE.md e .claude/rules que cobrem o diff>. Já reportado como MINOR e aceito: <lista>.
# Regras
- O checkout é só leitura. Sem edição, commit, push, comentário no PR, nem rede para sistema de terceiro ou produção.
- Provas em <r>/proofs/<nome>/, com dados inventados e rede simulada. Cada script termina em ~1 minuto.
- No máximo 2 processos seus ao mesmo tempo. A suíte inteira já rodou: <resultado>. Rode só os testes que interessam.
- Trabalhe sozinho, sem subagente.
- Contrato: ~/.claude/skills/master-review/references/output-contract.md. Severidade: severity-rubric.md na mesma pasta. `evidence` é cópia literal; linhas do checkout atual.
- BLOCKER e MAJOR: leia caller e callee e tente refutar. BLOCKER exige script. Acrescente proof_level (1 a 5), proof (comando e saída resumida) e regressao (true se nasceu na correção).
- Zero achados é resposta válida.
- Grave em <r>/out/<nome>.json. Responda com o caminho e uma linha por achado: id | severidade | confiança | proof_level | arquivo:linhas | problema.
```

O prompt de cada agente aponta para o packet e diz: nome, skills `review-*` que ele carrega, arquivos em que se concentra. O de conferência recebe também a sua fatia de `anteriores.json` e devolve `conferencia: [{id, status, prova, onde}]` ao lado de `findings`.
