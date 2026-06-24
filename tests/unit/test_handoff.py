import json

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from src.graph.handoff import messages_for_display, tool_messages_in_turn
from src.graph.nodes import _process_tool_effects


@pytest.mark.unit
def test_process_tool_effects_handoff():
    messages = [
        HumanMessage(content="cotação do dólar"),
        ToolMessage(
            content=json.dumps({"success": True, "handoff": "cambio"}),
            name="transfer_to_cambio",
            tool_call_id="1",
        ),
    ]
    effects = _process_tool_effects(messages)
    assert effects["active_agent"] == "cambio"
    assert effects["activity_status"] == "in_progress"


@pytest.mark.unit
def test_tool_messages_in_turn_only_current():
    messages = [
        HumanMessage(content="primeira"),
        ToolMessage(content="{}", name="transfer_to_credito", tool_call_id="1"),
        HumanMessage(content="segunda"),
        AIMessage(content="oi"),
        ToolMessage(
            content=json.dumps({"success": True, "handoff": "entrevista"}),
            name="transfer_to_entrevista",
            tool_call_id="2",
        ),
    ]
    tools = tool_messages_in_turn(messages)
    assert len(tools) == 1
    assert tools[0].name == "transfer_to_entrevista"


@pytest.mark.unit
def test_messages_for_display_keeps_last_ai_per_turn():
    messages = [
        HumanMessage(content="limite?"),
        AIMessage(content="vou direcionar"),
        AIMessage(content="um momento"),
        AIMessage(content="seu limite é R$ 5.000"),
        HumanMessage(content="obrigado"),
        AIMessage(content="de nada"),
    ]
    display = messages_for_display(messages)
    ai_contents = [m.content for m in display if m.type == "ai"]
    assert ai_contents == ["seu limite é R$ 5.000", "de nada"]
