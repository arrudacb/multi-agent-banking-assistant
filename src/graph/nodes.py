import logging
from typing import Any

from langgraph.graph import END
from langgraph.types import Command, RunnableConfig

from src.config.settings import get_settings
from src.context import agent_name_ctx, thread_id_ctx
from src.errors.handlers import build_error_state
from src.errors.exceptions import AgentGuardError
from src.graph.handoff import parse_tool_payload, tool_messages_in_turn
from src.graph.state import BancoAgilState
from src.guardrails.grounded_messages import build_cards_from_tools
from src.guardrails.output_guard import sanitize_llm_turn
from src.tools.routing import HANDOFF_TARGETS

logger = logging.getLogger(__name__)


def _process_auth_updates(state: BancoAgilState, messages: list) -> dict[str, Any]:
    updates: dict[str, Any] = {}
    settings = get_settings()
    attempts = state.get("auth_attempts", 0)

    for msg in tool_messages_in_turn(messages):
        tool_name = getattr(msg, "name", None)
        if tool_name != "validar_cliente":
            continue
        payload = parse_tool_payload(msg)
        if payload is None:
            continue

        if payload.get("success"):
            cpf = payload.get("data", {}).get("cliente", {}).get("cpf")
            updates["authenticated"] = True
            updates["customer_cpf"] = cpf
            updates["auth_attempts"] = 0
            if cpf:
                from src.db.session import get_db_session
                from src.repositories.client_repository import ClientRepository

                with get_db_session() as session:
                    repo = ClientRepository(session)
                    cliente = repo.get_by_cpf(cpf)
                    if cliente:
                        updates["customer_data"] = repo.to_dict(cliente)
        else:
            attempts += 1
            updates["auth_attempts"] = attempts
            if attempts >= settings.max_auth_attempts:
                updates["should_end"] = True
                updates["activity_status"] = "completed"

    return updates


def _process_tool_effects(messages: list) -> dict[str, Any]:
    """Interpreta handoffs e encerramento das tools do turno atual."""
    updates: dict[str, Any] = {}

    for msg in reversed(tool_messages_in_turn(messages)):
        tool_name = getattr(msg, "name", None)
        if not tool_name:
            continue

        payload = parse_tool_payload(msg)
        if payload is None:
            if tool_name in HANDOFF_TARGETS:
                updates["active_agent"] = HANDOFF_TARGETS[tool_name]
                updates["activity_status"] = "in_progress"
            continue

        if payload.get("end_session"):
            updates["should_end"] = True
            updates["activity_status"] = "completed"

        handoff = payload.get("handoff")
        if handoff:
            updates["active_agent"] = handoff
            updates["activity_status"] = "in_progress"

    return updates


def _append_grounded_turn(
    merged_messages: list, state: BancoAgilState
) -> dict[str, Any]:
    cards = build_cards_from_tools(merged_messages)
    llm_text, violations = sanitize_llm_turn(merged_messages, cards)
    tools = [
        getattr(m, "name")
        for m in tool_messages_in_turn(merged_messages)
        if getattr(m, "name", None)
    ]
    tool_debug = []
    for msg in tool_messages_in_turn(merged_messages):
        name = getattr(msg, "name", None)
        payload = parse_tool_payload(msg)
        if name:
            tool_debug.append({"name": name, "payload": payload})

    turn_entry = {
        "cards": cards,
        "llm_text": llm_text or None,
        "violations": violations,
        "tools": tools,
        "tool_payloads": tool_debug,
    }
    history = list(state.get("grounded_turns") or [])
    history.append(turn_entry)
    return {
        "grounded_turns": history,
        "last_grounded_cards": cards,
        "last_turn_tools": tools,
    }


def _classify_agent_error(exc: Exception) -> dict:
    error_type = type(exc).__name__
    message = str(exc)

    if error_type in ("NotFoundError", "AuthenticationError", "APIConnectionError"):
        return {
            "type": "LLMError",
            "message": message,
            "recoverable": True,
            "fatal": False,
        }
    if "model" in message.lower() and "not found" in message.lower():
        return {
            "type": "LLMError",
            "message": message,
            "recoverable": True,
            "fatal": False,
        }
    return {
        "type": error_type,
        "message": message,
        "recoverable": True,
        "fatal": False,
    }


def make_agent_node(agent_name: str, subgraph):
    def agent_node(state: BancoAgilState, config: RunnableConfig) -> Command:
        agent_name_ctx.set(agent_name)
        thread_id = config.get("configurable", {}).get("thread_id")
        thread_id_ctx.set(thread_id)

        if agent_name != "triagem" and not state.get("authenticated"):
            error = AgentGuardError("Autenticação necessária.")
            return Command(
                goto="triagem",
                update={
                    "active_agent": "triagem",
                    "activity_status": "in_progress",
                    **build_error_state(error),
                },
            )

        input_state = dict(state)
        if agent_name == "triagem" and input_state.get("customer_data"):
            data = input_state["customer_data"]
            input_state["customer_data"] = {
                "cpf": data.get("cpf"),
                "nome": data.get("nome"),
            }

        try:
            result = subgraph.invoke(input_state, config)
        except Exception as exc:
            logger.exception("Erro no agente %s", agent_name)
            return Command(
                goto="error_handler",
                update={"last_error": _classify_agent_error(exc)},
            )

        updates: dict[str, Any] = {}
        if isinstance(result, dict):
            updates.update(result)

        new_messages = updates.get("messages", [])
        if agent_name == "triagem":
            updates.update(_process_auth_updates(state, new_messages))

        merged_messages = list(state.get("messages", []))
        if new_messages:
            merged_messages = merged_messages + list(new_messages)

        tool_effects = _process_tool_effects(merged_messages)
        updates.update(tool_effects)

        if updates.get("should_end"):
            updates.update(_append_grounded_turn(merged_messages, state))
            return Command(goto=END, update=updates)

        target_agent = tool_effects.get("active_agent") or updates.get(
            "active_agent", state.get("active_agent", agent_name)
        )
        if target_agent != agent_name and tool_effects.get("active_agent"):
            updates["active_agent"] = target_agent
            if agent_name == "triagem":
                updates["activity_status"] = "in_progress"
            return Command(goto=target_agent, update=updates)

        updates.setdefault("active_agent", agent_name)
        updates.setdefault("activity_status", "in_progress")
        updates.update(_append_grounded_turn(merged_messages, state))
        return Command(goto=END, update=updates)

    return agent_node
