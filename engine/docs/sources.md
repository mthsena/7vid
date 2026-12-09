# Referências
- https://elevenlabs.io/docs/eleven-creative/mcp — endpoint e capacidades MCP.
- https://elevenlabs.io/docs/overview/capabilities/text-to-speech — modelos de voz.
- https://elevenlabs.io/docs/eleven-creative/playground/sound-effects — variáveis de custo de efeitos.
- https://elevenlabs.io/pricing/api — consultar tarifas reais e condições do plano.
- Fontes de legenda, textos na tela e capa: Google Fonts (https://fonts.google.com), baixadas no render pela API css2 (`https://fonts.googleapis.com/css2?family=<família>:wght@400;700`, TTF estáticos) para `caches/fonts/` da produção; licenças abertas (OFL ou Apache) informadas na página de cada família.
- Parâmetros dos modelos: conferidos em 05/12/2026 com `creative_get_model_schema` no MCP autenticado e registrados em `engine/configs/models.json` (`native`); confirmar os schemas atuais antes de gerar (`engine/docs/provider.md`). O alinhamento vocal usa `media[].words` do resultado da geração (`creative_get_flow_run_status`).
