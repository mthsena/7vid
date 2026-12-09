---
name: thumbnail
description: Planeja e gera uma capa coerente e independente, com texto e destaque aplicados localmente.
---
# thumbnail

Capa coerente com a finalidade, o título e o conteúdo: um foco visual, legível em tamanho pequeno, emoção e contexto coerentes, sem clickbait enganoso e sem marca. Gerar a imagem sem texto e com espaço livre na parte de baixo; o motor aplica o texto localmente (nunca pedir texto à IA de imagem): `brief.thumbnail_text` quando informado; se `null`, escolher o melhor texto curto (de duas a cinco palavras, a mesma ideia do título dita como frase curta e emocional, sem repeti-lo palavra por palavra); `""` = sem texto.

Destaque: uma ou duas palavras que carregam a promessa (número, benefício, palavra de impacto), em `plan.thumbnail.highlight` como palavras ou trechos do próprio texto. Use `brief.thumbnail_highlight` quando o usuário pediu; `null` = escolher; `[]` = sem destaque. `thumbnail_style.highlight_style`: `color` pinta a palavra com o acento; `box` põe a palavra sobre uma caixa de cantos levemente arredondados na cor de acento, com texto preto ou branco pelo contraste. Acento diferente da cor do texto e com contraste contra a imagem.

Estilo em `brief.thumbnail_style` (independente das legendas) e formato em `brief.formats.thumbnail`. `accent: auto` tira a cor de destaque da própria imagem, deixada viva e clara; com legenda em `auto`, a mesma cor liga capa e legenda. `position` põe o texto no centro, no alto, embaixo ou num canto; nos cantos o bloco ocupa cerca de metade da largura. `size` define a altura da letra (`xlarge` é o dobro de `medium`): texto curto pede letra grande, legível em miniatura. Em capa horizontal, muitos players e listas sobrepõem a duração no canto inferior direito: prefira `bottom_left` e deixe esse canto livre na imagem. Gere a imagem com espaço escuro e simples onde o texto vai entrar. `max_mb` limita o arquivo (muitas plataformas aceitam capas de até ~2 MB); com limite, prefira `jpg` ou `webp`. Registre o prompt em `plan.thumbnail.prompt`; a operação de capa deriva esse prompt e usa o destino exato de `plan.thumbnail.path`. Integração: `engine/docs/provider.md`.
