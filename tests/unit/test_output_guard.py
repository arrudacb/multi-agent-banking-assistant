"""Testes do output guard e cards grounded."""

import json

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from src.guardrails.grounded_messages import (
    build_aumento_card,
    build_cards_from_tools,
    build_cotacao_card,
    build_limite_card,
)
from src.guardrails.output_guard import SAFE_FALLBACK, sanitize_llm_turn


def _tool_msg(name: str, payload: dict) -> ToolMessage:
    return ToolMessage(content=json.dumps(payload), name=name, tool_call_id="t1")


class TestGroundedCards:
    def test_build_limite_card(self):
        card = build_limite_card({"limite_credito": 5000.0})
        assert card["tipo"] == "limite"
        assert "5.000,00" in card["destaque"]

    def test_build_aumento_pendente_parcial(self):
        card = build_aumento_card(
            {
                "status": "pendente_parcial",
                "novo_limite_solicitado": 12000,
                "limite_oferecido_parcial": 10000,
                "limite_atual": 5000,
            }
        )
        assert card["tipo"] == "aumento"
        assert card["status_badge"]["css_class"] == "badge-warning"

    def test_build_cotacao_card(self):
        card = build_cotacao_card(
            {"base": "USD", "target": "BRL", "rate": 5.42, "date": "2024-01-15"}
        )
        assert card["tipo"] == "cotacao"
        assert "USD → BRL" in card["destaque"]
        assert card["referencia"] == "2024-01-15"

    def test_build_cards_from_tools(self):
        messages = [
            HumanMessage(content="limite?"),
            _tool_msg(
                "consultar_limite_credito",
                {
                    "success": True,
                    "data": {"limite_credito": 5000.0, "score": 650},
                },
            ),
            AIMessage(content="Aqui está seu limite."),
        ]
        cards = build_cards_from_tools(messages)
        assert len(cards) == 1
        assert cards[0]["tipo"] == "limite"


class TestOutputGuard:
    def test_blocks_ungrounded_money(self):
        messages = [
            HumanMessage(content="limite"),
            AIMessage(content="Seu limite é R$ 5.000,00."),
        ]
        text, violations = sanitize_llm_turn(messages, [])
        assert text == SAFE_FALLBACK
        assert violations[0]["type"] == "ungrounded_financial_claim"

    def test_strips_redundant_money_when_cards_present(self):
        payload = {
            "success": True,
            "data": {"limite_credito": 5000.0},
        }
        messages = [
            HumanMessage(content="limite"),
            _tool_msg("consultar_limite_credito", payload),
            AIMessage(
                content="Consultei seu limite: R$ 5.000,00. Posso ajudar em mais algo?"
            ),
        ]
        cards = build_cards_from_tools(messages)
        text, violations = sanitize_llm_turn(messages, cards)
        assert "R$" not in text
        assert "5.000" not in text
        assert violations[0]["type"] == "redundant_financial_in_text"

    def test_allows_conversational_without_numbers(self):
        messages = [
            HumanMessage(content="limite"),
            _tool_msg(
                "consultar_limite_credito",
                {"success": True, "data": {"limite_credito": 5000.0}},
            ),
            AIMessage(content="Consultei o sistema. Veja os detalhes no card abaixo."),
        ]
        cards = build_cards_from_tools(messages)
        text, violations = sanitize_llm_turn(messages, cards)
        assert "card" in text.lower()
        assert not violations

    def test_allows_plain_greeting(self):
        messages = [
            HumanMessage(content="oi"),
            AIMessage(content="Bom dia! Como posso ajudar?"),
        ]
        text, violations = sanitize_llm_turn(messages, [])
        assert text == "Bom dia! Como posso ajudar?"
        assert not violations
