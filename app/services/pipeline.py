import asyncio
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.config import settings
from app.models.job import Job
from app.collectors.greenhouse import GreenhouseCollector
from app.collectors.lever import LeverCollector
from app.collectors.remotive import RemotiveCollector
from app.collectors.yc import YCCollector
from app.services.classifier import classify, passes

COLLECTORS = [GreenhouseCollector(), LeverCollector(), RemotiveCollector(), YCCollector()]

def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)

def allowed_states_set() -> set[str]:
    return {s.strip().upper() for s in settings.allowed_states.split(",") if s.strip()}

async def collect_all() -> list[dict]:
    batches = await asyncio.gather(*[c.fetch() for c in COLLECTORS], return_exceptions=True)
    jobs = []
    for batch in batches:
        if isinstance(batch, list):
            jobs.extend(batch)
    return jobs

def save_jobs(db: Session, jobs: list[dict]) -> dict:
    stats = {
        "seen": len(jobs), "saved": 0, "updated": 0, "duplicates": 0, "blocked": 0,
        "fresh_saved": 0, "recent_saved": 0, "unknown_saved": 0,
        "us_saved": 0, "remote_us_saved": 0, "non_us_blocked": 0, "state_blocked": 0,
        "sponsor_explicit": 0, "sponsor_likely": 0, "sponsor_possible": 0,
    }
    now = utcnow(); allowed_cols = set(Job.__table__.columns.keys())
    states = allowed_states_set()
    for raw in jobs:
        j = classify(
            raw,
            settings.fresh_hours,
            settings.recent_hours,
            allowed_states=states,
            allow_unknown_location=settings.allow_unknown_location,
        )
        if not passes(
            j,
            include_unknown_posted_at=settings.include_unknown_posted_at,
            keep_recent=True,
            us_only=settings.us_only,
            min_sponsorship_score=settings.min_sponsorship_score,
        ):
            stats["blocked"] += 1
            if j.get("location_label") == "non_us": stats["non_us_blocked"] += 1
            if j.get("location_label") == "state_blocked": stats["state_blocked"] += 1
            continue
        exists = db.query(Job).filter(Job.company == j["company"], Job.title == j["title"], Job.url == j["url"]).first()
        if exists:
            exists.last_seen_at = now
            exists.posted_at = j.get("posted_at") or exists.posted_at
            exists.recency_label = j.get("recency_label") or exists.recency_label
            exists.us_location_allowed = j.get("us_location_allowed", exists.us_location_allowed)
            exists.location_label = j.get("location_label") or exists.location_label
            exists.detected_state = j.get("detected_state") or exists.detected_state
            exists.sponsorship_score = max(exists.sponsorship_score, j.get("sponsorship_score", 0.0))
            if exists.sponsorship_label in ("unknown", "possible") and j.get("sponsorship_label") not in ("unknown", "blocked"):
                exists.sponsorship_label = j["sponsorship_label"]
            stats["duplicates"] += 1; stats["updated"] += 1; continue
        payload = {k: v for k, v in j.items() if k in allowed_cols}
        payload["discovered_at"] = now; payload["last_seen_at"] = now
        db.add(Job(**payload)); stats["saved"] += 1
        stats[f"{j['recency_label']}_saved"] = stats.get(f"{j['recency_label']}_saved", 0) + 1
        stats[f"{j.get('location_label', 'unknown')}_saved"] = stats.get(f"{j.get('location_label', 'unknown')}_saved", 0) + 1
        if j["sponsorship_label"] == "explicit_sponsorship": stats["sponsor_explicit"] += 1
        if j["sponsorship_label"] == "likely_sponsor": stats["sponsor_likely"] += 1
        if j["sponsorship_label"] == "possible": stats["sponsor_possible"] += 1
    db.commit(); return stats

async def run_pipeline(db: Session) -> dict:
    return save_jobs(db, await collect_all())
