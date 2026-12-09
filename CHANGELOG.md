# Changelog

## Não publicado
- 7Vid Studio (`src/frontend`, `seven-vid-studio`): React + TypeScript + shadcn/Tailwind, vidro escuro com animações (respeita "reduzir movimento"), pt-BR/en-US/es-ES. Landing page, login Google, painel com gráficos, criação de vídeo pelo schema do brief (galerias dos 6 modelos de legenda e de capa, texto de narração opcional, legenda gravada e/ou em arquivo), lista e detalhe dos vídeos (etapas, aprovações com estimativa de créditos, retomar de onde parou), projetos e créditos. Modo demonstração com servidor simulado e navegador de telas para testar sem backend.
- Docker: serviço `studio` (nginx em http://localhost:8080, encaminha `/api` para a API); a porta 8000 da API só abre nesta máquina e o IP real do cliente chega pelo proxy.
- 7Vid Server: retorno do Stripe vai para `/app/credits?checkout=success|cancel`, a rota do Studio.
- Docker: `docker-compose.yml` na raiz sobe PostgreSQL, RabbitMQ, migrações, API e worker do 7Vid Server com um comando; imagem em `src/backend/Dockerfile` (com FFmpeg e o motor).
- 7Vid Server (`src/backend`, `seven-vid-server`): API FastAPI com login Google, sessões revogáveis, controle de dispositivos, projetos, vídeos, créditos, Stripe (pacotes de 5.000, 10.000 e 20.000 em USD), painel, avisos e fila RabbitMQ com pipeline retomável. Usa o motor do 7VID para validar o brief; a orquestração dos passos ainda não está ligada.
- Modelos de legenda e capa: `engine/configs/presets.json` (6 de cada, os estilos mais usados) com schema próprio (`presets.schema.json`, que reaproveita as definições do brief). O brief escolhe com `subtitles.preset` e `thumbnail_style.preset`; o campo informado vence o modelo, e o modelo vence o padrão.
- Legenda: gravar no vídeo (`burn_in`) e exportar arquivo (`subtitles.file`) são escolhas independentes; com legenda ligada, ao menos uma.
- Texto da narração opcional (`brief.narration_text`): sem texto, o roteiro escreve; com texto, as falas reproduzem exatamente o texto enviado (formas faladas por extenso via `display`) e o `plan` recusa divergência.
- Narração só por síntese de IA: saíram `import --speech-id` e `speech_text` do catálogo; `--words` só no `fetch` de IA e fala com origem diferente de `ai` é recusada.
- Capa aceita `thumbnail_style.size` (small, medium, large, xlarge) para a altura da letra; `xlarge` é o dobro de `medium`, o tamanho anterior e padrão. O contorno do texto da capa ficou mais grosso (7% da letra): com o fino, apareciam frestas entre contorno e sombra em letras grandes.
- Downloads do motor (`fetch` de aquisições e fontes) enviam o User-Agent `7vid`: Wikimedia Commons e Pexels recusavam o padrão do Python com 403.
- Aviso de IA do `publishing.md` sem erro de concordância ("Gerado por IA neste vídeo: voz.").
- Render padroniza primárias e transferência de cor (BT.709) e posição do croma em todo visual: cena com imagem e clipe mudava essas propriedades no meio e o FFmpeg 9 cortava o vídeo nas transições.
- Visual de clipe aceita `source_start`: o trecho usado começa nesse segundo do arquivo (render, storyboard e validação de duração).
