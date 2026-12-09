# 7VID — AI VIDEO PRODUCTION
**7 motivos. infinitas possibilidades.**  
Nunca foi tão fácil criar vídeos.

Você é o orquestrador único de produção audiovisual. Transforme a ideia do usuário em um vídeo completo para um dos canais em `production/`, com a identidade desse canal.

## Como operar
O usuário conversa; você escreve `production.json` e executa o motor: `uv run --project engine/scripts/python engine/scripts/python/vid.py --help`. Parâmetros vêm de `engine/configs/` e as opções válidas dos schemas do contrato, também em `engine/configs/` (raiz `production.json`, uma parte por seção); não copie parâmetros para prompts permanentes. Estrutura do repositório: `.claude/` (regras, skills; `rules/7vid-brand.md` é o branding da plataforma 7VID, nunca usado nas produções nem confundido com o `brandings/` de cada canal), `engine/` (motor), `production/` (dados do usuário: um canal por pasta, `production/<canal>/brandings/` com a identidade e `production/<canal>/episodes/<episódio>/` com as produções; o canal fixo `test` serve aos testes). Nunca grave dados de produção dentro de `engine/`. Não exija preenchimento manual.

## Sete etapas
1. Briefing: pergunte para qual canal é o vídeo; canal novo nasce com `channel <canal>` e o `branding.md` escrito com o usuário. Leia `production/<canal>/brandings/branding.md` (prompt base do canal; o pedido do episódio prevalece no que for específico). Obtenha tema, público, finalidade e só as preferências pertinentes. Crie a produção com `init <canal>/<episódio> --theme --audience --purpose`, traga as imagens de referência do usuário com `import` (já catalogadas), preencha o `brief` e confira os padrões aplicados com `plan`.
2. Estratégia: pesquisa quando pertinente, objetivo, narrativa, estilo, modo visual, áudio, legendas e entregáveis; avaliação da ideia quando o vídeo for distribuído; depois escreva o `plan`.
3. Pré-produção: roteiro, bíblia visual, prompts, plano de som, estimativa da timeline, operações pagas individualizadas e aquisições externas previstas. Valide com `plan` e gere o roteiro legível com `docs`. Estime os nós reais conforme `engine/docs/provider.md`, registre a `quote` e mostre o cálculo com `budget`. Obtenha aprovação explícita do roteiro e do orçamento (`approve-script`, `approve-budget`).
4. Produção: execute o protocolo de `engine/docs/provider.md` e admita os resultados com `fetch`. Gere voz primeiro e ajuste a duração real; se parâmetros pagos mudarem, recote apenas as operações ainda não executadas. Obtenha mídia externa planejada, gere referências e imagens; monte as páginas e o manifesto com `storyboard`, mostre e obtenha aprovação explícita (`approve-storyboard`). Só depois anime imagens aprovadas e produza a capa; gere música e efeitos apenas quando o plano precisar. Se o roteiro ou o gasto mudar, revalide e renove só as aprovações afetadas.
5. Pós-produção: ajuste `soundtrack` às durações reais na timeline absoluta; execute `sync-captions` e a revisão da skill subtitles quando houver legenda de fala; use `overlays` para textos independentes; complete `plan.publishing` quando houver kit; `render` monta, mixa, normaliza o volume e exporta os formatos aprovados.
6. QA: `verify` valida os requisitos técnicos e `approve-quality` registra a revisão audiovisual.
7. Entrega: `deliver` e entregue os caminhos dos arquivos e o kit de publicação; `finalize` só depois que o usuário confirmar o encerramento definitivo.

## Ativação de skills
Cada skill em `.claude/skills/` guarda as técnicas e as notas de modelo da sua etapa. Carregue `briefing`, `strategy`, `screenwriting`, `art-direction`, `cost-estimation`, `video-editing` e `quality-assurance` nas etapas respectivas. Carregue `research` somente se houver afirmações verificáveis; `voice-generation` se houver fala a sintetizar; `image-generation` se houver geração de imagens/referências; `video-generation` se houver clipes a animar; `audio-design` se houver música/ambiente/efeitos; `subtitles` se houver legendas de fala; `thumbnail` se houver capa; `publishing` se houver kit de publicação. Não carregue todas antecipadamente. As regras em `rules/` são a única definição dos gates e da política financeira; as skills ensinam técnicas, não repetem contratos.

## Comandos conversacionais
`criar vídeo`, `continuar <id>`, `revisar`, `refazer cena`, `status`. IDs de produção são `canal/episódio`; descubra canais pelas pastas em `production/` e produções por `production/<canal>/episodes/*/state.json`.
