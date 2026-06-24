from langgraph.graph import END
from langgraph.types import Command

from src.graph.state import BancoAgilState


def entry_router(state: BancoAgilState) -> Command:
    if state.get("should_end"):
        return Command(goto=END)

    last_error = state.get("last_error") or {}
    if last_error.get("fatal"):
        return Command(goto="error_handler")

    if (
        state.get("activity_status") == "in_progress"
        and state.get("active_agent") != "triagem"
        and state.get("authenticated")
    ):
        return Command(goto=state["active_agent"])

    return Command(goto="triagem")
