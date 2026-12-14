# Talent Market Scout Agent: write-up

Aravind N S · [Code](https://github.com/CodedByAravind/talent-scout) · [Live app](https://talent-scout-fqse7dg8glwjqehiduribw.streamlit.app/) · Demo: https://www.loom.com/share/b27ffdd9ca864dcab492dac9db67d0b6

## Architecture

A LangGraph `StateGraph`: `intake → plan_search → review_plan → fetch → analyse_batch → collect → write_brief`,
with `ask_user` for clarification and `broaden` for retries (diagram in the README).

The typed state holds the request, questions and answers, the approved plan, postings, per-posting reviews,
retry count, run notes and the brief. `reviews` and `notes` have reducers, so parallel batches can write safely.

Decisions:
- **Model for language, Python for numbers.** The model reads the request, proposes titles, judges relevance,
  picks out skills and words the summary and outlook. Python computes medians, quartiles, counts and confidence.
- **"Enough postings?" comes after analysis**, so it counts relevant ads, not raw search results.
- **Bounded choices.** The model proposes alternative titles through the bound tool; code always searches the
  typed role and controls location and dates.
- **Structured output** through Pydantic for the request, batch reviews, wording and final brief.
- **Batches of 40**, run in parallel with `Send`. Only new postings are analysed after a retry.

## Human-in-the-loop

1. `ask_user` pauses when the role or location is ambiguous (at most 2 rounds, then it proceeds).
2. `review_plan` pauses so the user can approve or edit the titles and location.

Both use `interrupt()` and resume with `Command(resume=...)` on the same `thread_id`, using `MemorySaver`.
A node re-runs from its start on resume, so the pause nodes contain no model or API calls.

## Failure modes

- **Skills are under-counted.** Adzuna cuts descriptions short; in the samples, fewer than a third of
  relevant ads name any skill. A keyword check supplements the model, but leans towards tech roles.
- **Confidence can overstate.** It depends only on how many postings are behind a finding.
- **Pay evidence is thin.** In the samples only about 10–20% of ads disclose it. Monthly pay could pass as annual.
- **The outlook is weak.** There is no candidate supply data, and busy roles tend to be rated "Competitive".
- **Unsupported countries** (for example the UAE) can be mapped to the wrong country.
- **Free-tier limits.** I hit the 20 requests a day limit on one model during testing. Retries and a fallback
  model help, but do not remove the limit.
- **Zero results** still carry a placeholder outlook, labelled as having no evidence.
- Each search reads only the first 50 results, so the agent can widen to the whole country before checking every local ad.

## What's next

1. Reject unsupported countries clearly.
2. Get fuller job descriptions from a source that permits it, to improve skill counts.
3. Base confidence on consistency as well as sample size, and add supply signals to the outlook.
4. Add a test set and evals for relevance and skill extraction, to catch regressions when prompts or models change.
5. Add a LangGraph Store for user preferences, with currency conversion.
