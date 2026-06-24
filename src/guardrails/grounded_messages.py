"""Cards determinísticos a partir de tool payloads (P1)."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import ToolMessage

from src.graph.handoff import parse_tool_payload, tool_messages_in_turn

FINANCIAL_TOOL_NAMES = frozenset(
    {
        "consultar_limite_credito",
        "solicitar_aumento_limite",
        "confirmar_aumento_parcial",
        "obter_cotacao_cambio",
        "atualizar_score_cliente",
    }
)


def _fmt_money(value: float | int) -> str:
    return f"R$ {float(value):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _badge_for_status(status: str) -> dict[str, str]:
    mapping = {
        "aprovado": ("Aprovado", "badge-success"),
        "aprovado_parcial": ("Aprovado parcial", "badge-info"),
        "pendente_parcial": ("Parcial pendente", "badge-warning"),
        "rejeitado": ("Rejeitado", "badge-muted"),
    }
    label, css = mapping.get(status, ("Verificado", "badge-info"))
    return {"label": label, "css_class": css}


def build_limite_card(data: dict) -> dict[str, Any]:
    limite = data.get("limite_credito", 0)
    return {
        "tipo": "limite",
        "titulo": "Limite de crédito",
        "destaque": _fmt_money(limite),
        "valores": [
            {"label": "Limite atual", "valor": _fmt_money(limite)},
        ],
        "status_badge": {"label": "Verificado", "css_class": "badge-success"},
        "referencia": None,
    }


def build_aumento_card(data: dict) -> dict[str, Any]:
    status = data.get("status", "")
    valores = [
        {"label": "Solicitado", "valor": _fmt_money(data.get("novo_limite_solicitado", 0))},
    ]
    if data.get("limite_oferecido_parcial"):
        valores.append(
            {
                "label": "Máximo disponível",
                "valor": _fmt_money(data["limite_oferecido_parcial"]),
            }
        )
    if status in ("aprovado", "aprovado_parcial"):
        valores.append(
            {"label": "Novo limite", "valor": _fmt_money(data.get("limite_atual", 0))}
        )
    if status == "rejeitado" and data.get("limite_aprovavel_maximo") is not None:
        valores.append(
            {
                "label": "Limite máximo aprovável",
                "valor": _fmt_money(data["limite_aprovavel_maximo"]),
            }
        )
    return {
        "tipo": "aumento",
        "titulo": "Solicitação de aumento",
        "destaque": _badge_for_status(status)["label"],
        "valores": valores,
        "status_badge": _badge_for_status(status),
        "referencia": None,
    }


def build_cotacao_card(data: dict) -> dict[str, Any]:
    base = data.get("base", "USD")
    target = data.get("target", "BRL")
    rate = data.get("rate", 0)
    return {
        "tipo": "cotacao",
        "titulo": "Cotação de câmbio",
        "destaque": f"{base} → {target}",
        "valores": [
            {"label": "Taxa", "valor": str(rate)},
            {"label": "Par", "valor": f"{base}/{target}"},
        ],
        "status_badge": {"label": "Verificado", "css_class": "badge-success"},
        "referencia": data.get("date"),
    }


def build_score_card(data: dict) -> dict[str, Any]:
    score = data.get("score", 0)
    limite = data.get("limite_credito", 0)
    return {
        "tipo": "score",
        "titulo": "Score atualizado",
        "destaque": f"{score} pontos",
        "valores": [
            {"label": "Novo score", "valor": f"{score} pts"},
            {"label": "Limite elegível", "valor": _fmt_money(limite)},
        ],
        "status_badge": {"label": "Verificado", "css_class": "badge-success"},
        "referencia": None,
    }


def _card_from_tool(tool_name: str, payload: dict) -> dict[str, Any] | None:
    if not payload.get("success"):
        return None
    data = payload.get("data") or {}
    if tool_name == "consultar_limite_credito":
        return build_limite_card(data)
    if tool_name in ("solicitar_aumento_limite", "confirmar_aumento_parcial"):
        merged = {**data, "status": data.get("status") or payload.get("status")}
        return build_aumento_card(merged)
    if tool_name == "obter_cotacao_cambio":
        return build_cotacao_card(data)
    if tool_name == "atualizar_score_cliente":
        return build_score_card(data)
    return None


def build_cards_from_tools(messages: list) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    for msg in tool_messages_in_turn(messages):
        if not isinstance(msg, ToolMessage):
            continue
        tool_name = getattr(msg, "name", None)
        if tool_name not in FINANCIAL_TOOL_NAMES:
            continue
        payload = parse_tool_payload(msg)
        if not payload:
            continue
        card = _card_from_tool(tool_name, payload)
        if card:
            cards.append(card)
    return cards
