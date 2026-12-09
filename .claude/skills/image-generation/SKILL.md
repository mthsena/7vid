---
name: image-generation
description: Gera referências e imagens das cenas com o modelo ElevenLabs configurado.
---
# image-generation

Integração: `engine/docs/provider.md`. Verifique o enquadramento real. Referências validadas internamente antes das cenas; imagens do usuário entram como referência da geração (upload pelo MCP e `connect_from`). Notas do modelo atual (FLUX): descrever em positivo o que se quer; dizer o número de pessoas; evitar HUD/telas quando não desejados; nomes de planetas podem gerar vista do espaço; referência com expressão neutra evita copiar a expressão. Aguardar o estado terminal de cada geração. Baixar para `assets/images/` e conferir o `size` devolvido pelo `fetch`. Verificar continuidade no storyboard conforme a direção artística.

Naturalidade (técnica em art-direction), em inglês no prompt:
| Evitar | Usar |
|---|---|
| `eyes wide with fear`, `terrified`, `horrified` | `fear in his eyes`, `tense alert eyes, brows slightly drawn together` |
| `mouth open`, `screaming`, `gasping` | `lips slightly parted`, `jaw clenched`, `lips pressed together` |
| `crying hysterically`, `sobbing` | `eyes red and wet, holding back tears` |
| `shocked face`, `mouth agape` | `stunned, still face, eyes fixed on…` |
| `smiling`, `posing` em cena tensa | a emoção da cena com sinais físicos pequenos |
| braços para o alto, corpo contorcido | `shoulders tense`, `hand gripping…`, gesto pequeno e natural |

Descrever em cada pessoa a emoção no rosto, para onde olha e por quê, o gesto e a interação; em plano externo, `candid, unaware of the camera`. Finais úteis: `subtle, restrained, realistic facial expression, emotion shown through the eyes` e `candid documentary photo, natural unposed body language, authentic emotional expression`. Nomear o lugar e os detalhes locais (`a small apartment kitchen in São Paulo, Brazilian power outlets`) em vez de um cenário genérico.

Prompt por visual gerado em `visuals[].image_prompt`, não por cena; mídia externa não exige prompt. Descreva composição, luz, lente, quantidade de pessoas, gesto e referências na ordem usada pela ferramenta; adapte ao estilo. Referências têm seu prompt na própria operação.
