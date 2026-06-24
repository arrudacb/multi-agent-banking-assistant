import pytest

from src.tools.exchange import obter_cotacao_cambio


@pytest.mark.network
def test_frankfurter_usd_brl():
    result = obter_cotacao_cambio.invoke({"moeda_origem": "USD", "moeda_destino": "BRL"})
    assert "success" in result.lower() or "rate" in result.lower()
    assert "true" in result.lower() or "USD" in result
