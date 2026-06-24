import logging

from langgraph.graph import END, StateGraph

from src.agents.factory import build_agent_subgraph
from src.graph.checkpointer import get_checkpointer
from src.graph.entry_router import entry_router
from src.graph.error_node import error_handler
from src.graph.nodes import make_agent_node
from src.graph.state import BancoAgilState, default_state

logger = logging.getLogger(__name__)

_compiled_graph = None


def build_workflow():
    builder = StateGraph(BancoAgilState)

    builder.add_node("entry_router", entry_router)
    builder.add_node("error_handler", error_handler)

    for agent_name in ("triagem", "credito", "entrevista", "cambio"):
        subgraph = build_agent_subgraph(agent_name)
        builder.add_node(agent_name, make_agent_node(agent_name, subgraph))

    builder.set_entry_point("entry_router")

    checkpointer = get_checkpointer()
    return builder.compile(checkpointer=checkpointer)


def get_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_workflow()
    return _compiled_graph


def invoke_graph(user_message: str, thread_id: str) -> dict:
    from langchain_core.messages import HumanMessage

    graph = get_graph()
    config = {"configurable": {"thread_id": thread_id}, "recursion_limit": 25}
    existing = graph.get_state(config)

    if existing.values:
        input_state = {"messages": [HumanMessage(content=user_message)]}
    else:
        input_state = {**default_state(), "messages": [HumanMessage(content=user_message)]}

    return graph.invoke(input_state, config=config)


def get_thread_state(thread_id: str) -> dict:
    graph = get_graph()
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = graph.get_state(config)
    return snapshot.values or {}
