# Changelog

## Não publicado
- Capa aceita `thumbnail_style.size` (small, medium, large, xlarge) para a altura da letra; `xlarge` é o dobro de `medium`, o tamanho anterior e padrão. O contorno do texto da capa ficou mais grosso (7% da letra): com o fino, apareciam frestas entre contorno e sombra em letras grandes.
- Downloads do motor (`fetch` de aquisições e fontes) enviam o User-Agent `7vid`: Wikimedia Commons e Pexels recusavam o padrão do Python com 403.
- O arquivo de legenda (`formats.subtitle`) sai sempre que há legenda, também quando ela é gravada no vídeo.
- Aviso de IA do `publishing.md` sem erro de concordância ("Gerado por IA neste vídeo: voz.").
- Render padroniza primárias e transferência de cor (BT.709) e posição do croma em todo visual: cena com imagem e clipe mudava essas propriedades no meio e o FFmpeg 9 cortava o vídeo nas transições.
- Visual de clipe aceita `source_start`: o trecho usado começa nesse segundo do arquivo (render, storyboard e validação de duração).
