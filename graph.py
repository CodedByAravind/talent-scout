"""How the steps are connected."""
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from nodes import (analyse_batch, ask_user, broaden, collect, enough_postings, fetch, intake,
                   needs_clarification, plan_search, review_plan, send_batches, write_brief)
from state import ScoutState


def build_graph():
    g = StateGraph(ScoutState)
    for node in (intake, ask_user, plan_search, review_plan, fetch, analyse_batch, collect,
                 broaden, write_brief):
        g.add_node(node.__name__, node)

    g.add_edge(START, "intake")
    g.add_conditional_edges("intake", needs_clarification, ["ask_user", "plan_search"])
    g.add_edge("ask_user", "intake")  # re-check the request with the answers
    g.add_edge("plan_search", "review_plan")
    g.add_edge("review_plan", "fetch")
    g.add_conditional_edges("fetch", send_batches, ["analyse_batch", "collect"])  # parallel
    g.add_edge("analyse_batch", "collect")
    g.add_conditional_edges("collect", enough_postings, ["broaden", "write_brief"])
    g.add_edge("broaden", "fetch")  # the approved titles are reused, no new pause
    g.add_edge("write_brief", END)

    return g.compile(checkpointer=MemorySaver())  # needed for pause and resume
