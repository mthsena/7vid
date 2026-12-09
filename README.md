# 7VID — AI VIDEO PRODUCTION
**7 motivos. infinitas possibilidades.**  
Nunca foi tão fácil criar vídeos.

## Como funciona
Você conversa com o Claude Code e ele produz o vídeo inteiro: roteiro, voz, imagens, clipes, trilha, legenda, capa e kit de publicação. A geração paga (voz, imagem, vídeo, música e efeitos) é feita pela ElevenLabs. Mídia gratuita e licenciada vem da internet. Um motor local em Python e FFmpeg valida, monta e entrega.

Cada vídeo passa por sete etapas: briefing, estratégia, pré-produção, produção, pós-produção, revisão e entrega. Nada é pago sem a sua aprovação do roteiro e do orçamento, e nada é animado sem a aprovação do storyboard.

Os vídeos pertencem a **canais**. Cada canal tem a própria identidade:

```text
production/
└── meu-canal/
    ├── brandings/
    │   ├── branding.md       ← prompt do canal: ideia, público, tom, identidade visual (obrigatório)
    │   ├── assets/           ← mídia da marca; watermark.png vira marca d'água no vídeo
    │   └── bookends/         ← intro.mp4 e outro.mp4, abertura e encerramento (opcionais)
    └── episodes/
        └── meu-video/        ← cada produção: contrato, mídia e arquivos finais em outputs/
```

## Instalação
Funciona em macOS e Linux (no Windows, use o WSL).

1. **Claude Code:** siga https://claude.com/claude-code.
2. **uv** (gerencia o Python): `brew install uv` ou `curl -LsSf https://astral.sh/uv/install.sh | sh`.
3. **FFmpeg com libass** (necessário para gravar legenda e texto):
   - macOS: `brew install ffmpeg-full`, depois coloque-o no PATH: `echo 'export PATH="$(brew --prefix ffmpeg-full)/bin:$PATH"' >> ~/.zshrc`
   - Linux (Debian/Ubuntu): `sudo apt install ffmpeg`
4. **ElevenLabs:** o projeto já traz a conexão em `.mcp.json`. Na primeira vez, o Claude Code pede para você entrar na sua conta ElevenLabs.
5. Confira se está tudo certo: `uv run --project engine/scripts/python engine/scripts/python/vid.py --help`

As fontes das legendas e da capa são baixadas do Google Fonts na hora, por isso é preciso internet.

## Como usar
1. Peça ao Claude para criar o canal (ele roda `vid.py channel meu-canal`, que monta as pastas acima) e escreva com ele o `branding.md`. Se quiser, coloque `bookends/intro.mp4`, `bookends/outro.mp4` e `assets/watermark.png`. A pasta `production/` não vai para o git e pode ser limpa: a estrutura é sempre recriada igual.
2. Abra o Claude Code na pasta do 7VID e peça: *"criar vídeo para o canal meu-canal sobre [tema]"*.
3. Responda o que ele perguntar e aprove o roteiro, o orçamento e o storyboard.
4. O vídeo, a capa, a legenda e o `publishing.md` saem em `production/meu-canal/episodes/<vídeo>/outputs/`.

Outros pedidos: `continuar <canal>/<vídeo>`, `revisar`, `refazer cena`, `status`.

## Para quem mantém o projeto
- Regras e etapas: `.claude/CLAUDE.md` e `.claude/rules/`. Técnicas por etapa: `.claude/skills/`.
- Motor: `engine/scripts/python/` (comandos em `vid.py --help`). Contrato e configurações: `engine/configs/`. Protocolo com a ElevenLabs: `engine/docs/provider.md`.
- Testes, sem custo e com mídia sintética (o smoke usa o canal fixo `production/test/`):
  ```sh
  uv run --project engine/scripts/python python -m unittest discover -s engine/scripts/python/tests
  bash engine/scripts/shell/smoke.sh
  ```
- Plataforma web: 7Vid Server em `src/backend` (API, detalhes no README de lá) e 7Vid Studio em `src/frontend`. Tudo sobe junto com `docker compose up --build` na raiz.
- Histórico em `CHANGELOG.md`.
