"""Run:  python main.py "Engineer, Texas" """
import sys
import uuid

from dotenv import load_dotenv
from langgraph.types import Command

from graph import build_graph
from report import save, to_markdown


def answer_questions(pause):
    return [input(f"{q}\n> ") for q in pause["questions"]]


def edit_plan(plan):
    print("\nSearch plan")
    print("  Titles:  ", ", ".join(plan["titles"]))
    print("  Location:", plan["location"] or "whole country")
    titles = input("Press Enter to keep the titles, or type new ones separated by commas:\n> ")
    location = input("Press Enter to keep the location, or type a new one:\n> ")
    return {"titles": titles.split(",") if titles.strip() else None,
            "location": location if location.strip() else None}


def main():
    load_dotenv()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles
    graph = build_graph()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}, "max_concurrency": 3}
    user_input = " ".join(sys.argv[1:]) or input("Hiring request: ")

    result = graph.invoke({"user_input": user_input}, config)
    while "__interrupt__" in result:  # the graph is paused
        pause = result["__interrupt__"][0].value
        reply = answer_questions(pause) if "questions" in pause else edit_plan(pause["plan"])
        result = graph.invoke(Command(resume=reply), config)  # same thread

    brief = result["brief"]
    print("\n" + to_markdown(brief))
    print("Saved to", save(brief))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nCancelled.")
    except Exception as exc:
        hint = (" The model's free quota is used up: wait, or change GEMINI_MODEL in .env."
                if "RESOURCE_EXHAUSTED" in str(exc) else "")
        sys.exit(f"Run stopped ({type(exc).__name__}).{hint}")
