import json

from langchain_core.tools import tool

from src.context import agent_name_ctx
from src.tools.common import log_action


@tool
def encerrar_atendimento() -> str:
    """Encerra o atendimento SOMENTE quando o cliente pedir explicitamente para sair
    (tchau, encerrar, finalizar, despedida). Não use para 'ok' ou 'sim' em fluxo ativo."""
    log_action("session_end", "success", {"agent": agent_name_ctx.get()})
    return json.dumps(
        {
            "success": True,
            "end_session": True,
            "message": "Atendimento encerrado. Obrigado por utilizar o Banco Ágil!",
        },
        ensure_ascii=False,
    )
