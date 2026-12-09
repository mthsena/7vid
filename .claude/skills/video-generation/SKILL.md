---
name: video-generation
description: Anima imagens aprovadas com o modelo de vídeo fixo.
---
# video-generation

Image-to-video a partir da imagem aprovada, com os parâmetros nativos e o prompt efetivo de `plan` (integração: `engine/docs/provider.md`); todo som entra por `soundtrack`. Escolher clipes por necessidade narrativa e modo visual, não por quantidade universal. Descrever movimentos do sujeito e da câmera, não apenas zoom; pessoas com movimento natural e as mesmas regras de expressão e olhar da art-direction (`breathing hard, trembling hands, glancing toward the noise`), sem careta nem gesto teatral; proporção e duração vão nos parâmetros nativos, não no prompt. Inspecionar anatomia, movimento, identidade, continuidade, artefatos e duração; comparar o primeiro e o último quadro com a imagem aprovada (nota do modelo atual, Kling); o `duration_s` do `fetch` precisa cobrir a duração do visual. Extrair o último quadro para continuidade se útil (entra com `import --source local`).

Registre em cada visual `path`, `still`, `video_prompt` e duração; o prompt da operação é derivado do visual e a imagem de origem mantém o hash aprovado. Clipes externos não declaram `still` nem prompts de IA.
