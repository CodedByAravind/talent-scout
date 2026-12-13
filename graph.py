"""How the steps are connected."""
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from nodes import (analyse, ask_user, broaden, enough_postings, fetch, intake,
                   needs_clarification, write_brief)
from state import ScoutState


def build_graph():
    g = StateGraph(ScoutState)
    for node in (intake, ask_user, fetch, analyse, broaden, write_brief):
        g.add_node(node.__name__, node)

    g.add_edge(START, "intake")
    g.add_conditional_edges("intake", needs_clarification, ["ask_user", "fetch"])
    g.add_edge("ask_user", "intake")  # re-check the request with the answers
    g.add_edge("fetch", "analyse")
    g.add_conditional_edges("analyse", enough_postings, ["broaden", "write_brief"])
    g.add_edge("broaden", "fetch")
    g.add_edge("write_brief", END)

    return g.compile(checkpointer=MemorySaver())  # needed for pause and resume
