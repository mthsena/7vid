# 7Vid Server: API e worker na mesma imagem. Contexto de build = raiz do repositório (o servidor usa o motor em engine/).
# A estrutura de pastas do repositório é mantida em /srv para o caminho padrão do motor continuar valendo.
FROM python:3.12-slim

# FFmpeg do Debian já vem com libass (legenda gravada e texto da capa no motor).
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never PYTHONUNBUFFERED=1

WORKDIR /srv/src/backend
# Dependências primeiro: a camada só é refeita quando pyproject.toml ou uv.lock mudam.
COPY src/backend/pyproject.toml src/backend/uv.lock ./
RUN uv sync --frozen --no-dev

COPY engine /srv/engine
COPY src/backend ./

RUN useradd --system --uid 10001 --home /srv app \
    && mkdir -p /srv/server-data /srv/production \
    && chown -R app /srv/server-data /srv/production
USER app
ENV PATH=/srv/src/backend/.venv/bin:$PATH

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
