# Talent Market Scout Agent

Turns a hiring request into a market brief built from real Adzuna postings.
Steps: intake, clarifying pause, search, batched analysis, broaden if too few (max 2), brief.
Briefs are saved to `runs/`.

## Known limitations
- Adzuna shortens descriptions, so skills are under-counted
- Outlook is judged from job ads only, with no data on candidate supply
- No currency conversion

## Setup
    pip install -r requirements.txt
    cp .env.example .env    # then add your keys

## Run
    python main.py "Data Analyst, Bangalore"
    python main.py "Engineer, Texas"
