# Formato da postagem

## achados.json

BLOCKER, MAJOR e MINOR. BLOCKER e MAJOR vão comentados na linha. O script lista os MINOR num `<details>` do resumo e os grava em `minors.json`, para a próxima conferência. O id (`R2-B1`, `R2-M3`, `R2-m2`) sai do script.

```json
[{"severity": "MAJOR", "file": "src/a.py", "start": 10, "end": 14,
  "title": "Frase curta com o defeito",
  "problem": "O que acontece, para quem, em que condição. Reproduzido: entrada e resultado.",
  "fix": "A correção concreta.",
  "proof_level": 4}]
```

Rode `montar` depois de cada edição: ele recusa linha fora do arquivo e move para o resumo o achado cuja linha está fora do diff, que o GitHub não aceita comentar.

## resumo.md

1. `## Review do #N, rodada R (commit <sha curto>)`
2. Resultado em negrito: quantos BLOCKER e MAJOR, e o que corrigir antes do quê.
3. O BLOCKER em uma ou duas frases.
4. Da rodada 2 em diante: placar dos anteriores (corrigidos, parciais, abertos) e tabela só com o que falta. Conte pelos JSON.
5. Ordem sugerida de correção.
6. Como foi feita: revisores automáticos e modelo, o que rodou de verdade, o que ninguém verificou.
7. `<details>` com as perguntas que só o autor ou o sistema externo respondem.

`@nome` só para notificar a pessoa de verdade.

## GitLab

Este ramo ainda não foi usado numa review real: confira cada resposta da API.

- `abrir`, `montar`, `novo` e `limpar` aceitam URL de MR. O `postar`, não.
- Uma discussion por achado, em `projects/<id>/merge_requests/<iid>/discussions`, com `position` (`position_type: text`, `base_sha`, `start_sha` e `head_sha` de `diff_refs`, `new_path`, `new_line`). O `body` vai por `--field body=@arquivo`.
- O resumo é uma nota do MR. A primeira linha dele diz "Pede mudanças" quando há BLOCKER ou MAJOR.
- Depois de conferir a contagem de discussions, rode `rodada.py revisado <pasta>`, que grava o head como revisado.
