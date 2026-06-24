import logging

import httpx
from langchain_core.tools import tool

from src.config.settings import get_settings
from src.errors.exceptions import ExternalAPIError, ValidationError
from src.errors.handlers import tool_response, tool_safe
from src.tools.common import log_action

logger = logging.getLogger(__name__)


def _currency_not_found_message(base: str, target: str) -> str:
    return (
        f"Moeda não encontrada para {base}/{target}. "
        "Verifique os códigos ISO (ex.: USD, EUR, BRL) e informe as moedas corretas."
    )


def _is_currency_not_found(response: httpx.Response, target: str) -> bool:
    if response.status_code == 404:
        return True
    try:
        payload = response.json()
    except ValueError:
        return False
    if payload.get("status") == 404:
        return True
    if response.is_success:
        rates = payload.get("rates") or {}
        return target not in rates
    return False


@tool
@tool_safe("fx_quote")
def obter_cotacao_cambio(moeda_origem: str = "USD", moeda_destino: str = "BRL") -> str:
    """Obtém cotação de câmbio em tempo real via API Frankfurter.

    Args:
        moeda_origem: Código ISO da moeda de origem (ex: USD, EUR).
        moeda_destino: Código ISO da moeda de destino (ex: BRL).
    """
    settings = get_settings()
    base = moeda_origem.upper().strip()
    target = moeda_destino.upper().strip()
    url = f"{settings.frankfurter_base_url.rstrip('/')}/latest"
    params = {"from": base, "to": target}

    last_error: Exception | None = None
    for attempt in range(2):
        try:
            with httpx.Client(timeout=10.0, follow_redirects=True) as client:
                response = client.get(url, params=params)

            if _is_currency_not_found(response, target):
                message = _currency_not_found_message(base, target)
                log_action(
                    "fx_quote",
                    "failure",
                    {"base": base, "target": target, "reason": "currency_not_found"},
                    error_type="ValidationError",
                    error_message=message,
                )
                raise ValidationError(message)

            response.raise_for_status()
            payload = response.json()
            rate = payload["rates"].get(target)
            if rate is None:
                message = _currency_not_found_message(base, target)
                log_action(
                    "fx_quote",
                    "failure",
                    {"base": base, "target": target, "reason": "currency_not_found"},
                    error_type="ValidationError",
                    error_message=message,
                )
                raise ValidationError(message)

            data = {
                "base": base,
                "target": target,
                "rate": rate,
                "date": payload.get("date"),
            }
            log_action("fx_quote", "success", data)
            return tool_response(
                True,
                f"Cotação {base}/{target}: {rate} (referência {payload.get('date')}).",
                data,
            )
        except ValidationError:
            raise
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                message = _currency_not_found_message(base, target)
                log_action(
                    "fx_quote",
                    "failure",
                    {"base": base, "target": target, "reason": "currency_not_found"},
                    error_type="ValidationError",
                    error_message=message,
                )
                raise ValidationError(message) from exc
            last_error = exc
            logger.warning("Tentativa %d falhou na API FX: %s", attempt + 1, exc)
        except httpx.HTTPError as exc:
            last_error = exc
            logger.warning("Tentativa %d falhou na API FX: %s", attempt + 1, exc)

    log_action(
        "fx_quote",
        "failure",
        {"base": base, "target": target},
        error_type="ExternalAPIError",
        error_message=str(last_error),
    )
    raise ExternalAPIError(
        "Serviço de câmbio temporariamente indisponível. Tente novamente em instantes."
    )
