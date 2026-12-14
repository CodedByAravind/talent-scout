# Talent Market Scout Agent

A human-in-the-loop agent, built with LangGraph and LangChain, that turns a hiring request such as
"Data Analyst, Bangalore" into a short market brief based on real [Adzuna](https://developer.adzuna.com) postings:
demand, pay, skills and how hard the role may be to hire.

- **Live app:** https://talent-scout-fqse7dg8glwjqehiduribw.streamlit.app/
- **Demo video:** https://www.loom.com/share/b27ffdd9ca864dcab492dac9db67d0b6
- **Write-up:** [WRITEUP.md](WRITEUP.md)
- **Sample runs:** [samples/](samples/)

The live app may take a moment to wake up. It runs on free API quotas, so it can stop working
after many searches in one day.

## How it works

```mermaid
flowchart TD
    S([Request]) --> intake
    intake -- unclear --> ask_user[ask_user: pause]
    ask_user --> intake
    intake -- clear --> plan_search
    plan_search --> review_plan[review_plan: pause]
    review_plan --> fetch
    fetch -- one per batch --> analyse_batch
    fetch -- nothing new --> collect
    analyse_batch --> collect
    collect -- "under 20 relevant, max 2 retries" --> broaden
    broaden --> fetch
    collect -- otherwise --> write_brief
    write_brief --> E([Brief as JSON and Markdown])
```

1. Reads the request, and asks up to 3 questions if the role or location is unclear.
2. Proposes job titles to search, which you approve or edit.
3. Fetches postings from Adzuna and removes duplicates.
4. Reviews them in parallel batches for relevance and skills.
5. If fewer than 20 are relevant, searches further back (60 days), then across the whole country (90 days).
6. Computes the figures in Python and has the model word the summary and outlook.

## Setup

You need Python 3.11, a [Gemini API key](https://aistudio.google.com) and a free Adzuna app ID and key.

```bash
git clone https://github.com/CodedByAravind/talent-scout.git
cd talent-scout
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
```

Then add your keys to `.env`.

| Variable | Purpose |
|---|---|
| `GOOGLE_API_KEY` | Gemini API key |
| `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | Adzuna credentials |
| `GEMINI_MODEL` | Main model |
| `GEMINI_FALLBACK_MODEL` | Used when the main model fails during analysis, planning or writing |

## Run

```bash
python main.py "Data Analyst, Bangalore"    # clear request: no questions, only plan approval
python main.py "Engineer, Texas"            # ambiguous request: asks questions first
streamlit run app.py                        # web UI
```

At the plan step in the terminal, press Enter twice to approve. Terminal runs are saved to `runs/`.

## Project layout

| File | Contents |
|---|---|
| `graph.py` | The LangGraph graph |
| `nodes.py` | The steps and routing decisions |
| `state.py` | Graph state and Pydantic models |
| `tools.py` | Adzuna search as a LangChain tool |
| `analysis.py` | Salary, skill and confidence calculations |
| `report.py` | Markdown and JSON output |
| `main.py`, `app.py` | Terminal and web interfaces |

## Confidence tags

| Tag | Postings behind the finding |
|---|---|
| High | 30 or more |
| Medium | 10 to 29 |
| Low | Under 10 |

The tag reflects the number of postings only, not how strongly they agree. The total ad count
reported by Adzuna is always marked Medium, because it is not checked for relevance.

## Known limitations

- Adzuna shortens job descriptions, so skills are under-counted.
- Few ads disclose pay, so salary ranges can rest on a small sample. No range is shown below 5.
- Salaries are assumed to be annual. Implausibly small values are dropped, not converted.
- No currency conversion.
- The outlook is judged from job ads only, with no data on candidate supply.
- Only countries covered by the Adzuna country list in `state.py` work. A place elsewhere may be
  mapped to the wrong country.
- Duplicates are matched on exact title, company and location, so reposts can slip through.
- The skill keyword list leans towards technology and data roles.
- No memory between runs, and no automated tests in the repository.
