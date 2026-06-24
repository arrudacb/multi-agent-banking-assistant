import json
from unittest.mock import MagicMock, patch

import httpx
import pytest

from src.tools.exchange import obter_cotacao_cambio


def _mock_response(status_code: int, payload: dict | None = None) -> MagicMock:
    response = MagicMock()
    response.status_code = status_code
    response.is_success = 200 <= status_code < 300
    response.json.return_value = payload or {}
    if status_code >= 400:
        response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error",
            request=MagicMock(),
            response=response,
        )
    else:
        response.raise_for_status.return_value = None
    return response


@pytest.mark.unit
@patch("src.tools.exchange.httpx.Client")
def test_invalid_currency_returns_not_found_message(mock_client_cls):
    client = MagicMock()
    mock_client_cls.return_value.__enter__.return_value = client
    client.get.return_value = _mock_response(404, {"status": 404, "message": "not found"})

    result = obter_cotacao_cambio.invoke({"moeda_origem": "IEN", "moeda_destino": "BRL"})
    payload = json.loads(result)

    assert payload["success"] is False
    assert "Moeda não encontrada" in payload["message"]
    assert "IEN/BRL" in payload["message"]
    assert "indisponível" not in payload["message"].lower()
    client.get.assert_called_once()


@pytest.mark.unit
@patch("src.tools.exchange.httpx.Client")
def test_service_unavailable_on_server_error(mock_client_cls):
    client = MagicMock()
    mock_client_cls.return_value.__enter__.return_value = client
    client.get.return_value = _mock_response(503)

    result = obter_cotacao_cambio.invoke({"moeda_origem": "USD", "moeda_destino": "BRL"})
    payload = json.loads(result)

    assert payload["success"] is False
    assert "indisponível" in payload["message"].lower()
    assert client.get.call_count == 2


@pytest.mark.unit
@patch("src.tools.exchange.httpx.Client")
def test_valid_quote(mock_client_cls):
    client = MagicMock()
    mock_client_cls.return_value.__enter__.return_value = client
    client.get.return_value = _mock_response(
        200,
        {"base": "USD", "date": "2026-06-23", "rates": {"BRL": 5.17}},
    )

    result = obter_cotacao_cambio.invoke({"moeda_origem": "USD", "moeda_destino": "BRL"})
    payload = json.loads(result)

    assert payload["success"] is True
    assert payload["data"]["rate"] == 5.17
