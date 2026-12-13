"""Everything the graph remembers, plus the shapes the LLM must answer in."""
import operator
from typing import Annotated, Literal, Optional, TypedDict

from pydantic import BaseModel, Field


class HiringRequest(BaseModel):
    """What the LLM must return after reading the user's request."""
    role: str = Field(description="Job title, e.g. 'Data Analyst'")
    location: str = Field(description="City or region. Empty string if country-wide")
    country_code: Literal[
        "at", "au", "be", "br", "ca", "ch", "de", "es", "fr", "gb",
        "in", "it", "mx", "nl", "nz", "pl", "sg", "us", "za",
    ] = Field(description="Two-letter country code of the location")
    seniority: Optional[str] = None
    work_mode: Optional[str] = Field(default=None, description="remote, hybrid or on-site")
    currency: Optional[str] = None
    questions: list[str] = Field(
        default_factory=list,
        max_length=3,
        description="1-3 clarifying questions ONLY if the role or location is ambiguous, else empty",
    )


class PostingReview(BaseModel):
    number: int = Field(description="The posting's number in the list")
    relevant: bool = Field(description="Is this really the requested job?")
    skills: list[str] = Field(description="Skills the ad text actually names; empty if none")


class BatchReview(BaseModel):
    reviews: list[PostingReview]


class Narrative(BaseModel):
    """The only parts of the brief the LLM writes. All numbers come from Python."""
    summary: str = Field(description="2-3 sentences on the market for this role and location")
    job_title: str = Field(description="Suggested job title for the ad")
    outlook: Literal["Favourable", "Competitive", "Hard to fill"]
    outlook_reason: str = Field(description="One line, based only on the figures given")


class Insight(BaseModel):
    finding: str
    confidence: Literal["High", "Medium", "Low"]
    postings: int = Field(ge=0, description="How many postings are behind the finding")


class Recommendations(BaseModel):
    job_title: str
    salary_band: str
    top_skills: list[str]


class Outlook(BaseModel):
    rating: Literal["Favourable", "Competitive", "Hard to fill"]
    reason: str


class RunNotes(BaseModel):
    questions_and_answers: list[dict]
    postings_analysed: int
    notes: list[str]


class MarketBrief(BaseModel):
    """The final output. Building it validates every field."""
    role: str
    location: str
    summary: str
    insights: list[Insight]
    recommendations: Recommendations
    outlook: Outlook
    run_notes: RunNotes


class ScoutState(TypedDict, total=False):
    user_input: str          # the original request, never changed
    request: dict            # HiringRequest as a plain dict
    qa: list[dict]           # [{"question": ..., "answer": ...}]
    clarify_rounds: int      # stops us asking forever
    postings: list[dict]     # de-duplicated job ads
    plan: dict               # {"titles": [...], "location": str}, approved by the user
    reviews: Annotated[dict, operator.or_]  # posting id -> review; parallel batches merge
    ads_matched: int         # largest total Adzuna reported for one title
    retries: int             # how many times the search was broadened
    notes: Annotated[list[str], operator.add]  # nodes return only their NEW notes
    brief: dict              # the final result
