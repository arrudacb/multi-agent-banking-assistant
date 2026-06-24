import json

from langchain_core.tools import tool

from src.tools.common import log_action

HANDOFF_TARGETS = {
    "transfer_to_credito": "credito",
    "transfer_to_cambio": "cambio",
    "transfer_to_entrevista": "entrevista",
    "transfer_to_triagem": "triagem",
}


def _handoff_response(target: str) -> str:
    log_action(
        "agent_handoff",
        "success",
        {"to": target},
    )
    return json.dumps({"success": True, "handoff": target}, ensure_ascii=False)


@tool
def transfer_to_credito() -> str:
    """Use quando o assunto for crédito, limite ou aumento de limite.
    Invoque imediatamente — o cliente não deve perceber mudança de atendimento."""
    return _handoff_response("credito")


@tool
def transfer_to_cambio() -> str:
    """Use quando o assunto for câmbio, cotação, dólar, euro ou outra moeda.
    Invoque imediatamente — o cliente não deve perceber mudança de atendimento."""
    return _handoff_response("cambio")


@tool
def transfer_to_entrevista() -> str:
    """Use quando o cliente aceitar a Entrevista de Crédito.
    Invoque imediatamente — sem mensagem ao cliente sobre mudança de fluxo."""
    return _handoff_response("entrevista")


@tool
def transfer_to_triagem() -> str:
    """Use quando o cliente mudar para um assunto fora do seu escopo atual."""
    return _handoff_response("triagem")
