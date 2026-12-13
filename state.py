"""Everything the graph remembers, plus the shapes the LLM must answer in."""
from typing import Literal, Optional, TypedDict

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


class ScoutState(TypedDict, total=False):
    user_input: str          # the original request, never changed
    request: dict            # HiringRequest as a plain dict
    qa: list[dict]           # [{"question": ..., "answer": ...}]
    clarify_rounds: int      # stops us asking forever
    postings: list[dict]     # de-duplicated job ads
    reviews: dict            # posting id -> {"relevant": bool, "skills": [...]}
    ads_matched: int         # largest total Adzuna reported for one title
    retries: int             # how many times the search was broadened
    notes: list[str]         # assumptions and errors, for the brief's run notes
    brief: dict              # the final result
