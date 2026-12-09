---
name: subtitles
description: Define a aparência da legenda na conversa, cria legendas legíveis e sincronizadas e revisa os destaques semânticos.
---
# subtitles

Aparência em `brief.subtitles`, perguntada na conversa: fonte (família do Google Fonts), negrito, maiúsculas, tamanho (small a xlarge), palavras por vez (`max_words`), animação (none, fade, karaoke, reveal), faixa de fundo (`box`), destaque em cor ou caixa (`highlight_style`), contorno, sombra, cores (`primary`, `accent`: cor ou `auto`, a cor vívida da capa ou das cenas, que liga legenda e capa) e posição. Descreva só o que o motor renderiza. Apresente os modelos de `engine/configs/presets.json` (`subtitles`: label e descrição), recomende um pela finalidade e proporção e registre-o em `preset`; ajustes pedidos entram como campos avulsos e vencem o modelo. Referência para recomendar:
- vertical curto (Reels, Shorts, TikTok): Poppins em negrito e maiúsculas, large, até 3 palavras; ou karaoke com destaque em caixa; ou 1 palavra por vez em xlarge;
- aula, tutorial e institucional: Inter, frase inteira, contorno e sombra; ou faixa de fundo sobre imagem clara ou movimentada;
- documentário, trailer e marca: Montserrat em negrito e maiúsculas com fade e sombra; ou Inter small com fade;
- leitura acompanhada, música e frases de efeito: karaoke ou reveal.
Faixa de fundo não combina com destaque em caixa. O acento precisa contrastar com o texto e com o fundo predominante. Posição e margens entram na direção de arte.

Destaque semântico: action prioriza verbos significativos; emotion, adjetivos/expressões; concept, substantivos relevantes; evidence, números; persuasion, benefícios/CTA; auto escolhe pelo contexto; none sem destaque. Não alegar efeito psicológico comprovado. No máximo um destaque por bloco ou expressão, e só quando carregar sentido; com poucas palavras por vez, destacar demais anula o efeito.

Texto exibido: a voz recebe números e siglas por extenso (skill voice-generation); para a legenda mostrar algarismos ou a forma escrita, declare `display` na fala (`"cento e setenta quilômetros por hora": "170 km/h"`), aprovado junto com o roteiro. Use para números, datas, medidas, moedas e siglas; nunca para mudar o sentido. O motor não fecha bloco nem linha em artigo ou preposição e equilibra os blocos.

Fluxo: com todos os áudios de fala catalogados, `sync-captions` deriva `plan.captions` (cada bloco só com `speech_id` e `words`; o motor deriva início, fim e a permanência até o bloco seguinte nas pausas curtas). Revise os booleanos `highlight` conforme o modo, sem alterar texto ou tempos, e registre `approve-highlights --evidence ...` quando o motor exigir; se não houver palavra adequada, justifique em evidence. Revise idioma, cortes semânticos entre blocos, sincronismo, contraste e áreas seguras no storyboard e no render.
