import re
from datetime import datetime, timedelta, timezone
from dateutil.parser import parse as dt_parse

ROLE_PATTERNS = {
    "software_engineer": [r"software engineer", r"software developer", r"backend engineer", r"front.?end engineer", r"full.?stack", r"python developer", r"java developer", r"application developer", r"developer i", r"developer ii"],
    "data_engineer": [r"data engineer", r"etl", r"spark", r"databricks", r"pipeline engineer", r"analytics engineer", r"data pipeline"],
    "data_scientist": [r"data scientist", r"machine learning", r"ml engineer", r"ai engineer", r"applied scientist", r"generative ai", r"llm"],
    "data_analyst": [r"data analyst", r"business analyst", r"bi analyst", r"analytics analyst", r"sql analyst", r"reporting analyst"],
}

CLEARANCE_BLOCKERS = [
    "secret clearance", "top secret", "ts/sci", "active clearance", "security clearance required",
    "dod clearance", "polygraph", "public trust required", "clearance required", "eligible for clearance"
]
CITIZEN_BLOCKERS = [
    "u.s. citizen", "us citizen", "must be a citizen", "citizenship required", "only us citizens",
    "requires us citizenship", "u.s. citizenship", "us citizenship is required"
]
NO_SPONSOR_BLOCKERS = [
    "no sponsorship", "will not sponsor", "cannot sponsor", "unable to sponsor", "not sponsor visas",
    "without visa sponsorship", "sponsorship is not available", "do not offer sponsorship",
    "not provide sponsorship", "no visa sponsorship", "must be authorized to work without sponsorship",
    "now or in the future without sponsorship", "will not sponsor applicants for work visas"
]

SPONSOR_POSITIVE = [
    "visa sponsorship available", "h-1b sponsorship", "h1b sponsorship", "sponsor h1b", "sponsor h-1b",
    "opt welcome", "cpt welcome", "stem opt", "immigration support", "work visa sponsorship",
    "sponsorship available", "eligible for sponsorship", "visa support", "transfer h1b"
]
SPONSOR_SOFT = ["equal opportunity employer", "authorization to work", "work authorization", "global mobility", "relocation assistance"]

SENIOR_BLOCKERS = ["staff", "principal", "lead ", "manager", "director", "architect", "sr.", "senior"]
JUNIOR_SIGNALS = ["junior", "entry", "new grad", "associate", "early career", "university", "graduate", "level 1", "level i", " i ", " ii "]

# Sponsorship-friendly employer boost. This is not a guarantee; it only improves ranking.
KNOWN_SPONSORS = {
    "google", "microsoft", "amazon", "meta", "apple", "stripe", "databricks", "snowflake",
    "servicenow", "nvidia", "adobe", "oracle", "salesforce", "uber", "airbnb", "coinbase",
    "doordash", "instacart", "walmart", "capital one", "jpmorgan", "goldman sachs", "visa",
    "mastercard", "paypal", "intuit", "figma", "reddit", "notion", "rippling", "brex", "asana",
    "wayfair", "roblox", "dropbox", "mongodb", "confluent", "elastic", "atlassian", "box",
    "twilio", "lyft", "pinterest", "datadog", "palantir", "splunk", "vmware", "workday",
    "cisco", "ibm", "accenture", "deloitte", "infosys", "tcs", "cognizant", "epam"
}

US_STATES = {
    "alabama":"AL", "alaska":"AK", "arizona":"AZ", "arkansas":"AR", "california":"CA", "colorado":"CO",
    "connecticut":"CT", "delaware":"DE", "florida":"FL", "georgia":"GA", "hawaii":"HI", "idaho":"ID",
    "illinois":"IL", "indiana":"IN", "iowa":"IA", "kansas":"KS", "kentucky":"KY", "louisiana":"LA",
    "maine":"ME", "maryland":"MD", "massachusetts":"MA", "michigan":"MI", "minnesota":"MN", "mississippi":"MS",
    "missouri":"MO", "montana":"MT", "nebraska":"NE", "nevada":"NV", "new hampshire":"NH", "new jersey":"NJ",
    "new mexico":"NM", "new york":"NY", "north carolina":"NC", "north dakota":"ND", "ohio":"OH", "oklahoma":"OK",
    "oregon":"OR", "pennsylvania":"PA", "rhode island":"RI", "south carolina":"SC", "south dakota":"SD",
    "tennessee":"TN", "texas":"TX", "utah":"UT", "vermont":"VT", "virginia":"VA", "washington":"WA",
    "west virginia":"WV", "wisconsin":"WI", "wyoming":"WY", "district of columbia":"DC"
}
US_ABBRS = set(US_STATES.values())
MAJOR_US_CITIES = {
    "new york", "san francisco", "seattle", "austin", "dallas", "houston", "chicago", "boston", "atlanta",
    "denver", "miami", "los angeles", "san diego", "san jose", "phoenix", "philadelphia", "charlotte",
    "raleigh", "durham", "tampa", "orlando", "plano", "irving", "frisco", "bentonville", "nashville",
    "minneapolis", "salt lake city", "portland", "pittsburgh", "jersey city", "washington dc", "washington, dc"
}
REMOTE_US_PATTERNS = [
    r"remote\s*[-(,/]?\s*(us|usa|u\.s\.|united states)",
    r"(us|usa|u\.s\.|united states)\s*[-(,/]?\s*remote",
    r"anywhere\s+in\s+(the\s+)?(us|usa|u\.s\.|united states)",
    r"within\s+(the\s+)?(us|usa|u\.s\.|united states)",
    r"us[-\s]?based", r"u\.s\.[-\s]?based"
]
NON_US_BLOCK = {
    "india", "canada", "united kingdom", "uk", "europe", "germany", "france", "spain", "ireland", "netherlands",
    "australia", "singapore", "brazil", "mexico", "poland", "romania", "portugal", "japan", "china", "taiwan",
    "philippines", "argentina", "colombia", "chile", "israel", "dubai", "uae"
}


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def normalize_text(*parts: str | None) -> str:
    return " ".join([p or "" for p in parts]).lower()


def role_family(title: str, description: str = "") -> str:
    text = normalize_text(title, description[:1000])
    for family, pats in ROLE_PATTERNS.items():
        if any(re.search(p, text) for p in pats):
            return family
    return "other"


def extract_experience(text: str) -> tuple[int | None, int | None]:
    text = text.lower(); values = []
    for m in re.finditer(r"(\d+)\s*(?:\+|plus)?\s*(?:-|to)?\s*(\d+)?\s*years?", text):
        a = int(m.group(1)); b = int(m.group(2)) if m.group(2) else a
        values.extend([a, b])
    if not values:
        if any(x in text for x in ["entry level", "new grad", "early career", "associate", "university graduate"]):
            return 0, 2
        return None, None
    return min(values), max(values)


def parse_date(value):
    if not value: return None
    if isinstance(value, (int, float)):
        if value > 10_000_000_000: value = value / 1000
        return datetime.fromtimestamp(value, tz=timezone.utc).replace(tzinfo=None)
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).replace(tzinfo=None) if value.tzinfo else value
    try:
        parsed = dt_parse(str(value))
        return parsed.astimezone(timezone.utc).replace(tzinfo=None) if parsed.tzinfo else parsed
    except Exception:
        return None


def recency_label(posted_at: datetime | None, fresh_hours: int = 24, recent_hours: int = 72) -> str:
    if not posted_at: return "unknown"
    age = utcnow() - posted_at
    if age < timedelta(0) or age <= timedelta(hours=fresh_hours): return "fresh"
    if age <= timedelta(hours=recent_hours): return "recent"
    return "old"


def location_result(location: str | None, allowed_states: set[str] | None = None, allow_unknown: bool = False) -> tuple[bool, str, str]:
    """Returns (is_allowed, label, state). label: us, remote_us, non_us, state_blocked, unknown."""
    loc_raw = location or ""
    loc = loc_raw.lower().strip()
    if not loc:
        return (allow_unknown, "unknown", "")

    # Explicit non-US wording wins, unless it also clearly says US-only remote.
    if any(re.search(p, loc) for p in REMOTE_US_PATTERNS):
        return (True, "remote_us", "")
    if any(country in loc for country in NON_US_BLOCK):
        return (False, "non_us", "")

    if "united states" in loc or re.search(r"\b(u\.s\.|usa)\b", loc):
        return (True, "us", "")

    found_state = ""
    for state_name, abbr in US_STATES.items():
        if state_name in loc or re.search(rf"\b{abbr.lower()}\b", loc):
            found_state = abbr
            break
    if found_state:
        if allowed_states and found_state not in allowed_states:
            return (False, "state_blocked", found_state)
        return (True, "us", found_state)

    if any(city in loc for city in MAJOR_US_CITIES):
        return (True, "us", "")

    if "remote" in loc:
        # Plain "Remote" is ambiguous. Keep only when user allows unknown locations.
        return (allow_unknown, "remote_unknown", "")

    return (allow_unknown, "unknown", "")


def classify(job: dict, fresh_hours: int = 24, recent_hours: int = 72, allowed_states: set[str] | None = None, allow_unknown_location: bool = False) -> dict:
    title, company, desc, loc = job.get("title", ""), job.get("company", ""), job.get("description", ""), job.get("location", "")
    text = normalize_text(title, company, desc, loc)
    exp_min, exp_max = extract_experience(text)
    family = role_family(title, desc)
    clearance = any(x in text for x in CLEARANCE_BLOCKERS)
    citizen = any(x in text for x in CITIZEN_BLOCKERS)
    no_sponsor = any(x in text for x in NO_SPONSOR_BLOCKERS)
    too_senior = any(x in normalize_text(title) for x in SENIOR_BLOCKERS) or (exp_min is not None and exp_min > 4)
    us_allowed, location_label, detected_state = location_result(loc, allowed_states, allow_unknown_location)

    score, label = 0.0, "unknown"
    if no_sponsor or citizen or clearance:
        score, label = -1.0, "blocked"
    else:
        if any(x in text for x in SPONSOR_POSITIVE): score += 0.95
        if any(x in text for x in SPONSOR_SOFT): score += 0.08
        company_lower = company.lower()
        if company_lower in KNOWN_SPONSORS or any(k in company_lower for k in KNOWN_SPONSORS): score += 0.5
        if any(x in f" {normalize_text(title)} " for x in JUNIOR_SIGNALS): score += 0.15
        if "opt" in text or "stem" in text: score += 0.12
        if score >= 0.85: label = "explicit_sponsorship"
        elif score >= 0.45: label = "likely_sponsor"
        elif score >= 0.1: label = "possible"
    posted = parse_date(job.get("posted_at"))
    return {**job, "posted_at": posted, "experience_min": exp_min, "experience_max": exp_max,
            "role_family": family, "clearance_blocked": clearance, "citizenship_blocked": citizen,
            "no_sponsorship_blocked": no_sponsor, "seniority_blocked": too_senior,
            "us_location_allowed": us_allowed, "location_label": location_label, "detected_state": detected_state,
            "sponsorship_score": round(score, 2), "sponsorship_label": label,
            "recency_label": recency_label(posted, fresh_hours, recent_hours)}


def passes(job: dict, include_unknown_posted_at: bool = False, keep_recent: bool = True, us_only: bool = True, min_sponsorship_score: float = 0.0) -> bool:
    if job["role_family"] == "other": return False
    if job["clearance_blocked"] or job["citizenship_blocked"] or job["no_sponsorship_blocked"] or job["seniority_blocked"]: return False
    if us_only and not job.get("us_location_allowed", False): return False
    if job["recency_label"] == "old": return False
    if job["recency_label"] == "unknown" and not include_unknown_posted_at: return False
    if not keep_recent and job["recency_label"] != "fresh": return False
    if job.get("sponsorship_score", 0.0) < min_sponsorship_score: return False
    return True
