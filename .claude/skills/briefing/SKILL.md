---
name: briefing
description: Coleta os requisitos obrigatórios, aplica padrões aos opcionais e resolve as escolhas criativas.
---
# briefing

Comece pelo canal: liste as pastas de `production/` (exceto `test`, salvo pedido), confirme o canal e leia `brandings/branding.md` e o que houver em `brandings/assets/` e `brandings/bookends/`. Proponha a partir do prompt do canal o que ele já define (público, tom, estilo, vozes, legenda, música) em vez de perguntar de novo. Pergunte apenas campos obrigatórios ausentes (tema, público e finalidade) e preferências relevantes que mudam o resultado, agrupadas numa só mensagem. Apresente padrões do schema, permita ignorar opcionais, reutilize respostas já dadas e recomende quando a escolha fizer diferença. Formatos técnicos e opções avançadas ficam nos padrões salvo necessidade.

- Sem fala (`voices: []`), não ofereça voz nem legenda. Com fala e nenhuma voz escolhida, recomende uma voz nativa da biblioteca do provedor e mostre a amostra gratuita (skill voice-generation).
- Com fala, pergunte se o usuário já tem o texto da narração (`narration_text`) ou se o roteiro escreve; a narração é sempre sintetizada, nunca importada.
- Com legenda, pergunte se ela fica gravada no vídeo (`burn_in`) e se sai também em arquivo (`file`); ao menos um dos dois. Gravada (ou em arquivo ASS), mostre os modelos de legenda e ajuste ao pedido (skill subtitles).
- Sem capa, omita texto, estilo, destaque e formato de capa. Com capa, mostre os modelos de capa, pergunte o texto e se alguma palavra fica em destaque; posição, cor automática e limite de tamanho só se o usuário quiser ajustar (skill thumbnail).
- O kit de publicação vem ligado (`publishing_kit`); desligue se o vídeo não for postado.
- Se houver limite financeiro, registre `max_budget_brl`; nunca escolha um valor pelo usuário.
