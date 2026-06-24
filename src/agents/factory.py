from langgraph.prebuilt import create_react_agent

from src.agents.prompts import build_system_prompt
from src.agents.scopes import AGENT_TOOLS
from src.graph.state import BancoAgilState
from src.guardrails.output_guard import confirmed_facts_context
from src.llm.factory import get_chat_model


def _customer_context(state: dict) -> str:
    data = state.get("customer_data")
    if not data:
        return ""
    lines = [
        "\n\n## Cliente autenticado",
        f"- Nome: {data.get('nome')}",
        f"- CPF: {data.get('cpf')}",
    ]
    if data.get("score") is not None:
        lines.append(f"- Score: {data.get('score')}")
    if data.get("limite_credito") is not None:
        lines.append(f"- Limite: R$ {float(data.get('limite_credito', 0)):,.2f}")
    return "\n".join(lines)


def build_agent_subgraph(agent_name: str):
    def prompt_fn(state: dict) -> list:
        system = build_system_prompt(agent_name)
        system += f"\n\n## Papel ativo nesta sessão: {agent_name}"
        if agent_name in ("credito", "entrevista", "cambio"):
            system += _customer_context(state)
        facts = confirmed_facts_context(state.get("messages") or [])
        if facts:
            system += facts
        return [{"role": "system", "content": system}, *state["messages"]]

    return create_react_agent(
        get_chat_model(),
        AGENT_TOOLS[agent_name],
        prompt=prompt_fn,
        state_schema=BancoAgilState,
        name=agent_name,
    )
