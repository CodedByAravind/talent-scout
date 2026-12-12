"""The steps of the graph. Each takes the state and returns what changed."""
import os

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.types import interrupt

from state import HiringRequest, ScoutState
from tools import search_jobs

MAX_CLARIFY_ROUNDS = 2


def get_llm():
    return ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"), max_retries=3)


def intake(state: ScoutState):
    """Read the request (and any answers) and decide if something is unclear."""
    answers = "\n".join(f"Q: {x['question']}\nA: {x['answer']}" for x in state.get("qa", []))
    prompt = f"""You turn a hiring request into structured fields.

Ask a question only if you cannot search job ads well without the answer:
- the role could mean very different jobs ("Engineer", "Manager")
- the location is missing, or is a large state where city-level and state-wide differ
Seniority, work mode and currency are optional: never ask about them.
If an earlier answer is vague ("any", "not sure"), pick the broadest sensible reading
and do not ask about that again.

Request: {state['user_input']}
Earlier answers:
{answers or 'none'}"""
    result = get_llm().with_structured_output(HiringRequest).invoke(prompt)
    return {"request": result.model_dump()}


def ask_user(state: ScoutState):
    """Human-in-the-loop pause. On resume this node runs again from the top,
    and interrupt() then returns the user's answers. No LLM call here, so
    nothing is paid for twice."""
    questions = state["request"]["questions"]
    answers = interrupt({"questions": questions})
    new_qa = [{"question": q, "answer": a} for q, a in zip(questions, answers)]
    return {
        "qa": state.get("qa", []) + new_qa,
        "clarify_rounds": state.get("clarify_rounds", 0) + 1,
    }


def needs_clarification(state: ScoutState) -> str:
    """Routing decision 1: pause, or carry on."""
    if state["request"]["questions"] and state.get("clarify_rounds", 0) < MAX_CLARIFY_ROUNDS:
        return "ask_user"
    return "fetch"


def fetch(state: ScoutState):
    """The model chooses the searches; we run them and remove duplicates."""
    request = state["request"]
    llm = get_llm().bind_tools([search_jobs])
    message = llm.invoke(
        "Find job postings for this hiring request. Call search_jobs 2 or 3 times in one go, "
        "using different common titles for the same job. Keep the same location and country.\n"
        f"Request: {request}"
    )

    calls = message.tool_calls[:3]
    notes = list(state.get("notes", []))
    if not calls:
        notes.append("Model made no search call, so the role was searched as typed.")
        calls = [{
            "name": "search_jobs", "id": "fallback", "type": "tool_call",
            "args": {"title": request["role"], "country_code": request["country_code"],
                     "location": request["location"]},
        }]

    seen, postings = set(), []
    for call in calls:
        try:
            result = search_jobs.invoke(call)  # returns a ToolMessage
        except Exception as exc:  # bad arguments from the model must not crash the run
            notes.append(f"A search could not run ({type(exc).__name__}).")
            continue
        notes.append(result.content)
        for job in result.artifact:
            key = tuple(job[f].strip().lower() for f in ("title", "company", "location"))
            if key not in seen:
                seen.add(key)
                postings.append(job)
    return {"postings": postings, "notes": notes}
