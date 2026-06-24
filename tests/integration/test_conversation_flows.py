"""Testes de conversa multi-turno via grafo + LLM."""

import pytest

from tests.integration.conversation_helpers import (
    CLIENTES,
    ai_texts,
    authenticate,
    get_limite_db,
    has_rate_in_text,
    infra_available,
    last_tool_status,
    last_turn_cards,
    new_thread,
    reset_ana,
    say,
    tool_names,
    tool_payloads,
)

pytestmark = [pytest.mark.integration, pytest.mark.llm]


@pytest.fixture(scope="module", autouse=True)
def check_infra():
    ok, reason = infra_available()
    if not ok:
        pytest.skip(reason)


@pytest.fixture(autouse=True)
def reset_ana_before_each():
    reset_ana()


@pytest.mark.timeout(180)
def test_fluxo_autenticacao_e_limite_ana():
    """Triagem → auth → crédito → consulta de limite."""
    thread = new_thread()
    ana = CLIENTES["ana"]

    state = authenticate(thread, ana)
    assert state.get("authenticated") is True
    assert state.get("customer_data", {}).get("nome") == ana["nome"]
    assert "validar_cliente" in tool_names(state)

    state = say(thread, "qual é o meu limite de crédito?")
    names = tool_names(state)

    assert state.get("authenticated") is True
    assert (
        "consultar_limite_credito" in names
        or "transfer_to_credito" in names
        or state.get("active_agent") == "credito"
    )

    # Após handoff encadeado, consulta pode ocorrer no mesmo turno
    if "consultar_limite_credito" in names:
        payloads_ok = any(
            p.get("success")
            for p in tool_payloads(state, "consultar_limite_credito")
        )
        cards = last_turn_cards(state)
        limite_card = next((c for c in cards if c.get("tipo") == "limite"), None)
        assert payloads_ok
        assert limite_card is not None
        assert "5.000" in limite_card.get("destaque", "")


@pytest.mark.timeout(180)
def test_fluxo_aumento_parcial_ana():
    """Auth → pedido 12k → oferta parcial pendente."""
    thread = new_thread()
    authenticate(thread, CLIENTES["ana"])

    state = say(thread, "quero aumentar meu limite para 12 mil")
    names = tool_names(state)

    assert "solicitar_aumento_limite" in names or state.get("active_agent") == "credito"
    status = last_tool_status(state, "solicitar_aumento_limite")
    if status:
        assert status == "pendente_parcial"
    else:
        # LLM pode precisar de turno extra após handoff
        state = say(thread, "quero aumentar meu limite para 12000")
        status = last_tool_status(state, "solicitar_aumento_limite")
        assert status == "pendente_parcial"

    cards = last_turn_cards(state)
    aumento = next((c for c in cards if c.get("tipo") == "aumento"), None)
    if aumento:
        assert aumento["status_badge"]["css_class"] == "badge-warning"

    assert get_limite_db(CLIENTES["ana"]["cpf"]) == 5000.0


@pytest.mark.timeout(180)
def test_fluxo_confirmar_parcial_ana():
    """Auth → 12k pendente → aceite → aprovado_parcial R$ 10.000."""
    thread = new_thread()
    ana = CLIENTES["ana"]
    authenticate(thread, ana)
    say(thread, "aumentar limite para 12 mil")

    state = say(thread, "sim, aceito o limite máximo")
    names = tool_names(state)

    assert (
        "confirmar_aumento_parcial" in names
        or last_tool_status(state, "confirmar_aumento_parcial") == "aprovado_parcial"
        or get_limite_db(ana["cpf"]) == 10000.0
    )
    assert get_limite_db(ana["cpf"]) == 10000.0
    cards = last_turn_cards(state)
    aumento = next((c for c in cards if c.get("tipo") == "aumento"), None)
    if aumento:
        assert "10.000" in str(aumento.get("destaque", "")) or any(
            "10.000" in str(v.get("valor", ""))
            for v in aumento.get("valores") or []
        )


@pytest.mark.timeout(180)
def test_fluxo_cambio_bruno():
    """Auth Bruno → cotação USD/BRL."""
    thread = new_thread()
    bruno = CLIENTES["bruno"]
    reset_ana()  # noop for bruno; ensure ana untouched

    authenticate(thread, bruno)
    state = say(thread, "qual é a cotação do dólar?")
    names = tool_names(state)
    text = ai_texts(state)

    assert (
        "obter_cotacao_cambio" in names
        or "transfer_to_cambio" in names
        or state.get("active_agent") == "cambio"
    )
    if "obter_cotacao_cambio" not in names and state.get("active_agent") != "cambio":
        state = say(thread, "USD para BRL")
        names = tool_names(state)
        text = ai_texts(state)

    assert "obter_cotacao_cambio" in names or has_rate_in_text(text)

    cards = last_turn_cards(state)
    cotacao = next((c for c in cards if c.get("tipo") == "cotacao"), None)
    if "obter_cotacao_cambio" in names:
        assert cotacao is not None
        assert cotacao.get("destaque") == "USD → BRL"


@pytest.mark.timeout(120)
def test_fluxo_auth_falha_data_incorreta():
    """CPF válido + data errada não autentica."""
    thread = new_thread()
    ana = CLIENTES["ana"]
    say(thread, "oi")
    say(thread, ana["cpf"])
    state = say(thread, "01/01/2000")

    assert state.get("authenticated") is not True
    assert state.get("auth_attempts", 0) >= 1
