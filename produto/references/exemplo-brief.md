# Brief do Artifact "Professor Adjunto — telas" (17/11/2026)

> Exemplo real da iniciativa Professor Adjunto (17/11/2026), ajustado ao processo da /produto. Caminhos trocados pelos do workspace. As seções seguem a ordem de `references/telas.md` §3.

Telas em alta fidelidade, prontas para o dev, de uma feature da Plataforma do Professor. Tudo em pt-BR.
Épico (regras de negócio): `<workspace>/epico.md` — leia as seções 5 e 6.
UI real de hoje (copiar padrões, textos e tokens): `<workspace>/ui-real.md` — leia inteiro.

ROOT = `<workspace>/canvas`
Cada arquivo vai em `ROOT/project/<Nome>.dc.html`. Escreva cada arquivo com a ferramenta Write. Não publique, não renderize, não abra navegador: o orquestrador publica e faz a QA visual.

## 1. Formato `.dc.html` (regras que quebram em silêncio)

Esqueleto obrigatório de cada arquivo:

```html
<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Lista de professores</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,400,0..1,0&display=block" rel="stylesheet">
<style>body{margin:0}</style>
</helmet>
<div style="width: {{w}}px; height: {{h}}px; position: relative; overflow: hidden; font-family: Inter, Arial, sans-serif; color: #111212; background: #ffffff; box-sizing: border-box">
  ...
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{"w":{"editor":"int","default":375},"h":{"editor":"int","default":667},"estado":{"editor":"enum","options":["default","..."],"default":"default"},"$preview":{"width":375,"height":667}}'>
class Component extends DCLogic {
  renderVals() {
    const w = parseInt(this.props.w ?? 375, 10);
    const h = parseInt(this.props.h ?? 667, 10);
    const estado = this.props.estado ?? 'default';
    return { w, h /* , flags e listas */ };
  }
}
</script>
</body>
</html>
```

- Mantenha a linha `<script src="./support.js"></script>` exatamente assim.
- Feche todo elemento que não é void. Aspas em todo atributo.
- `{{hole}}` é só lookup com ponto (`{{a.b}}`, `{{$index}}`). Nunca expressão (`{{a+b}}`, `{{!x}}`, `{{f()}}`). Calcule tudo em `renderVals()` e exponha por nome.
- Atributo com texto e hole interpola: `style="width: {{w}}px"`. Atributo só com hole passa o valor cru.
- Condicional: `<sc-if value="{{isDesktop}}" hint-placeholder-val="{{true}}">…</sc-if>`. Não existe else: use dois `sc-if` com flags opostas (`isDesktop`, `notDesktop`).
- Repetição: `<sc-for list="{{rows}}" as="r" hint-placeholder-count="3">{{r.nome}}</sc-for>`.
- Estilo condicional dentro de loop: calcule por item em `renderVals()` (`r.rowStyle`) e use `style="{{r.rowStyle}}"`.
- O `<helmet>` de um componente roda de novo no arquivo que o importa: nele só os `<link>` de fonte e `body{margin:0}`. Todo o resto do CSS é `style="…"` inline. Para estilos repetidos, monte strings em `renderVals()` (ex.: `s.icon20`) e use `style="{{s.icon20}}"`.
- Ícones: Material Symbols Outlined (os ícones do design system são esses). `<span aria-hidden="true" style="font-family: 'Material Symbols Outlined'; font-size: 20px; line-height: 1; font-variation-settings: 'FILL' 0">groups</span>`. Nunca emoji.
- Componente filho: `<dc-import name="Nav" w="{{w}}" h="{{h}}" papel="coord" ativo="professores" contrato="sim" hint-size="96px,720px"></dc-import>`. Nunca self-close. Atributos viram props (strings quando literais). Não use prop chamada `name`.
- Sem `innerHTML`, sem `appendChild`, sem `<iframe>`, sem rede além das fontes acima, sem handler global de teclado.
- Acessível como desenhado: `<button>`, `<a href="#">`, `<input>` com `<label>`. `aria-label` em botão só com ícone. Contraste de texto ≥ 4.5:1 (cinza de texto mínimo `#5f6666` sobre branco).
- Sem lorem ipsum, sem gradiente decorativo (só a faixa "Olá" da Home, que existe hoje), sem card com borda colorida só à esquerda, sem emoji.

## 2. Sistema visual (design system da empresa, tema do produto)

- Marca: Main `#009DA8`, Dark `#002F32`, Light `#007E86`, Lighter `#CCEBEE`, Surface `#F2FAFB`.
- Texto `#111212`; texto secundário `#5f6666`; ícone inativo `#414141`; borda `#e9ebed`; borda de input `#c3c6c6`; fundo de campo bloqueado `#e9ebed`; fundo de página branco.
- Erro `#c61d1d` (fundo `#fdecec`); sucesso `#149142` (fundo `#e8f5ec`); alerta `#d38808` (texto do alerta `#7a4f05`, fundo `#fdf3e1`); info `#0374ae` (fundo `#e6f2f8`).
- Inter. Tamanhos: título de página 24px/32px 700 (celular 20px/28px); título de seção 16px 600; corpo 14px/20px; legenda 12px/16px 500. Raio 8px (chip 999px). Espaço em múltiplos de 4.
- Botão primário: fundo Main, texto branco 14px 600, altura 40px (celular 44px), raio 8px, padding 0 16px. Secundário: borda 1px Main, texto Light, fundo branco. Terciário: só texto Light 600. Destrutivo: fundo `#c61d1d`, texto branco. Desabilitado: opacity .5. Carregando: spinner de 16px (círculo com borda 2px, um lado transparente) + texto ("Liberando…").
- Input: altura 44px, borda 1px `#c3c6c6`, raio 8px, padding 0 12px, rótulo 14px 500 acima, ajuda 12px `#5f6666` abaixo. Erro: borda `#c61d1d`, mensagem 12px `#c61d1d` com ícone `error` 16px. Bloqueado: fundo `#e9ebed`, ícone `lock` 16px à direita, texto `#414141`.
- Checkbox: 20px, raio 4px, marcado = fundo Main com `check` branco. Desabilitado: fundo `#e9ebed`.
- Chip de turma: fundo Surface, borda 1px Lighter, texto Dark 12px 500, raio 999px, padding 2px 8px.
- Etiqueta de papel: "Coordenadora"/"Professora" — fundo `#002F32` texto branco 11px 600 (Coordenador) e fundo Lighter texto Dark 11px 600 (Professor), raio 4px, padding 2px 6px.
- Banner (Notification inline): raio 8px, padding 12px 16px, ícone 20px à esquerda (`info`, `warning`, `error`, `check_circle`), fundo do tipo, texto 14px `#111212`, título 14px 600.
- Snackbar: fundo `#292a2a`, texto branco 14px, raio 8px, padding 12px 16px, ícone do tipo (sucesso `check_circle` verde `#5fd38a`, erro `error` `#ff8a80`, alerta `warning` `#ffc65c`), ação em texto `#7fdde4` 600. Desktop: centralizado a 24px do fundo, largura máx. 560px. Celular e tablet: 16px acima da barra inferior, largura total menos 32px.
- Modal (desktop e tablet): fundo branco, raio 12px, sombra `0 8px 32px rgba(0,0,0,.18)`, largura `min(560px, w-48)`, scrim `rgba(17,18,18,.48)` sobre a tela de trás. Cabeçalho com título 20px 700 e botão fechar (`close`, aria-label "Fechar"); rodapé com botões à direita.
- Bottom sheet (celular, só para confirmação): raio 16px em cima, alça 32×4px `#c3c6c6`.
- Skeleton: blocos `#e9ebed` com raio 8px.

## 3. Viewports e layout

Dispositivos (usuário, 18/12/2026). As pranchas cobrem só as orientações que o produto comporta, gravadas no `estado.md` › Orientações:

| Dispositivo | Retrato | Paisagem |
|---|---|---|
| iPhone SE | 375×667 | 667×375 |
| iPhone 18 Pro Max | 440×956 | 956×440 |
| Tablet baixa resolução | 768×1024 | 1024×768 |
| Tablet alta resolução | 1024×1366 | 1366×1024 |
| Desktop baixa resolução | 720×1280 | 1280×720 |
| Desktop alta resolução | 1080×1920 | 1920×1080 |

Breakpoints (hipótese registrada no épico):
- `w < 768` = celular (`isMobile`): barra inferior fixa de 64px; padding do conteúdo 16px; título 20px.
- `768 ≤ w < 1024` = tablet (`isTablet`): barra inferior fixa de 80px; padding 24px.
- `w ≥ 1024` = desktop (`isDesktop`): trilho lateral fixo de 96px à esquerda; padding 40px; conteúdo com max-width 1200px.
- Paisagem de celular (667×375) usa o layout de celular: a área útil é só 311px de altura. Mostre o que cabe.
- A regra é a largura. Por isso o iPhone 18 Pro Max em paisagem (956×440) usa o layout de tablet, o tablet alta resolução em retrato (1024×1366) usa o de desktop, e o desktop baixa resolução em retrato (720×1280) usa o de celular.

Cada tela tem altura fixa `h` com `overflow: hidden`, como um viewport real. Quando o elemento que o estado mostra (erro, banner, linha nova) ficaria abaixo da dobra naquele viewport, desloque o conteúdo rolável para cima (`transform: translateY(-Npx)` no miolo, calculado em `renderVals()` por viewport) como se a pessoa tivesse rolado. Barra inferior, trilho, rodapé fixo de modal e snackbar ficam fixos.

Estrutura de uma tela com navegação:
- Desktop: linha flex — `Nav` (96×h) + conteúdo (`flex:1`, rola).
- Celular/tablet: conteúdo ocupa `h − altura da barra`; `Nav` fica `position:absolute; bottom:0; left:0`.

## 4. Contrato do componente `Nav` (Agente A escreve; os outros só importam)

`<dc-import name="Nav" w="{{w}}" h="{{h}}" papel="coord|prof|dual" ativo="turmas|professores|financeiro|nenhum" contrato="sim|nao" hint-size="…">`
- Desktop: raiz 96×h, fundo Surface `#F2FAFB`; no topo um logo (quadrado 28px `#002F32` girado 45°, raio 4px) e, embaixo, avatar 32px com iniciais; itens empilhados com ícone 20px dentro de uma pílula 56×32 (fundo Lighter quando ativo) e rótulo 12px abaixo.
- Celular/tablet: raiz w×64 (tablet w×80), fundo branco, borda superior 1px `#e9ebed`; itens em linha distribuídos, ícone 24px, rótulo 12px; último item "Perfil" com avatar 24px.
- Itens: papel `coord` e `dual` → Turmas (`groups`), Professores (`school`), Financeiro (`receipt_long`, só se contrato=sim), Cursos (`video_library`). Papel `prof` → Turmas, Financeiro (se contrato=sim), Cursos. No celular/tablet soma "Perfil".
- Ativo: pílula Lighter, ícone e rótulo Main 600. Inativo: ícone `#414141`, rótulo `#5f6666`.
- Iniciais do avatar: coord/dual "PA" (Paula Andrade); prof "JL" (João Lima).
- `$preview` 1280×72 não serve: use `$preview` 375×64.

## 5. Dados fictícios (use exatamente estes)

- Coordenadora: **Paula Andrade** (paula.andrade@email.com). Coordenadora em Ecocardiografia (turmas "Salvador - BA · 2026.1" e "Manaus - AM · 2026.1") e Intervenção em Dor ("Manaus - AM · 2026.2"). Professora em Cirurgia Robótica ("São Paulo - SP · 2026.1"). Tem contrato.
- Professores na lista da Paula (curso Ecocardiografia):
  - Ana Ribeiro, ana.ribeiro@email.com, turmas Salvador - BA e Manaus - AM, "Liberado em 12/11/2026". Ana é também coordenadora de Intervenção em Dor (Manaus - AM · 2026.2).
  - Bruno Tavares, bruno.tavares@email.com, Salvador - BA, "Liberado em 03/11/2026".
  - Carla Menezes, carla.menezes@email.com, Manaus - AM, "Liberado em 28/10/2026".
- Intervenção em Dor: 1 turma, nenhum professor.
- Professor novo: **João Lima** (joao.lima@email.com), cadastrado em 17/11/2026 nas duas turmas de Ecocardiografia. Salvador tem 21 alunos, Manaus 17 (38 no total). Datas das turmas: "10/03/2026 - 15/12/2026".
- Cirurgia Robótica São Paulo: 33 alunos. Intervenção em Dor Manaus: 21 alunos. Total da Paula: 4 turmas, 92 alunos.
- Ana: CPF 123.456.789-09, RG 12.345.678-9, nascimento 14/03/1985, Feminino, Casada, Brasileira, telefone +55 (71) 99876-5432, CRM 12345 / BA, endereço Rua das Acácias, 120, Apto 302, Pituba, Salvador, BA, CEP 41810-000. Contrato: Ribeiro Ecocardiografia LTDA, CNPJ 12.345.678/0001-90.

## 6. Componentes, estados e textos

Props comuns: `w`, `h`, `estado`. Cada componente declara `estado` como enum no `data-props`, com todos os estados abaixo.

### Lista (`Lista.dc.html`) — Agente A
Página "Professores" da Paula (Nav papel=dual, ativo=professores, contrato=sim).
- Cabeçalho: título "Professores"; subtítulo "Professores convidados para as turmas dos seus cursos."; botão primário "Cadastrar professor" (ícone `person_add`). No celular o botão ocupa a largura toda, abaixo do subtítulo.
- Bloco por curso (borda 1px `#e9ebed`, raio 8px): cabeçalho clicável com nome 16px 600, meta "2 turmas · 3 professores" 12px, chevron (`expand_less` aberto, `expand_more` fechado). Ecocardiografia aberto; Intervenção em Dor fechado, meta "1 turma · nenhum professor".
- Linha (desktop/tablet): grid avatar 32px (iniciais, fundo Lighter, texto Dark) | nome 14px 600 + e-mail 12px | chips das turmas (só a cidade: "Salvador - BA") | "Liberado em 12/11/2026" 12px | link "Abrir" com `chevron_right`. Celular: card empilhado — avatar + nome + e-mail na primeira linha, chips na segunda, data na terceira, `chevron_right` à direita; a linha inteira é um link.
- Estados:
  - `default` — como acima.
  - `salvo` — João Lima entra como primeira linha de Ecocardiografia, fundo `#F2FAFB`, etiqueta "Novo" (fundo Main, texto branco, 11px 600) ao lado do nome, chips Salvador - BA e Manaus - AM, "Liberado em 17/11/2026". Meta do curso vira "2 turmas · 4 professores". Snackbar de sucesso: "Acesso liberado. João Lima recebe o e-mail de primeiro acesso." com ação "Completar cadastro".
  - `loading` — título real; no lugar dos blocos, 3 skeletons de bloco (altura 72px) e 3 linhas skeleton dentro do primeiro.
  - `vazio` — estado vazio centralizado: ícone `group_add` 48px Main, título "Nenhum professor cadastrado" 16px 600, texto "Cadastre os professores convidados para dar aula nas turmas dos seus cursos.", botão primário "Cadastrar professor". Sem o botão do cabeçalho.
  - `curso-vazio` — Ecocardiografia fechado; Intervenção em Dor aberto, com texto "Nenhum professor neste curso." e link "Cadastrar professor".
  - `erro` — ErrorBox centralizado: ícone `error` 60px `#c61d1d`, "Desculpe, não foi possível carregar o conteúdo.", botão secundário "Tentar novamente" (ícone `refresh`).

### Cadastro (`Cadastro.dc.html`) — Agente A
Desktop e tablet: modal sobre a Lista (importe `<dc-import name="Lista" w="{{w}}" h="{{h}}" estado="default" …>` como fundo + scrim). Celular: tela cheia sem Nav — cabeçalho 56px com botão `close` (aria-label "Fechar") e título "Cadastrar professor"; corpo rola; rodapé fixo com botão primário de largura total (e "Cancelar" terciário acima dele só se couber; em 667×375 só o primário).
- Título "Cadastrar professor". Texto: "A pessoa recebe acesso às turmas que você marcar."
- Campo "E-mail*" (placeholder "nome@email.com"), ajuda "Usamos o e-mail para achar quem já tem cadastro."
- Campo "Nome completo*".
- Grupo "Turmas*", pergunta "Em quais turmas essa pessoa vai dar aula?". Subgrupos por curso, nome do curso 12px 600 `#5f6666` em maiúsculas com letter-spacing .04em: ECOCARDIOGRAFIA → "Salvador - BA · 2026.1", "Manaus - AM · 2026.1"; INTERVENÇÃO EM DOR → "Manaus - AM · 2026.2".
- Rodapé: "Cancelar" (terciário) e "Liberar acesso" (primário).
- Estados:
  - `vazio` — tudo vazio, botão habilitado.
  - `erros` — e-mail "ana.ribeiro@" com "Digite um e-mail válido."; nome vazio com "Informe o nome completo."; turmas sem marcação com "Marque pelo menos uma turma." (erro abaixo do grupo). Desloque o conteúdo para mostrar o erro das turmas onde precisar.
  - `preenchido` — joao.lima@email.com, "João Lima", Ecocardiografia Salvador e Manaus marcadas.
  - `enviando` — igual a preenchido, campos desabilitados, botão "Liberando…" com spinner.
  - `existente` — ana.ribeiro@email.com. Banner info logo abaixo do e-mail: título "Ana Ribeiro já tem cadastro de professora." texto "Marque as turmas para liberar o acesso. O nome vem do cadastro." Nome bloqueado "Ana Ribeiro" com `lock`. Salvador - BA: marcado e desabilitado, motivo 12px abaixo "Já é professora nesta turma". Manaus - AM · 2026.1: livre e marcado. Intervenção em Dor Manaus: desabilitado sem marca, motivo "É coordenadora nesta turma". Botão "Liberar acesso".
  - `parcial` — o modal mostra o resultado no lugar do formulário: banner alerta, título "1 de 2 turmas liberadas"; lista: `check_circle` verde "Ecocardiografia · Manaus - AM · 2026.1 — liberada"; `error` vermelho "Ecocardiografia · Salvador - BA · 2026.1 — não liberada. Ana já tem outro papel nesta turma." Rodapé só com "Fechar" (primário).
  - `conflito` — formulário de `existente`, com Manaus - AM agora desabilitado e motivo "Já é professora nesta turma"; banner alerta no topo: "Esta turma acabou de receber outro acesso. Atualizamos as turmas." Botão "Liberar acesso" desabilitado (nenhuma turma livre marcada).
  - `proprio` — paula.andrade@email.com. Banner info: "Você é coordenadora destas turmas." Nome bloqueado "Paula Andrade". As três turmas desabilitadas, motivo "É coordenadora nesta turma". Botão desabilitado.
  - `erro-servidor` — dados de `preenchido`; banner erro no topo do corpo: título "Não foi possível liberar o acesso agora." texto "Seus dados continuam aqui." e botão secundário pequeno "Tentar novamente".

### Professor (`Professor.dc.html`) — Agente B
Página de um professor aberta pela Paula (Nav papel=dual, ativo=professores, contrato=sim).
- Topo: link "Professores" com `arrow_back`. Cabeçalho: avatar 48px "AR", "Ana Ribeiro" 20px 700, "ana.ribeiro@email.com", chips "Ecocardiografia · Salvador - BA" e "Ecocardiografia · Manaus - AM".
- Abas: "Cadastro" | "Acessos (2)". Aba ativa com sublinhado 2px Main e texto Main 600.
- Aba Cadastro: seções "Informações pessoais", "Dados profissionais", "Dados do curso", "Endereço residencial", "Dados contratuais" — no desktop/tablet abas secundárias (texto 14px, ativa com fundo Lighter, raio 999px); no celular uma linha de chips que rola na horizontal.
- Campo bloqueado: fundo `#e9ebed`, `lock`, ajuda "Só a operação altera este dado."
- Botão "Salvar" no fim da seção, à direita (celular: largura total), desabilitado sem alteração.
- Estados:
  - `pessoal` — Informações pessoais com os dados da Ana. CPF e E-mail bloqueados. Grid de 2 colunas no desktop/tablet, 1 no celular. Salvar desabilitado.
  - `curso` — Dados do curso: card "Ecocardiografia" editável com os 5 campos ("Nome do curso*" = "Ecocardiografia na Prática", "Restrições de uso (o que não podemos fazer)*" = "Não usar imagens de pacientes sem autorização.", "Diferenciais do seu curso*" = "Prática supervisionada em ecocardiograma transtorácico.", "Pré-requisito para o aluno*" = "Residência em cardiologia ou clínica médica.", "Comunidades médicas que participa*" = "Departamento de Imagem Cardiovascular (DIC)") e botão "Salvar". Abaixo, card "Ultrassom Point-of-Care" (curso de outro coordenador em que Ana dá aula) com banner neutro (fundo `#f9fafb`, ícone `lock`) "Só o coordenador deste curso edita estes dados." e campos bloqueados, sem Salvar.
  - `contratual` — Dados contratuais só leitura: "Empresa / CNPJ de Faturamento" (Razão social, CNPJ), "Dados para pagamento" (Banco "341 - Itaú", Agência "1234", Conta "56789-0"), aviso info "Só a operação altera estes dados." Sem botão Salvar.
  - `erro-campo` — Informações pessoais com "Nome completo*" vazio e erro "Este campo é obrigatório. Preencha para continuar."; Salvar habilitado.
  - `salvando` — telefone alterado para +55 (71) 99876-1111; Salvar com spinner "Salvando…"; campos desabilitados.
  - `salvo` — mesma tela, Salvar desabilitado, snackbar sucesso "Dados salvos com sucesso."
  - `erro` — telefone alterado, Salvar habilitado, snackbar erro "Não foi possível salvar. Tente novamente."
  - `acessos` — aba Acessos ativa. Texto 12px "Você vê só as turmas dos cursos que coordena." Lista (borda, raio 8px), uma linha por turma: título "Ecocardiografia · Salvador - BA · 2026.1" 14px 600; abaixo "Liberado em 12/11/2026 por Paula Andrade" 12px; botão terciário destrutivo (texto `#c61d1d`) "Remover acesso" à direita (celular: abaixo, alinhado à esquerda). Segunda linha "Ecocardiografia · Manaus - AM · 2026.1", "Liberado em 03/11/2026 pela operação (SGI)". Abaixo da lista, botão secundário "Liberar outra turma" (ícone `add`).
  - `confirmar` — `acessos` + confirmação (modal no desktop/tablet, bottom sheet no celular): título "Remover acesso de Ana Ribeiro?"; texto "Ana deixa de ver a turma Ecocardiografia · Salvador - BA · 2026.1 na hora. O cadastro dela continua salvo."; botões "Cancelar" (secundário) e "Remover acesso" (destrutivo).
  - `confirmar-ultima` — Ana só com Manaus - AM na lista (aba "Acessos (1)", um chip só). Confirmação com o mesmo título, texto "Ana deixa de ver a turma Ecocardiografia · Manaus - AM · 2026.1 na hora." e banner alerta "Esta é a última turma de Ana na plataforma. Sem turma, ela deixa de entrar. O cadastro continua salvo."
  - `removendo` — `confirmar` com o botão destrutivo "Removendo…" com spinner e "Cancelar" desabilitado.
  - `erro-remover` — `acessos` (as duas linhas continuam) + snackbar erro "Não foi possível remover o acesso. Tente novamente."
  - `removido` — `acessos` só com a linha de Manaus, aba "Acessos (1)", um chip só, snackbar sucesso "Acesso removido."
  - `removido-por-outro` — sem cabeçalho de professor: link "Professores" com `arrow_back` e estado vazio centralizado: ícone `person_off` 48px `#5f6666`, "Este professor não está mais nas suas turmas." 16px 600, "Outra pessoa removeu o acesso.", botão primário "Voltar para Professores".

### Turmas (`Turmas.dc.html`) — Agente C
Home de hoje (veja ui-real.md, seção Home). Faixa "Olá, {nome}!" com gradiente Main → Light, KPIs "Turmas ativas" e "Alunos ativos", seção "Turmas em prática", grupo por curso (aberto) e cards de turma (eyebrow com o curso, título da turma em negrito, ícone `calendar_month` + "10/03/2026 - 15/12/2026", etiqueta info no canto "{n} alunos" com fundo `#e6f2f8` e texto `#0374ae`). Grade de 2 colunas no desktop/tablet, 1 no celular.
- Estados:
  - `prof` — João (Nav papel=prof, contrato=sim, ativo=turmas). "Olá, João!", 2 turmas, 38 alunos. Grupo Ecocardiografia: Salvador (21 alunos) e Manaus (17 alunos).
  - `sem-contrato` — igual a `prof` com Nav contrato=nao.
  - `redirect` — igual a `prof` + snackbar alerta "Esta página é só para coordenadores."
  - `acesso-removido` — João só com Manaus: 1 turma, 17 alunos + snackbar erro "Você não tem mais acesso a esta turma."
  - `dual` — Paula (Nav papel=dual, ativo=turmas). "Olá, Paula!", 4 turmas, 92 alunos. Grupos: Ecocardiografia (2 cards, etiqueta de papel "Coordenadora"), Intervenção em Dor (1 card, "Coordenadora"), Cirurgia Robótica (1 card, "Professora"). A etiqueta de papel fica acima do título da turma, ao lado do eyebrow. Desloque para mostrar o card "Professora" nos viewports baixos.

### Financeiro (`Financeiro.dc.html`) — Agente C
- Estado `prof` — João (Nav papel=prof, contrato=sim, ativo=financeiro). Título "Financeiro". Abas "Demonstrativo" (ativa) e "Notas fiscais". Banner info "Você tem até 2 dias úteis para revisar os valores do demonstrativo mais recente antes da emissão da nota fiscal." Grupo "Outubro de 2026": card "Demonstrativo geral - Outubro de 2026", ícone `video_library` + "2 turmas ativas · 38 alunos", botão primário pequeno "Ver demonstrativo" (ícone `receipt_long`). Grupo "Setembro de 2026": mesmo card com botão terciário.

### Email (`Email.dc.html`) — Agente C
- Estado `default`. Fundo `#f9fafb`. Faixa no topo 12px `#5f6666`: "Ilustrativo: o conteúdo segue o template de e-mail de hoje." Cartão branco centralizado (max 560px): "Plataforma do Professor" 14px 700 Dark; "Olá, João!" 20px 700; "Paula Andrade liberou seu acesso à Plataforma do Professor nestas turmas:"; lista "Ecocardiografia · Salvador - BA · 2026.1" e "Ecocardiografia · Manaus - AM · 2026.1"; botão primário "Criar minha senha"; rodapé 12px "Se você já tem login na plataforma, entre com o mesmo e-mail e senha."

### Sgi (`Sgi.dc.html`) — Agente C
SGI interno. Fundo cinza `#f9fafb`, cabeçalho branco 56px com "SGI" 16px 700 e, abaixo, a página do docente "Ana Ribeiro" com abas e "Gestão de Acessos" ativa. Sem Nav da plataforma do professor. No celular, o modal vira tela cheia.
- Estados:
  - `papel` — modal "Adicionar acesso": campo "Produtos" com "2 produtos selecionados" e chips "curso-a-2026-1", "curso-b-2026-1"; select "Papel" aberto com as opções "Coordenador", "Professor" (selecionada, com `check`), "Interno da empresa"; botões "Cancelar" e "Vincular 2 produtos".
  - `parcial` — resultado: título "Não conseguimos vincular 1 produto"; texto "1 de 2 acessos foram vinculados. Copie os slugs abaixo ou tente vincular novamente."; bloco "Não vinculados": "eco-salvador-2026-1" + motivo "Já tem papel Coordenador neste produto." com botão `content_copy`; "Vinculados (1)": chip "eco-manaus-2026-1"; botões "Fechar" e "Tentar vincular novamente".
  - `tabela` — sem modal: "Acessos do docente", "3 acessos ativos", tabela (celular: cards) com colunas "Papel", "Status", "Liberado em", "Produto", "Plataforma": Coordenador · Ativo · 12/11/2026 · int-dor-manaus-2026-2 · Pós; Professor · Ativo · 17/11/2026 · eco-manaus-2026-1 · Pós; Professor · Ativo · 12/11/2026 · eco-salvador-2026-1 · Pós. Botão "Adicionar acesso".

## 7. Fluxos (para o `fluxos.json`) e capa

As pranchas de fluxo saem do `scripts/canvas.py gerar`. Nenhum agente escreve prancha. A tabela abaixo é a fonte do `fluxos.json`: cada passo é um componente num estado, com a legenda.

| Fluxo | Passos (componente/estado — legenda) |
|---|---|
| F1 Cadastrar professor novo | Lista/default — "Paula abre Professores e toca em Cadastrar professor." · Cadastro/vazio — "O formulário abre vazio." · Cadastro/erros — "Ela toca em Liberar acesso sem preencher. Cada campo mostra o erro." · Cadastro/preenchido — "E-mail novo: ela digita o nome e marca duas turmas." · Cadastro/enviando — "Ela toca em Liberar acesso. O botão carrega e os campos travam." · Lista/salvo — "A lista volta com João destacado. O aviso confirma o e-mail de primeiro acesso." |
| F2 Liberar turma para quem já é professor | Cadastro/existente — "Paula digita o e-mail de Ana. O nome vem do cadastro e as turmas em que Ana já tem papel ficam bloqueadas." · Cadastro/parcial — "Uma turma passa e outra é recusada. O resultado diz o motivo." · Cadastro/conflito — "Outra pessoa liberou a mesma turma segundos antes. O formulário avisa e atualiza as turmas." · Cadastro/proprio — "Paula digita o próprio e-mail. Todas as turmas ficam bloqueadas." · Cadastro/erro-servidor — "O servidor falha. Os dados continuam no formulário." |
| F3 Editar o cadastro do professor | Professor/pessoal — "Paula abre Ana. CPF e e-mail ficam travados." · Professor/curso — "Ela edita só os cursos que coordena." · Professor/contratual — "Dados contratuais: só leitura." · Professor/erro-campo — "Ela apaga o nome e toca em Salvar." · Professor/salvando — "Salvando: os campos travam." · Professor/salvo — "O aviso confirma a gravação." · Professor/erro — "O servidor falha. Os dados ficam na tela." |
| F4 Remover acesso | Professor/acessos — "Aba Acessos: cada turma diz quem liberou e quando." · Professor/confirmar — "Paula toca em Remover acesso." · Professor/removendo — "Ela confirma. O botão carrega." · Professor/removido — "A turma sai da lista." · Professor/erro-remover — "Se a remoção falha, a turma continua e o aviso pede nova tentativa." · Professor/confirmar-ultima — "Na última turma de Ana, a confirmação avisa que ela deixa de entrar." · Professor/removido-por-outro — "Outra pessoa já removeu Ana. A página avisa e oferece a volta." |
| F5 O que o Professor vê | Email/default — "João recebe o e-mail de primeiro acesso." · Turmas/prof — "Ele entra e vê só as turmas em que é Professor. O menu não tem Professores." · Financeiro/prof — "Financeiro mostra só os demonstrativos dele." · Turmas/sem-contrato — "Sem contrato ativo, o menu não mostra Financeiro." · Turmas/redirect — "Ele abre o link de Professores. A plataforma volta para Turmas e avisa." · Turmas/acesso-removido — "O acesso a uma turma é removido com a sessão aberta. No próximo clique, ele volta para Turmas com o aviso." |
| F6 Pessoa com os dois papéis | Turmas/dual — "Paula vê as turmas dos dois papéis. A etiqueta diz o papel em cada turma." · Lista/default — "Professores mostra só os cursos em que ela é Coordenadora." |
| F7 Operação no SGI | Sgi/papel — "A operação escolhe o papel: Coordenador, Professor ou Interno da empresa." · Sgi/parcial — "Um produto é recusado: a pessoa já tem papel nele." · Sgi/tabela — "A tabela mostra o papel de cada acesso." |
| F8 Lista: estados | Lista/loading — "Carregando." · Lista/vazio — "Nenhum professor em nenhum curso." · Lista/curso-vazio — "Curso sem professor." · Lista/erro — "Falha ao carregar." |

### Capa (`Main.dc.html`) — Agente D
Raiz 1440×1380, fundo branco, padding 80px, sem Nav. Conteúdo:
- "Professor Adjunto" 48px 700 `#002F32`; "Telas prontas para desenvolvimento · 17/11/2026" 18px `#5f6666`.
- "Como ler": cada página do canvas é um fluxo; cada fluxo tem uma prancha por dispositivo e orientação; os passos seguem a numeração; a página "Componentes" tem cada tela com o seletor de estado (Tweaks).
- "Fluxos": lista F1 a F9 com o título e quem age (Paula = coordenadora; João = professor; Ana = professora que já existe; Operação = SGI).
- "Papéis": tabela da RN-11 do épico (Área × Coordenador × Professor).
- "Viewports": os tamanhos da seção 3, só nas orientações que o produto comporta. "Breakpoints adotados (hipótese, confirmar no design system): até 767px celular com barra inferior de 64px; 768 a 1023px tablet com barra inferior de 80px; 1024px ou mais desktop com trilho lateral de 96px."
- "Tokens": amostras 48px das cores de marca e de feedback com o nome e o hex.

## 8. Cenário de stress (F9)

Prop `carga` (`"normal"|"stress"`, padrão `"normal"`) em Lista, Cadastro, Professor e Turmas. Dados:
- Paula coordena 8 cursos e 18 turmas, com 15 professores. Três cursos têm 4 professores, e um curso não tem nenhum. Paula também é Professora em 2 cursos.
- Maria Eduarda Albuquerque Vasconcelos (iniciais MV), maria.eduarda.vasconcelos@email.com, Professora em 11 turmas de 6 cursos, 9 delas em 5 cursos da Paula.
- Regras de excesso: até 3 etiquetas de turma por linha e "+N"; nome e e-mail em uma linha com reticências na Lista; nome em até 2 linhas na página do professor; turmas agrupadas por curso em Acessos e Cadastro; lista do Cadastro rola com cabeçalho e rodapé fixos; em Turmas, com mais de 3 cursos, só o primeiro abre aberto; pessoa com dois papéis mostra o papel antes da contagem no cabeçalho do curso.

| Fluxo | Passos (componente/estado/carga — legenda) |
|---|---|
| F9 Cenário de stress | Lista/default/stress — "Paula coordena 8 cursos e 18 turmas. Três cursos têm 4 professores, e um não tem nenhum." · Cadastro/preenchido/stress — "As 18 turmas aparecem agrupadas por curso. A lista rola, e o rodapé fica fixo." · Professor/pessoal/stress — "Nome e e-mail longos. Maria é Professora em 9 turmas de 5 cursos da Paula." · Professor/acessos/stress — "A aba Acessos lista as 9 turmas, agrupadas por curso." · Turmas/prof/stress — "Maria é Professora em 11 turmas de 6 cursos." · Turmas/dual/stress — "Paula coordena 8 cursos e é Professora em 2." |
