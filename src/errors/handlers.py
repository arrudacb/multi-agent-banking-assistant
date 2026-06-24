import json
import logging
from functools import wraps
from typing import Any, Callable

from sqlalchemy.exc import SQLAlchemyError

from src.errors.exceptions import (
    AuthError,
    BancoAgilError,
    DatabaseError,
    ExternalAPIError,
    ValidationError,
)

logger = logging.getLogger(__name__)


def tool_response(success: bool, message: str, data: dict | None = None) -> str:
    return json.dumps({"success": success, "message": message, "data": data or {}}, ensure_ascii=False)


def map_exception(exc: Exception) -> BancoAgilError:
    if isinstance(exc, BancoAgilError):
        return exc
    if isinstance(exc, SQLAlchemyError):
        return DatabaseError("Erro ao acessar o banco de dados. Tente novamente em instantes.")
    if isinstance(exc, ValueError):
        return ValidationError(str(exc))
    logger.exception("Erro inesperado: %s", exc)
    return DatabaseError("Ocorreu um erro inesperado. Por favor, tente novamente.")


def tool_safe(action_type: str) -> Callable:
    """Decorator that catches exceptions in tools and returns JSON error responses."""

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> str:
            try:
                return func(*args, **kwargs)
            except BancoAgilError as exc:
                logger.warning("Tool %s: %s", func.__name__, exc.message)
                return tool_response(False, exc.message, {"error_type": type(exc).__name__, "action_type": action_type})
            except Exception as exc:
                mapped = map_exception(exc)
                logger.exception("Tool %s falhou", func.__name__)
                return tool_response(
                    False,
                    mapped.message,
                    {"error_type": type(mapped).__name__, "action_type": action_type},
                )

        return wrapper

    return decorator


def build_error_state(error: BancoAgilError) -> dict:
    return {
        "last_error": {
            "type": type(error).__name__,
            "message": error.message,
            "recoverable": error.recoverable,
            "fatal": error.fatal,
        }
    }


ERROR_MESSAGES = {
    "AuthError": "Não foi possível validar seus dados. Verifique CPF e data de nascimento.",
    "DatabaseError": "Estamos com instabilidade no sistema. Tente novamente em alguns instantes.",
    "ExternalAPIError": "Serviço externo temporariamente indisponível. Tente mais tarde.",
    "ValidationError": "Alguns dados informados estão incorretos. Por favor, revise e tente novamente.",
    "AgentGuardError": "Precisamos confirmar sua identidade antes de continuar.",
    "LLMError": (
        "O assistente de IA está temporariamente indisponível. "
        "Verifique OPENAI_API_KEY, OPENAI_BASE_URL e OPENAI_MODEL no .env."
    ),
    "NotFoundError": (
        "Modelo de IA não encontrado. Verifique OPENAI_MODEL no .env "
        "(ex.: deepseek-chat)."
    ),
}
