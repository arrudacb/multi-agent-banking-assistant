"""Utilitários para testes de conversa multi-turno no grafo."""

from __future__ import annotations

import json
import re
import uuid
from typing import Any

from langchain_core.messages import AIMessage, ToolMessage
from sqlalchemy import text

from src.db.session import get_db_session
from src.graph.workflow import get_thread_state, invoke_graph

CLIENTES = {
    "ana": {
        "nome": "Ana Silva",
        "cpf": "123.456.789-00",
        "nascimento": "15/03/1990",
        "score": 650,
        "limite": 5000.0,
    },
    "bruno": {
        "nome": "Bruno Costa",
        "cpf": "987.654.321-00",
        "nascimento": "22/07/1985",
        "score": 820,
        "limite": 20000.0,
    },
    "carla": {
        "nome": "Carla Mendes",
        "cpf": "111.222.333-44",
        "nascimento": "08/11/1995",
        "score": 350,
        "limite": 2000.0,
    },
}


def new_thread() -> str:
    return f"conv-test-{uuid.uuid4()}"


def reset_cliente_seed(cpf: str, score: int, limite: float) -> None:
    with get_db_session() as session:
        session.execute(
            text(
                "UPDATE clientes SET score = :score, limite_credito = :limite "
                "WHERE cpf = :cpf"
            ),
            {"cpf": cpf, "score": score, "limite": limite},
        )


def reset_ana() -> None:
    c = CLIENTES["ana"]
    reset_cliente_seed(c["cpf"], c["score"], c["limite"])


def say(thread_id: str, message: str) -> dict:
    invoke_graph(message, thread_id)
    return get_thread_state(thread_id)


def authenticate(thread_id: str, cliente: dict) -> dict:
    say(thread_id, "oi")
    say(thread_id, cliente["cpf"])
    state = say(thread_id, cliente["nascimento"])
    return state


def tool_names(state: dict) -> list[str]:
    names: list[str] = []
    for msg in state.get("messages", []):
        if isinstance(msg, ToolMessage):
            name = getattr(msg, "name", None)
            if name:
                names.append(name)
    return names


def tool_payloads(state: dict, tool_name: str) -> list[dict]:
    payloads: list[dict] = []
    for msg in state.get("messages", []):
        if isinstance(msg, ToolMessage) and getattr(msg, "name", None) == tool_name:
            try:
                payloads.append(json.loads(msg.content))
            except (json.JSONDecodeError, TypeError):
                pass
    return payloads


def last_turn_cards(state: dict) -> list[dict]:
    turns = state.get("grounded_turns") or []
    if not turns:
        return []
    return turns[-1].get("cards") or []


def last_turn_llm_text(state: dict) -> str | None:
    turns = state.get("grounded_turns") or []
    if not turns:
        return None
    return turns[-1].get("llm_text")


def ai_texts(state: dict) -> str:
    parts: list[str] = []
    for msg in state.get("messages", []):
        if isinstance(msg, AIMessage) and msg.content:
            text = str(msg.content).strip()
            if text and not text.startswith("Command("):
                parts.append(text)
    return "\n".join(parts)


def last_tool_status(state: dict, tool_name: str) -> str | None:
    payloads = tool_payloads(state, tool_name)
    if not payloads:
        return None
    data = payloads[-1].get("data") or {}
    return data.get("status") or payloads[-1].get("status")


def get_limite_db(cpf: str) -> float:
    with get_db_session() as session:
        row = session.execute(
            text("SELECT limite_credito FROM clientes WHERE cpf = :cpf"),
            {"cpf": cpf},
        ).first()
        return float(row[0]) if row else 0.0


def has_rate_in_text(text: str) -> bool:
    return bool(re.search(r"\d+[.,]\d+", text))


def infra_available() -> tuple[bool, str]:
    try:
        from src.graph.checkpointer import check_redis_connection

        if not check_redis_connection():
            return False, "Redis indisponível"
        with get_db_session() as session:
            session.execute(text("SELECT 1"))
        from src.config.settings import get_settings

        if not get_settings().openai_api_key:
            return False, "OPENAI_API_KEY não configurada"
        return True, "ok"
    except Exception as exc:
        return False, str(exc)
