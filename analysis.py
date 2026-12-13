"""Plain Python maths, so every number in the brief traces back to postings."""
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from statistics import quantiles

CURRENCY = {"in": "INR", "us": "USD", "gb": "GBP", "au": "AUD", "ca": "CAD", "sg": "SGD",
            "nz": "NZD", "za": "ZAR", "br": "BRL", "mx": "MXN", "pl": "PLN", "ch": "CHF"}
ALIASES = {"postgres": "postgresql", "js": "javascript", "reactjs": "react", "react.js": "react",
           "node": "node.js", "nodejs": "node.js", "powerbi": "power bi", "ms excel": "excel",
           "microsoft excel": "excel", "golang": "go", "c/c++": "c++", "k8s": "kubernetes",
           "amazon web services": "aws"}
MIN_SALARIES = 5
KNOWN_SKILLS = ["python", "java", "javascript", "typescript", "sql", "c++", "c#", "react",
                "angular", "node.js", "spring boot", "django", "aws", "azure", "gcp", "docker",
                "kubernetes", "git", "excel", "power bi", "tableau", "dax", "power query",
                "postgresql", "mysql", "mongodb", "spark", "snowflake", "sap", "machine learning",
                "statistics"]


def keyword_skills(text: str) -> set[str]:
    """Known skills written as whole words in the ad ("java" does not match "javascript")."""
    text = text.lower()
    return {s for s in KNOWN_SKILLS
            if re.search(rf"(?<![a-z0-9]){re.escape(s)}(?![a-z0-9+#])", text)}


def confidence(count: int) -> str:
    """High: 30+ postings. Medium: 10-29. Low: under 10."""
    return "High" if count >= 30 else "Medium" if count >= 10 else "Low"


def salary_stats(jobs: list[dict], country: str) -> dict:
    # Adzuna reports annual pay. Very small values are probably hourly or monthly.
    floor = 50_000 if country == "in" else 10_000
    values, odd = [], 0
    for job in jobs:
        pay = [p for p in (job["salary_min"], job["salary_max"]) if p]
        if not pay or job["salary_predicted"]:  # skip Adzuna's own guesses
            continue
        middle = sum(pay) / len(pay)
        if middle < floor:
            odd += 1
        else:
            values.append(middle)
    stats = {"disclosed": len(values), "excluded_as_odd": odd,
             "share_disclosed": round(100 * len(values) / len(jobs)) if jobs else 0,
             "currency": CURRENCY.get(country, "EUR"), "period": "year"}
    if len(values) >= MIN_SALARIES:
        p25, median, p75 = quantiles(values, n=4, method="inclusive")
        stats.update(p25=round(p25), median=round(median), p75=round(p75))
    return stats


def skill_counts(jobs: list[dict], reviews: dict) -> list[tuple[str, int]]:
    counts = Counter()
    for job in jobs:
        names = {s.strip().lower() for s in reviews[job["id"]]["skills"] if s.strip()}
        counts.update({ALIASES.get(n, n) for n in names})  # once per posting
    return counts.most_common(10)


def company_name(name: str) -> str:
    """"Oracle Corporation" and "Oracle" are one employer."""
    short = re.sub(r"[,\s]+(corporation|corp|incorporated|inc|llc|ltd|limited|pvt)\.?$", "",
                   name.strip(), flags=re.I)
    return re.sub(r"[,\s]+(pvt|private)\.?$", "", short, flags=re.I)


def market_stats(jobs: list[dict], reviews: dict, country: str) -> dict:
    week_ago = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%d")
    employers = Counter(company_name(j["company"]) for j in jobs if j["company"] != "Unknown")
    return {
        "relevant_postings": len(jobs),
        "posted_last_7_days": sum(j["created"][:10] >= week_ago for j in jobs),
        "top_employers": employers.most_common(5),
        "salary": salary_stats(jobs, country),
        "top_skills": skill_counts(jobs, reviews),
    }
