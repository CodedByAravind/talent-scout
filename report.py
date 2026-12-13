"""Turn the brief into Markdown and save both formats."""
import json
import re
from pathlib import Path


def to_markdown(b: dict) -> str:
    rec, notes = b["recommendations"], b["run_notes"]
    lines = [f"# Talent market brief: {b['role']}, {b['location']}", "",
             "## Summary", b["summary"], "", "## Insights"]
    lines += [f"- {i['finding']} _({i['confidence']} confidence, {i['postings']} postings)_"
              for i in b["insights"]] or ["- None"]
    lines += ["", "## Recommendations",
              f"- Job title: {rec['job_title']}",
              f"- Salary band: {rec['salary_band']}",
              f"- Lead with: {', '.join(rec['top_skills']) or 'not enough data'}",
              "", "## Hiring outlook",
              f"**{b['outlook']['rating']}**: {b['outlook']['reason']}",
              "", "## Run notes"]
    lines += [f"- Asked: {x['question']} Answer: {x['answer']}" for x in notes["questions_and_answers"]]
    lines += [f"- Postings analysed: {notes['postings_analysed']}"]
    lines += [f"- {n}" for n in notes["notes"]]
    return "\n".join(lines) + "\n"


def save(brief: dict) -> Path:
    slug = re.sub(r"[^a-z0-9]+", "-", f"{brief['role']} {brief['location']}".lower()).strip("-")
    folder = Path("runs") / slug
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "brief.json").write_text(json.dumps(brief, indent=2), encoding="utf-8")
    (folder / "brief.md").write_text(to_markdown(brief), encoding="utf-8")
    return folder
