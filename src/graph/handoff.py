import json
from typing import Any

from langchain_core.messages import ToolMessage


def tool_messages_in_turn(messages: list) -> list[ToolMessage]:
    """Tool messages produzidas após a última mensagem humana (turno atual)."""
    collected: list[ToolMessage] = []
    for msg in reversed(messages):
        if getattr(msg, "type", None) == "human":
            break
        if isinstance(msg, ToolMessage):
            collected.append(msg)
    return list(reversed(collected))


def parse_tool_payload(msg: ToolMessage) -> dict[str, Any] | None:
    try:
        payload = json.loads(msg.content)
    except (json.JSONDecodeError, TypeError):
        return None
    if isinstance(payload, dict):
        return payload
    return None


def messages_for_display(messages: list) -> list:
    """Entre duas mensagens do cliente, exibe só a última resposta da IA."""
    display: list = []
    ai_buffer: list = []

    for msg in messages:
        role = getattr(msg, "type", "assistant")
        if role == "human":
            if ai_buffer:
                display.append(ai_buffer[-1])
                ai_buffer = []
            display.append(msg)
        elif role == "ai":
            content = (msg.content or "").strip()
            if not content or content.startswith("Command("):
                continue
            ai_buffer.append(msg)

    if ai_buffer:
        display.append(ai_buffer[-1])
    return display
