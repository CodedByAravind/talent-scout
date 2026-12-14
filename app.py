"""Web UI. Run:  streamlit run app.py"""
import json
import os
import re
import uuid

import streamlit as st
from dotenv import load_dotenv
from langgraph.types import Command

from graph import build_graph
from report import to_markdown

load_dotenv()
try:  # on Streamlit Cloud the keys are stored as "secrets"
    for name, value in st.secrets.items():
        os.environ.setdefault(name, str(value))
except FileNotFoundError:
    pass  # running locally with .env

st.set_page_config(page_title="Talent Market Scout")
st.title("Talent Market Scout")

CONFIDENCE_COLOURS = {"High": "green", "Medium": "orange", "Low": "red"}
OUTLOOK_COLOURS = {"Favourable": "green", "Competitive": "orange", "Hard to fill": "red"}


def add_colours(markdown):
    """Coloured badges for the screen only. Downloaded files stay plain."""
    markdown = re.sub(r"(High|Medium|Low) confidence",
                      lambda m: f":{CONFIDENCE_COLOURS[m[1]]}-badge[{m[0]}]", markdown)
    return re.sub(r"\*\*(Favourable|Competitive|Hard to fill)\*\*",
                  lambda m: f":{OUTLOOK_COLOURS[m[1]]}-badge[**{m[1]}**]", markdown)


def new_query():
    """Back to the home page."""
    for key in ("page", "todo", "graph", "query_id"):
        st.session_state.pop(key, None)


def new_config():
    return {"configurable": {"thread_id": str(uuid.uuid4())}, "max_concurrency": 3}


def run(todo):
    """Run the graph until its next pause or the end.

    st.session_state.page (what is on screen) changes only when a run finishes,
    so pressing Stop leaves you on the page you came from.
    """
    graph = st.session_state.graph
    value = todo.get("input")
    if "resume" not in todo:
        config = new_config()
    else:
        page = todo["page"]
        if page["answered"]:
            # This pause was already answered and the run was stopped. Rebuild the pause
            # on a new thread, or the old answer would be reused.
            page["config"] = new_config()
            graph.update_state(page["config"], page["saved"], as_node=page["after"])
            graph.invoke(None, page["config"])  # stops at the same pause, no model calls
        page["answered"] = True
        config = page["config"]  # normally the same thread that paused
        value = Command(resume=todo["resume"])

    pause = None
    with st.status("Working...", expanded=True) as status:
        for step in graph.stream(value, config, stream_mode="updates"):
            for node, update in step.items():
                if node == "__interrupt__":
                    pause = update[0].value
                else:
                    st.write(f"Finished: {node}")
        status.update(label="Done")

    values = graph.get_state(config).values
    if pause:
        after = "intake" if "questions" in pause else "plan_search"
        st.session_state.page = {"pause": pause, "saved": values, "after": after,
                                 "config": config, "answered": False}
    else:
        st.session_state.page = {"brief": values["brief"]}


def submit(resume):
    st.session_state.todo = {"resume": resume, "page": st.session_state.page}
    st.rerun()


# ---- every page except home has a way back
if "page" in st.session_state or "todo" in st.session_state:
    st.button("Start new query", on_click=new_query)

# ---- work that was just asked for
if "todo" in st.session_state:
    # any click reruns the page, which cancels the run and shows the previous page
    st.button("Stop and go back")
    try:
        run(st.session_state.pop("todo"))
    except Exception as exc:
        st.error(f"Run stopped ({type(exc).__name__}). The model's free quota may be used up.")
    else:
        st.rerun()

page = st.session_state.get("page")

if page is None:  # home
    with st.form("request"):
        text = st.text_input("Hiring request", placeholder="Data Analyst, Bangalore")
        if st.form_submit_button("Start") and text.strip():
            st.session_state.graph = build_graph()
            st.session_state.query_id = str(uuid.uuid4())
            st.session_state.todo = {"input": {"user_input": text}}
            st.rerun()

elif "brief" in page:
    markdown = to_markdown(page["brief"])
    st.markdown(add_colours(markdown))
    st.download_button("Download Markdown", markdown, "brief.md")
    st.download_button("Download JSON", json.dumps(page["brief"], indent=2), "brief.json")

elif "questions" in page["pause"]:
    with st.form("questions"):
        answers = [st.text_input(q, key=f"{st.session_state.query_id}-{q}")
                   for q in page["pause"]["questions"]]
        if st.form_submit_button("Answer"):
            submit(answers)

else:
    plan = page["pause"]["plan"]
    key = st.session_state.query_id
    with st.form("plan"):
        st.subheader("Check the search plan")
        titles = st.text_input("Job titles (comma separated)", ", ".join(plan["titles"]),
                               key=f"{key}-titles")
        location = st.text_input("Location (empty = whole country)", plan["location"],
                                 key=f"{key}-location")
        if st.form_submit_button("Approve and search"):
            submit({"titles": titles.split(","), "location": location})
