"""Configuração por variáveis de ambiente (prefixo SEVENVID_); valores de exemplo em .env.example."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO = Path(__file__).resolve().parents[3]  # raiz do repositório 7vid


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SEVENVID_", env_file=".env", extra="ignore")

    environment: str = "development"  # development | production
    database_url: str = "postgresql+asyncpg://sevenvid:sevenvid@localhost:5432/sevenvid"
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    queue_name: str = "sevenvid.video_jobs"
    frontend_url: str = "http://localhost:5173"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    # Motor 7VID (regras, schemas e montagem) e pasta dos dados de produção do servidor.
    engine_dir: Path = REPO / "engine" / "scripts" / "python"
    data_dir: Path = REPO / "server-data"

    # Sessão: token opaco no cookie httpOnly; só o hash fica no banco.
    session_cookie: str = "sevenvid_session"
    session_days: int = 30
    cookie_secure: bool = True

    google_client_ids: list[str] = Field(default_factory=list)  # IDs OAuth aceitos (web, iOS, Android)

    # Créditos: a plataforma está livre enquanto o custo real é medido (sem cobrança nem saldo exigido).
    credits_enforced: bool = False
    signup_credits: int = 0

    # Antiabuso: contas novas por dispositivo e por IP numa janela; 0 desliga o limite.
    max_accounts_per_device: int = 2
    max_accounts_per_ip: int = 5
    abuse_window_days: int = 30

    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    # Pacote de créditos → Price do Stripe (USD; o Checkout converte para a moeda local com Adaptive Pricing).
    stripe_prices: dict[int, str] = Field(default_factory=dict)

    anthropic_model: str = "claude-opus-5-5"  # orquestração criativa (roteiro, prompts, kit)

    job_lease_seconds: int = 900  # job em execução sem sinal de vida por mais que isso pode ser retomado

    @property
    def credit_packages(self) -> tuple[int, ...]:
        return (5000, 10000, 20000)


@lru_cache
def settings() -> Settings:
    return Settings()
