---
name: audio-design
description: Planeja, obtém e mixa trilha musical, ambientes e efeitos sonoros.
---
# audio-design

Use as fontes escolhidas no briefing conforme `production.md`. Integração: `engine/docs/provider.md`. Prefira trilha instrumental sob fala; música cantada apenas quando criativamente pertinente. Use uma única timeline `plan.soundtrack`: role music, ambience ou sfx; início absoluto, volume, fades e loop quando necessário. Narração e diálogo seguem a skill voice-generation. Sincronize impactos com eventos, priorize inteligibilidade da voz e evite clipping. Pontos de partida de `volume`, a ajustar pelo ouvido e pelo nível de cada arquivo: fala 1; trilha e ambiente contínuos 0,08 a 0,15 sob a fala; efeitos 0,25 a 0,45 durante a fala e até 0,6 num instante sem fala; loops com "voz própria" (respiração, batimento, alarme) no máximo 0,15. Na dúvida, baixe o efeito, nunca a fala. O render normaliza o volume final do vídeo (`rendering.json`); ele não corrige o equilíbrio entre as faixas. Sem fala, nível de som apropriado à finalidade.

Planeje cada faixa paga com `path`, `role` e `prompt` antes da cotação; o motor deriva o prompt da operação e envia duração, loop e instrumental como parâmetros nativos. Use duração útil, volume audível e loop apenas quando apropriado. Use `end` para terminar no instante absoluto desejado e `source_start` para selecionar trecho; não corte nem repita falas. Para aquisição externa, declare os dados em `plan.acquisitions` (inclusive `attribution`, quando a licença pedir crédito); não confunda fonte gratuita com processamento sem custo.
