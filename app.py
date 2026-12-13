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


def run(value):
    """Start or resume the graph. It stops at the next pause or at the end."""
    try:
        with st.spinner("Working..."):
            st.session_state.result = st.session_state.graph.invoke(value, st.session_state.config)
    except Exception as exc:
        st.error(f"Run stopped ({type(exc).__name__}). The model's free quota may be used up.")
        st.stop()
    st.rerun()


with st.form("request"):
    text = st.text_input("Hiring request", placeholder="Data Analyst, Bangalore")
    if st.form_submit_button("Start") and text.strip():
        # a new graph and thread for each request; kept so resume finds the checkpoint
        st.session_state.graph = build_graph()
        st.session_state.config = {"configurable": {"thread_id": str(uuid.uuid4())},
                                   "max_concurrency": 3}
        st.session_state.pop("result", None)
        run({"user_input": text})

result = st.session_state.get("result")
if result and "__interrupt__" in result:
    pause = result["__interrupt__"][0].value
    key = st.session_state.config["configurable"]["thread_id"]
    if "questions" in pause:
        with st.form("questions"):
            answers = [st.text_input(q, key=f"{key}-{i}-{q}") for i, q in enumerate(pause["questions"])]
            if st.form_submit_button("Answer"):
                run(Command(resume=answers))
    else:
        with st.form("plan"):
            st.subheader("Check the search plan")
            titles = st.text_input("Job titles (comma separated)", ", ".join(pause["plan"]["titles"]))
            location = st.text_input("Location (empty = whole country)", pause["plan"]["location"])
            if st.form_submit_button("Approve and search"):
                run(Command(resume={"titles": titles.split(","), "location": location}))
elif result:
    brief = result["brief"]
    markdown = to_markdown(brief)
    st.markdown(add_colours(markdown))
    st.download_button("Download Markdown", markdown, "brief.md")
    st.download_button("Download JSON", json.dumps(brief, indent=2), "brief.json")
