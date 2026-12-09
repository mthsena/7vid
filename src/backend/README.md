# 7Vid Server (`seven-vid-server`)

API do 7VID: contas (login Google), sessões e dispositivos, projetos, vídeos, créditos, pagamento (Stripe) e a fila de
produção (RabbitMQ). O frontend é o **7Vid Studio** (`src/frontend`, `seven-vid-studio`).

As regras de produção não são reescritas aqui: o servidor importa o motor do 7VID (`engine/scripts/python/core`) para
validar o brief, aplicar padrões e modelos (`engine/configs/brief.json`, `presets.json`) e, nas próximas etapas, montar
o vídeo.

## Rodar tudo com Docker

Na raiz do repositório, um comando sobe PostgreSQL, RabbitMQ, as migrações, a API e o worker:

```bash
cp src/backend/.env.example src/backend/.env   # preencha Google, Stripe etc.
docker compose up --build                      # API em http://localhost:8000 (documentação em /docs)
```

## Rodar sem Docker (desenvolvimento do servidor)

Requisitos: [uv](https://docs.astral.sh/uv/), PostgreSQL, RabbitMQ (`docker compose up -d postgres rabbitmq` na raiz
serve) e FFmpeg com libass (motor).

```bash
cd src/backend
cp .env.example .env
uv sync
uv run alembic upgrade head   # cria as tabelas
uv run uvicorn app.main:app --reload   # API em http://localhost:8000 (documentação em /docs)
uv run python -m app.worker            # worker da fila, em outro terminal
```

Testes e qualidade (sem rede nem custo: SQLite, fila em memória, Google e Stripe simulados):

```bash
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

## Endpoints (`/api`)

| Área | Rotas |
|---|---|
| Conta | `POST /auth/google` (ID token do Google + cabeçalho `X-Device-Id`), `GET/PATCH /auth/me`, `POST /auth/signout`, `POST /auth/signout-all` |
| Projetos | `GET/POST /projects`, `PATCH/DELETE /projects/{id}` |
| Vídeos | `GET/POST /videos`, `GET/PATCH/DELETE /videos/{id}`, `POST /videos/{id}/generate`, `/approve`, `/retry` |
| Criação | `GET /catalog/brief` (schema, opções e modelos), `POST /catalog/brief/preview` (brief efetivo) |
| Créditos | `GET /billing/packages`, `GET /billing/balance`, `POST /billing/checkout`, `POST /billing/webhook` (Stripe) |
| Painel | `GET /dashboard` (totais, status, série diária, vídeos por projeto) |
| Avisos | `GET /notifications`, `POST /notifications/{id}/read`, `POST /notifications/read-all` |

Erros sempre como `{"error": {"code", "message"}}`, com a mensagem em pt-BR, en-US ou es-ES conforme `Accept-Language`.

## Regras implementadas

- **Sessão:** token aleatório em cookie httpOnly (web) ou `Authorization: Bearer` (app; vem em `X-Session-Token` no
  login). O banco guarda só o hash; sair revoga no servidor.
- **Antiabuso:** cada login exige `X-Device-Id` (identificador estável gerado no aparelho; guardado só como hash).
  Contas novas por dispositivo e por IP têm limite numa janela (`SEVENVID_MAX_ACCOUNTS_*`). Navegadores não dão acesso
  a IMEI; no app iOS, usar identifierForVendor com App Attest/DeviceCheck.
- **Créditos:** razão de lançamentos (saldo = soma). Plataforma livre por enquanto (`SEVENVID_CREDITS_ENFORCED=false`,
  sem créditos de cadastro); o consumo real de cada passo pago fica registrado em `job_steps.cost_credits` e
  `videos.spent_credits` para medir o custo e definir o preço.
- **Stripe:** pacotes de 5.000, 10.000 e 20.000 créditos, preços em USD cadastrados no Stripe (`SEVENVID_STRIPE_PRICES`);
  ligue o Adaptive Pricing no painel para cobrar na moeda local. O crédito entra só pelo webhook assinado, uma vez por
  checkout (reenvios não duplicam).
- **Produção:** `generate` põe o vídeo na fila e o cliente acompanha pelo status e pelos avisos. O pipeline segue as
  etapas do 7VID e para em dois gates: roteiro + estimativa de créditos (sempre marcada como estimativa) e storyboard.
  Nada pago roda antes da aprovação.
- **Falhas sem gasto à toa:** cada passo é um ponto de controle. A retomada (`retry`) continua do passo que falhou,
  sem refazer nem cobrar os concluídos. Passo pago grava o ID remoto antes de esperar o resultado; se cair no meio, a
  retomada consulta o fornecedor em vez de gerar de novo. Cada passo tem no máximo 3 tentativas. Mensagens duplicadas
  são ignoradas, e o worker republica jobs travados (lease vencido) ou que não chegaram à fila.

## Pendente

Os passos do pipeline (estratégia, roteiro, estimativa, voz, imagens, storyboard, animação, capa, áudio, legendas,
render, QA e entrega) ainda não estão ligados à API da Claude (orquestração, modelo `claude-opus-5-5`) nem à API da
ElevenLabs: hoje o job falha com `orchestration_unavailable`. Também faltam upload de imagens de referência, marca
d'água e abertura/encerramento, armazenamento dos arquivos finais e o login Apple.
