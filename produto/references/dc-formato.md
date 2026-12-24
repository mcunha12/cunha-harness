# Formato `.dc.html` e layout por dispositivo

Copie as seções 1 e 2 desta página, sem mudar, para as seções 1 e 3 de todo brief de UI. Elas valem para qualquer produto. O canvas do Artifact do tipo Design lê só este formato.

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
- Imagens e mídia com espaço reservado (zero layout shift): toda `<img>` ou container de mídia declara `width` e `height` explícitos ou `aspect-ratio` fixo, fundo placeholder neutro (`#e9ebed` ou token de superfície) e `object-fit: cover`.
- Badges apenas para exceções: nunca use badge/pill colorido para estado normal ou esperado; dado recorrente vai em texto simples.

## 2. Viewports e layout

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

