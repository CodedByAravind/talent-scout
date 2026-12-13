"""Run:  python main.py "Engineer, Texas" """
import sys
import uuid

from dotenv import load_dotenv
from langgraph.types import Command

from graph import build_graph
from report import save, to_markdown


def main():
    load_dotenv()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles
    graph = build_graph()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    user_input = " ".join(sys.argv[1:]) or input("Hiring request: ")

    result = graph.invoke({"user_input": user_input}, config)
    while "__interrupt__" in result:  # the graph is paused
        questions = result["__interrupt__"][0].value["questions"]
        answers = [input(f"{q}\n> ") for q in questions]
        result = graph.invoke(Command(resume=answers), config)  # same thread

    brief = result["brief"]
    print("\n" + to_markdown(brief))
    print("Saved to", save(brief))


if __name__ == "__main__":
    main()
