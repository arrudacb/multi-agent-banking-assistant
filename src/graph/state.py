from typing import Literal

from typing_extensions import NotRequired

from langgraph.prebuilt.chat_agent_executor import AgentState


class BancoAgilState(AgentState):
    active_agent: NotRequired[Literal["triagem", "credito", "entrevista", "cambio"]]
    activity_status: NotRequired[Literal["in_progress", "completed"]]
    authenticated: NotRequired[bool]
    auth_attempts: NotRequired[int]
    customer_cpf: NotRequired[str | None]
    customer_data: NotRequired[dict | None]
    interview_data: NotRequired[dict | None]
    should_end: NotRequired[bool]
    last_error: NotRequired[dict | None]
    grounded_turns: NotRequired[list[dict]]
    last_grounded_cards: NotRequired[list[dict]]
    last_turn_tools: NotRequired[list[str]]


def default_state() -> dict:
    return {
        "active_agent": "triagem",
        "activity_status": "in_progress",
        "authenticated": False,
        "auth_attempts": 0,
        "customer_cpf": None,
        "customer_data": None,
        "interview_data": None,
        "should_end": False,
        "last_error": None,
        "grounded_turns": [],
        "last_grounded_cards": [],
        "last_turn_tools": [],
        "remaining_steps": 25,
    }
