"""Run:  python main.py "Engineer, Texas" """
import sys
import uuid

from dotenv import load_dotenv
from langgraph.types import Command

from graph import build_graph


def main():
    load_dotenv()
    graph = build_graph()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    user_input = " ".join(sys.argv[1:]) or input("Hiring request: ")

    result = graph.invoke({"user_input": user_input}, config)
    while "__interrupt__" in result:  # the graph is paused
        questions = result["__interrupt__"][0].value["questions"]
        answers = [input(f"{q}\n> ") for q in questions]
        result = graph.invoke(Command(resume=answers), config)  # same thread

    print("\nUnderstood as:", result["request"]["role"], "|",
          result["request"]["location"] or "whole country", "|",
          result["request"]["country_code"])
    for note in result.get("notes", []):
        print("-", note)
    postings = result["postings"]
    print(f"\n{len(postings)} unique postings. First 5:")
    for job in postings[:5]:
        print(f"  {job['title']} | {job['company']} | {job['location']}")


if __name__ == "__main__":
    main()
