# Princípios de UI (Fase 2 e Fase 4)

Vale para todo mockup da Fase 2, todo `brief.md` e todo componente `.dc.html` da Fase 4. O objetivo é cortar ruído até o usuário bater o olho na tela e saber o que fazer sem ler instruções.

## 1. Delete textos inúteis (Menos é mais)

Cada texto na tela precisa provar que merece ficar. Antes de manter qualquer parágrafo, subtítulo, legenda ou texto de ajuda, pergunte:

1. **Por que este texto existe?**
2. **Ele existe porque outra coisa está falhando?** Se o texto só existe para explicar como usar a tela, o que um campo faz ou o que aconteceu na tela anterior, a falha está na hierarquia, no ícone, na cor, no agrupamento ou no storytelling do fluxo. Conserte o desenho e **delete o texto**.
3. **O usuário conclui a tarefa sem ler isso?** Se sim, delete.

Corte sempre:
- subtítulo que repete ou parafraseia o título da página;
- parágrafo introdutório explicando o óbvio ("Aqui você pode gerenciar seus...");
- helper text em campo que já tem rótulo claro ("Digite seu e-mail");
- aviso preventivo longo para algo que a própria interface bloqueia ou evita;
- texto de rodapé ou instrução redundante em modal/formulário simples.

## 2. Copy direta, contexto zero (Dê nome aos bois)

Assuma que em toda interação o usuário tem **contexto mínimo ou zero**. Ele precisa atravessar a tarefa gastando o mínimo de esforço mental.

- **Write plain copy**: palavras comuns, curtas e literais. Sem jargão interno, sem abstração, sem texto que só funciona para quem já conhece o produto.
- **Dê nome aos bois**: o rótulo, o botão e o erro nomeiam o objeto real e o efeito real.
  - Em vez de "Continuar", "Confirmar", "Gerenciar", "Itens", "Ocorreu um erro".
  - Escreva "Liberar acesso", "Remover turma", "Salvar telefone", "3 turmas", "E-mail já cadastrado — marque as turmas abaixo".
- Cada tela se explica sozinha: quem cair nela por link direto entende onde está, o que vê e qual é a próxima ação em 1 segundo.

## 3. Badges apenas para exceções

Badge, etiqueta ou pill colorido puxa o olhar imediatamente. Se tudo tem badge, nada chama atenção.

- **Use badge só para exceções**: erro, alerta, bloqueio, pendência crítica, atraso, item novo fora do fluxo comum ou papel diferente do esperado.
- **Nunca use badge para o estado normal/esperado**: corte "Ativo", "Confirmado", "Normal", "Em dia", "Padrão", "Publicado" quando esse é o estado padrão da lista.
- Dado recorrente (categoria, cidade, contagem, data, status comum) vai em texto simples, separador discreto (`·`) e hierarquia tipográfica, sem pill colorido.

## 4. Espaço reservado para imagens (Zero layout shift)

Toda imagem, capa, thumbnail, banner ou avatar com foto precisa ter o espaço reservado **antes de carregar**, em todos os viewports e no estado `loading`:

- Defina `width` e `height` explícitos ou `aspect-ratio` fixo no container da imagem.
- Preencha o container com cor de fundo placeholder neutra (token de skeleton/superfície) e `object-fit: cover` (ou `contain` quando não pode cortar).
- Nunca renderize `<img>` sem dimensão reservada ou bloco de mídia cuja altura depende da imagem chegar.

## 5. Referências antes de desenhar

Toda tela nova ou fluxo novo começa com a skill `referencias-ui`: busque como apps grandes (Mobbin, Screenlane, Refero, Google Imagens e concorrentes) resolvem o mesmo job antes de propor layout. Registre o que adotar e o que evitar em `<workspace>/referencias/referencias-ui.md` e traga as decisões para o `brief.md`.

## 6. Roast múltiplo para cortar lixo

Nenhuma tela vai para entrega sem passar por **múltiplas rodadas de roast subtrativo** (`prompts/roast-ui.md`). O objetivo do roast não é adicionar elementos — é deletar texto, badge, caixa, divisória e passo desnecessário a cada passada até só sobrar o essencial.
