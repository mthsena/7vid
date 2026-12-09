# Relatório de testes — 7VID 1.0.0

## Evidências locais (05/12/2026)

| Teste | Resultado |
|---|---|
| `python -m unittest discover -s tests` (em `engine/scripts/python`) | 103/103 aprovados (07/12/2026; o teste de fontes e as legendas gravadas baixam do Google Fonts e exigem internet) |
| Abertura e encerramento (07/12/2026) | Sem arquivos, nada muda; com abertura com áudio (320×240, 25 fps) e encerramento sem áudio (100×200), o vídeo final tem a duração e os quadros somados, volume no alvo, termina no encerramento, a legenda SRT começa depois da abertura, o segundo capítulo é deslocado e a duração pedida conta as vinhetas |
| Fontes do Google Fonts (07/12/2026) | Inter, Montserrat e Poppins com regular e bold; Bebas Neue só regular; cache reaproveitado e baixado de novo quando limpo; família inexistente e nome inválido recusados |
| Smoke MP4 horizontal (`engine/scripts/shell/smoke.sh`): init, import, orçamento, storyboard, render com capa em destaque de caixa, verificação, QA, entrega, revisão local, encerramento e bloqueio de novo render | Aprovado; a produção temporária é removida ao final |
| Schema em partes × schema único anterior | 4.179 documentos: mesmo veredito em todas as validações |
| Schema corrigido × schema em partes | 4.165 documentos: só mudam o `prompt` obrigatório na leitura do nó e os limites de resolução e duração, que passaram a `models.json` e são recusados pelo `plan` com mensagem própria |
| Reformatação dos módulos Python | Árvore sintática idêntica à anterior em todos os módulos (passo separado das correções) |
| Contrato MCP | Parâmetros nativos de cada capacidade com os limites de `models.json`, áudio desativado, instrumental/loop, referências, leitura do nó (números pelo valor, campos extras congelados) e alteração após cotação |
| Chamadas pagas | Reserva, cobrança, `release` de execução não realizada e ID remoto único na instalação, inclusive entre produções; crédito a R$ 0 só com orçamento de plano gratuito |
| Admissão | `import` e `fetch` catalogam o arquivo: cliente, local, IA a partir da operação reconciliada e aquisição com atribuição; fala com tempos originais; redirecionamento não HTTPS recusado |
| Orçamento | Orçamento substituído lança só os gastos reais; o custo operacional entra na entrega |
| Legendas | Arquivo no formato pedido sempre, também com legenda gravada no vídeo (WebM vertical com clipe, áudio e VTT) |
| Modelos de legenda e capa | Os nove modelos completos e coerentes com o schema; palavras por bloco no `sync-captions` e recusa de legenda sincronizada com outro modelo; permanência entre blocos; karaokê em caixa (caixa por palavra falada), revelação e faixa única; destaque da capa em cor e em caixa, com recusa de trecho ausente e de divergência com o brief; capa renderizada em 1:1. Inspeção visual das nove prévias e da capa feita em 05/12/2026 |
| Edição, volume e kit (06/12/2026) | Blocos sem artigo ou preposição no fim e `display` com tempos; render com os 11 efeitos e as 9 transições novas; trilha baixa normalizada dentro da tolerância; kit com títulos, capítulos, aviso de IA, arquivos e avaliação, recusado quando alterado; posição, cor automática e limite de tamanho da capa; prévia catalogada para cada opção visual e voz; caixa de destaque arredondada, só na palavra marcada |
| Timeline de 60 s / 12 cenas | Aprovada na suíte local em resolução reduzida |
| Atribuições | A atribuição da aquisição chega ao texto de créditos; a exportação de `credits.txt` não foi testada ponta a ponta |
| Catálogo | 14 amostras por idioma (pt-BR, en-US e es-ES) conferidas por SHA-256 na suíte; nenhum voice_id repete entre idiomas |

## Estimativa de nós dependentes no MCP (05/12/2026)

Flow de teste autorizado pelo operador, com nós nunca executados: seis chamadas `creative_run_flow_nodes` com `estimate_only=true` e `generations_count=1`. Todas responderam "nothing was generated and nothing was charged"; os nós seguiram `not_run` e o saldo de créditos não mudou. São leituras reais da data, não tarifas: cada cotação estima de novo.

| Nó (16:9) | Sem conexão | Ligado a um `flux-3-image` 1K sem resultado | Diferença |
|---|---|---|---|
| `flux-3-image` 1K (porta `images`) | 290,85 créditos, 40 s | 581,70 créditos, 80 s | 290,85 créditos, 40 s |
| `bytedance-seedream-5-pro` 2K (porta `images`) | 818,02 créditos, 60 s | 1.108,87 créditos, 100 s | 290,85 créditos, 40 s |
| `kling-3-pro` 1080p, 5 s, sem áudio (porta `start_frame`) | 3.393,26 créditos, 150 s | 3.684,11 créditos, 190 s | 290,85 créditos, 40 s |

Com o ancestral sem resultado, a estimativa do dependente soma a cadeia; a diferença é exatamente a estimativa do ancestral sozinho (`provider.md`, passo 3).

## Amostras de voz en-US e es-ES no MCP (06/12/2026 UTC)

Gerações reais aprovadas pelo operador, uma por voz (`generations_count=1`), com `eleven_multilingual_v2` e o texto de `catalog.json` → `sample_text`.

| Lote | Amostras | Estimativa | Queda do saldo da conta |
|---|---|---|---|
| en-US (448 caracteres) | 14 | 6.272 créditos (448 cada) | 6.272 créditos |
| es-ES (495 caracteres) | 14 | 6.930 créditos (495 cada) | 6.930 créditos |

Estimativa e cobrança coincidiram: 1 crédito por caractere, sem arredondamento. A estimativa por nó revelou duas vozes da biblioteca com tarifa 2,25 vezes maior (1.113,75 créditos para o mesmo texto); ficaram fora do catálogo. Conferência técnica de cada áudio: MP3, duração igual à informada pela API e todas as palavras do texto nos tempos devolvidos. Não há audição humana registrada.

## Primeira produção real (06/12/2026)

Produção de 198,6 s com 11 falas (`eleven_multilingual_v2`), 25 imagens (`flux-3-image` 1K, duas referências e 23 cenas), 3 clipes (`kling-3-pro` 1080p, 5 s, sem áudio) e capa (`bytedance-seedream-5-pro` 2K), cada operação com reserva, cobrança e admissão.

| Capacidade | Estimativa por nó | Cobrança (`price.credits`) | Mídia |
|---|---|---|---|
| Fala | 1 crédito por caractere | igual | MP3 com `words` |
| Imagem dependente, ancestral já gerado | 290,88 | 290,88 | PNG 1360×768 em `master_url` (`url` é prévia WebP) |
| Clipe com `start_frame` já gerado | 3.393,6 | 3.393,6 | MP4 1916×1080, 5,042 s, marcado `bt470bg`/tv |
| Capa com referência já gerada | 818,1 | 818,1 | PNG 2048×1152 |

Depois que o ancestral gera, a reestimativa do dependente cai para o custo próprio (`provider.md`, passo 5). O total cobrado foi 20.531,9 créditos, igual à soma das estimativas. O uso informado pela conta pode atrasar em relação às cobranças já reconciliadas. A primeira montagem revelou dois defeitos na junção das cenas, corrigidos com teste (CHANGELOG). Revisão final por quadros e medição de volume, sem audição humana registrada.

## Limites

Nos testes locais, respostas de nó, preços e cobranças são simulados; nenhuma compra ou geração paga é executada. No MCP autenticado, além das seções anteriores, houve consultas de leitura (tipos de nó, schemas dos seis modelos registrados em `models.json` e o flow das amostras pt-BR, com seu nó e o resultado da execução). A reserva verifica a leitura fornecida pelo operador; não autentica o nó remoto nem impede chamadas diretas. Nem todas as combinações de mídia foram testadas.
