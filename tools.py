"""The jobs API, exposed as a LangChain tool."""
import os
import time

import requests
from langchain_core.tools import tool

URL = "https://api.adzuna.com/v1/api/jobs/{country}/search/1"


@tool(response_format="content_and_artifact")
def search_jobs(title: str, country_code: str, location: str = "", max_days_old: int = 30):
    """Search real job postings.

    Args:
        title: job title to search for
        country_code: two-letter code such as 'in', 'gb', 'us'
        location: city or region, empty for the whole country
        max_days_old: only return ads posted within this many days
    """
    params = {
        "app_id": os.environ["ADZUNA_APP_ID"],
        "app_key": os.environ["ADZUNA_APP_KEY"],
        "what": title,
        "results_per_page": 50,
        "max_days_old": max_days_old,
    }
    if location:
        params["where"] = location

    error = "unknown error"
    for attempt in range(3):
        try:
            response = requests.get(URL.format(country=country_code), params=params, timeout=20)
            if response.status_code == 429 or response.status_code >= 500:
                error = f"HTTP {response.status_code}"
            elif response.status_code != 200:
                # not worth retrying: bad key, bad country, bad request
                return f"Search failed: HTTP {response.status_code}", {"jobs": [], "total": 0}
            else:
                data = response.json()
                jobs = [_clean(j) for j in data.get("results", [])]
                total = data.get("count", len(jobs))
                return (f"Fetched {len(jobs)} of {total} ads matching '{title}'",
                        {"jobs": jobs, "total": total})
        except (requests.RequestException, ValueError) as exc:
            # keep only the error type: the full message contains the API key
            error = type(exc).__name__
        time.sleep(2 ** attempt)
    return f"Search failed after 3 tries: {error}", {"jobs": [], "total": 0}


def _clean(job: dict) -> dict:
    """Keep only the fields we need."""
    return {
        "id": str(job.get("id", "")),
        "title": job.get("title", ""),
        "company": (job.get("company") or {}).get("display_name", "Unknown"),
        "location": (job.get("location") or {}).get("display_name", ""),
        "description": job.get("description", ""),
        "salary_min": job.get("salary_min"),
        "salary_max": job.get("salary_max"),
        "salary_predicted": str(job.get("salary_is_predicted", "0")) == "1",
        "created": job.get("created", ""),
        "url": job.get("redirect_url", ""),
    }
