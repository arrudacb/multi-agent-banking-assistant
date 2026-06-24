"""Sanitização de texto LLM sem evidência de tool (P2)."""

from __future__ import annotations

import re
from typing import Any

from langchain_core.messages import AIMessage, ToolMessage

from src.graph.handoff import parse_tool_payload, tool_messages_in_turn
from src.guardrails.grounded_messages import FINANCIAL_TOOL_NAMES
from src.tools.common import log_action

MONEY_PATTERN = re.compile(
    r"R\$\s*[\d.]+\,?\d*|\d+[\.,]?\d*\s*(?:mil|reais)\b",
    re.IGNORECASE,
)
SCORE_PATTERN = re.compile(r"\b\d{2,4}\s*(?:pontos|pts)\b", re.IGNORECASE)
STATUS_PATTERN = re.compile(
    r"\b(aprovad[oa]|rejeitad[oa]|parcial)\b",
    re.IGNORECASE,
)

SAFE_FALLBACK = (
    "Consultei o sistema — os detalhes verificados aparecem no card abaixo."
)


def _successful_financial_tools(messages: list) -> set[str]:
    names: set[str] = set()
    for msg in tool_messages_in_turn(messages):
        if not isinstance(msg, ToolMessage):
            continue
        tool_name = getattr(msg, "name", None)
        if tool_name not in FINANCIAL_TOOL_NAMES:
            continue
        payload = parse_tool_payload(msg)
        if payload and payload.get("success"):
            names.add(tool_name)
    return names


def _last_ai_text_in_turn(messages: list) -> str:
    parts: list[str] = []
    for msg in reversed(messages):
        if getattr(msg, "type", None) == "human":
            break
        if isinstance(msg, AIMessage) and msg.content:
            text = str(msg.content).strip()
            if text and not text.startswith("Command("):
                parts.append(text)
    if not parts:
        return ""
    return parts[-1]


def _strip_financial_claims(text: str) -> str:
    cleaned = MONEY_PATTERN.sub("", text)
    cleaned = SCORE_PATTERN.sub("", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned


def sanitize_llm_turn(
    messages: list,
    cards: list[dict[str, Any]],
) -> tuple[str, list[dict[str, Any]]]:
    """Retorna texto LLM sanitizado e lista de violações."""
    raw = _last_ai_text_in_turn(messages)
    if not raw:
        return "", []

    tools_ok = _successful_financial_tools(messages)
    violations: list[dict[str, Any]] = []

    has_money = bool(MONEY_PATTERN.search(raw))
    has_score = bool(SCORE_PATTERN.search(raw))
    has_status = bool(STATUS_PATTERN.search(raw))

    needs_evidence = has_money or has_score or has_status
    has_evidence = bool(tools_ok) or bool(cards)

    if needs_evidence and not has_evidence:
        violations.append(
            {
                "type": "ungrounded_financial_claim",
                "detail": "Valores ou status no texto sem tool financeira no turno",
            }
        )
        log_action("guardrail_violation", "blocked", violations[-1])
        return SAFE_FALLBACK, violations

    if has_evidence and cards and (has_money or has_score):
        stripped = _strip_financial_claims(raw)
        if len(stripped) < 15:
            return "", violations
        violations.append(
            {
                "type": "redundant_financial_in_text",
                "detail": "Valores removidos do texto — exibidos nos cards",
            }
        )
        return stripped, violations

    return raw, violations


def confirmed_facts_context(messages: list) -> str:
    """Bloco para system prompt (P4) — fatos do turno atual."""
    lines: list[str] = []
    for msg in tool_messages_in_turn(messages):
        if not isinstance(msg, ToolMessage):
            continue
        tool_name = getattr(msg, "name", None)
        payload = parse_tool_payload(msg)
        if not payload or not payload.get("success"):
            continue
        lines.append(f"- {tool_name}: {payload.get('message', payload.get('data'))}")
    if not lines:
        return ""
    return "\n\n## Fatos confirmados neste turno (via sistema)\n" + "\n".join(lines)
