"""Erros da API: código estável para o frontend + mensagem no idioma do cliente (Accept-Language)."""

from fastapi import Request
from fastapi.responses import JSONResponse

LOCALES = ("pt-BR", "en-US", "es-ES")

MESSAGES: dict[str, dict[str, str]] = {
    "unauthenticated": {
        "pt-BR": "Faça login para continuar.",
        "en-US": "Sign in to continue.",
        "es-ES": "Inicia sesión para continuar.",
    },
    "invalid_google_token": {
        "pt-BR": "Não foi possível confirmar o login com o Google.",
        "en-US": "We couldn't verify your Google sign-in.",
        "es-ES": "No pudimos verificar el inicio de sesión con Google.",
    },
    "account_blocked": {
        "pt-BR": "Esta conta está bloqueada. Fale com o suporte.",
        "en-US": "This account is blocked. Please contact support.",
        "es-ES": "Esta cuenta está bloqueada. Contacta con soporte.",
    },
    "device_limit": {
        "pt-BR": "Limite de contas novas neste dispositivo ou rede atingido.",
        "en-US": "Too many new accounts from this device or network.",
        "es-ES": "Se alcanzó el límite de cuentas nuevas en este dispositivo o red.",
    },
    "device_required": {
        "pt-BR": "Identificador do dispositivo ausente.",
        "en-US": "Missing device identifier.",
        "es-ES": "Falta el identificador del dispositivo.",
    },
    "not_found": {
        "pt-BR": "Não encontrado.",
        "en-US": "Not found.",
        "es-ES": "No encontrado.",
    },
    "project_name_taken": {
        "pt-BR": "Você já tem um projeto com esse nome.",
        "en-US": "You already have a project with this name.",
        "es-ES": "Ya tienes un proyecto con ese nombre.",
    },
    "project_not_empty": {
        "pt-BR": "O projeto tem vídeos em produção; aguarde terminarem para excluir.",
        "en-US": "This project has videos in production; wait for them to finish before deleting.",
        "es-ES": "El proyecto tiene vídeos en producción; espera a que terminen para eliminarlo.",
    },
    "invalid_brief": {
        "pt-BR": "Configuração do vídeo inválida: {detail}",
        "en-US": "Invalid video settings: {detail}",
        "es-ES": "Configuración del vídeo no válida: {detail}",
    },
    "video_busy": {
        "pt-BR": "Este vídeo já está em produção.",
        "en-US": "This video is already being produced.",
        "es-ES": "Este vídeo ya está en producción.",
    },
    "video_not_editable": {
        "pt-BR": "Só dá para editar a configuração antes de enviar o vídeo para produção.",
        "en-US": "Settings can only be edited before the video is sent to production.",
        "es-ES": "Solo se puede editar la configuración antes de enviar el vídeo a producción.",
    },
    "nothing_to_approve": {
        "pt-BR": "Não há aprovação pendente nesta etapa.",
        "en-US": "There's no pending approval for this step.",
        "es-ES": "No hay ninguna aprobación pendiente en esta etapa.",
    },
    "not_retryable": {
        "pt-BR": "Só vídeos com falha podem ser retomados.",
        "en-US": "Only failed videos can be resumed.",
        "es-ES": "Solo los vídeos con error se pueden reanudar.",
    },
    "retry_limit": {
        "pt-BR": "Esta etapa falhou várias vezes; nossa equipe precisa revisar antes de uma nova tentativa.",
        "en-US": "This step failed several times; our team needs to review it before another attempt.",
        "es-ES": "Esta etapa falló varias veces; nuestro equipo debe revisarla antes de otro intento.",
    },
    "insufficient_credits": {
        "pt-BR": "Créditos insuficientes para a estimativa deste vídeo.",
        "en-US": "Not enough credits for this video's estimate.",
        "es-ES": "Créditos insuficientes para la estimación de este vídeo.",
    },
    "invalid_package": {
        "pt-BR": "Pacote de créditos inválido.",
        "en-US": "Invalid credit package.",
        "es-ES": "Paquete de créditos no válido.",
    },
    "payments_unavailable": {
        "pt-BR": "Pagamentos indisponíveis no momento.",
        "en-US": "Payments are unavailable right now.",
        "es-ES": "Los pagos no están disponibles en este momento.",
    },
    "invalid_webhook": {
        "pt-BR": "Assinatura do webhook inválida.",
        "en-US": "Invalid webhook signature.",
        "es-ES": "Firma del webhook no válida.",
    },
}


class AppError(Exception):
    def __init__(self, code: str, status: int = 400, **params: str) -> None:
        super().__init__(code)
        self.code, self.status, self.params = code, status, params


def pick_locale(header: str | None) -> str:
    """Primeiro idioma do Accept-Language que o 7Vid fala (pt, en, es casam com a variante oferecida)."""
    for part in (header or "").split(","):
        tag = part.split(";")[0].strip().lower()
        for loc in LOCALES:
            if tag == loc.lower() or tag.split("-")[0] == loc[:2]:
                return loc
    return "pt-BR"


def message(code: str, locale: str, **params: str) -> str:
    text = MESSAGES.get(code, {}).get(locale) or MESSAGES.get(code, {}).get("pt-BR") or code
    return text.format(**params) if params else text


async def app_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)
    locale = pick_locale(request.headers.get("accept-language"))
    return JSONResponse(
        status_code=exc.status,
        content={"error": {"code": exc.code, "message": message(exc.code, locale, **exc.params)}},
    )
