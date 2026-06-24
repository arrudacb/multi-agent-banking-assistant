import logging

from langchain_core.messages import AIMessage
from langgraph.graph import END
from langgraph.types import Command

from src.errors.handlers import ERROR_MESSAGES
from src.graph.state import BancoAgilState

logger = logging.getLogger(__name__)


def error_handler(state: BancoAgilState) -> Command:
    """Finaliza o turno com mensagem amigável — nunca reencaminha ao agente (evita loop)."""
    last_error = state.get("last_error") or {}
    error_type = last_error.get("type", "DatabaseError")
    message = ERROR_MESSAGES.get(
        error_type,
        last_error.get("message", "Ocorreu um erro. Por favor, tente novamente."),
    )

    update = {
        "messages": [AIMessage(content=message)],
        "last_error": None,
        "activity_status": "completed",
    }

    if error_type == "AgentGuardError":
        update["active_agent"] = "triagem"
        update["activity_status"] = "in_progress"
        update["authenticated"] = False

    if last_error.get("fatal") or state.get("should_end"):
        update["should_end"] = True

    return Command(goto=END, update=update)
