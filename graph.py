"""How the steps are connected."""
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from nodes import ask_user, fetch, intake, needs_clarification
from state import ScoutState


def build_graph():
    g = StateGraph(ScoutState)
    g.add_node("intake", intake)
    g.add_node("ask_user", ask_user)
    g.add_node("fetch", fetch)

    g.add_edge(START, "intake")
    g.add_conditional_edges("intake", needs_clarification, ["ask_user", "fetch"])
    g.add_edge("ask_user", "intake")  # re-check the request with the answers
    g.add_edge("fetch", END)          # Day 2: retry loop, analysis, brief

    return g.compile(checkpointer=MemorySaver())  # needed for pause and resume
