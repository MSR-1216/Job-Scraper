from datetime import datetime, timezone
from fastapi import FastAPI, Depends, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.config import settings
from app.db import init_db, get_db, SessionLocal
from app.models.job import Job
from app.services.pipeline import run_pipeline
from app.services.telegram import send_telegram, format_job

app = FastAPI(title=settings.app_name)
templates = Jinja2Templates(directory="app/templates")
scheduler = AsyncIOScheduler()

def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)

@app.on_event("startup")
async def startup():
    init_db()
    scheduler.add_job(scheduled_run, "interval", minutes=settings.run_interval_minutes, id="job_pipeline", replace_existing=True)
    scheduler.start()

@app.on_event("shutdown")
async def shutdown():
    scheduler.shutdown(wait=False)

async def alert_fresh_jobs(db: Session):
    jobs = (db.query(Job)
        .filter(Job.recency_label == "fresh", Job.alert_sent == False, Job.sponsorship_score >= settings.alert_min_sponsorship_score)  # noqa: E712
        .order_by(desc(Job.sponsorship_score), desc(Job.posted_at), desc(Job.discovered_at))
        .limit(settings.alert_batch_size)
        .all())
    if not jobs:
        return 0
    msg = "🔥 NEW WITHIN 24 HOURS — US visa-friendly jobs:\n\n" + "\n\n".join(format_job(j) for j in jobs)
    await send_telegram(msg[:3900])
    for j in jobs:
        j.alert_sent = True
    db.commit()
    return len(jobs)

async def scheduled_run():
    db = SessionLocal()
    try:
        await run_pipeline(db)
        await alert_fresh_jobs(db)
    finally:
        db.close()

@app.get("/")
def dashboard(request: Request, q: str = "", role: str = "", sponsor: str = "", recency: str = "fresh", location: str = "", state: str = "", db: Session = Depends(get_db)):
    query = db.query(Job)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Job.title.ilike(like), Job.company.ilike(like), Job.location.ilike(like)))
    if role:
        query = query.filter(Job.role_family == role)
    if sponsor:
        query = query.filter(Job.sponsorship_label == sponsor)
    if recency:
        query = query.filter(Job.recency_label == recency)
    if location:
        query = query.filter(Job.location_label == location)
    if state:
        query = query.filter(Job.detected_state == state.upper())
    jobs = query.order_by(desc(Job.sponsorship_score), desc(Job.posted_at), desc(Job.discovered_at)).limit(300).all()
    total = db.query(Job).count()
    fresh = db.query(Job).filter(Job.recency_label == "fresh").count()
    recent = db.query(Job).filter(Job.recency_label == "recent").count()
    explicit = db.query(Job).filter(Job.sponsorship_label == "explicit_sponsorship").count()
    likely = db.query(Job).filter(Job.sponsorship_label == "likely_sponsor").count()
    possible = db.query(Job).filter(Job.sponsorship_label.in_(["possible", "unknown"])).count()
    us_count = db.query(Job).filter(Job.us_location_allowed == True).count()  # noqa: E712
    remote_us = db.query(Job).filter(Job.location_label == "remote_us").count()
    states = [r[0] for r in db.query(Job.detected_state).filter(Job.detected_state != "").distinct().order_by(Job.detected_state).all()]
    return templates.TemplateResponse("index.html", {
        "request": request, "app_name": settings.app_name, "jobs": jobs, "q": q, "role": role, "sponsor": sponsor, "recency": recency,
        "location": location, "state": state,
        "roles": ["software_engineer", "data_engineer", "data_scientist", "data_analyst"],
        "sponsors": ["explicit_sponsorship", "likely_sponsor", "possible", "unknown"],
        "recencies": ["fresh", "recent", "unknown"],
        "locations": ["us", "remote_us", "remote_unknown", "unknown"], "states": states,
        "total": total, "fresh": fresh, "recent": recent, "explicit": explicit, "likely": likely, "possible": possible,
        "us_count": us_count, "remote_us": remote_us,
        "fresh_hours": settings.fresh_hours, "recent_hours": settings.recent_hours,
        "us_only": settings.us_only, "allowed_states": settings.allowed_states or "All US states",
        "min_sponsorship_score": settings.min_sponsorship_score, "alert_min_sponsorship_score": settings.alert_min_sponsorship_score,
    })

@app.post("/run")
async def run_now(db: Session = Depends(get_db)):
    await run_pipeline(db)
    await alert_fresh_jobs(db)
    return RedirectResponse("/", status_code=303)

@app.get("/api/jobs")
def api_jobs(recency: str = "", role: str = "", state: str = "", db: Session = Depends(get_db)):
    query = db.query(Job)
    if recency:
        query = query.filter(Job.recency_label == recency)
    if role:
        query = query.filter(Job.role_family == role)
    if state:
        query = query.filter(Job.detected_state == state.upper())
    jobs = query.order_by(desc(Job.sponsorship_score), desc(Job.posted_at), desc(Job.discovered_at)).limit(500).all()
    return [{
        "title": j.title, "company": j.company, "location": j.location, "url": j.url,
        "source": j.source, "role_family": j.role_family, "sponsorship_label": j.sponsorship_label,
        "sponsorship_score": j.sponsorship_score, "experience_min": j.experience_min, "experience_max": j.experience_max,
        "recency_label": j.recency_label, "posted_at": j.posted_at.isoformat() if j.posted_at else None,
        "location_label": j.location_label, "detected_state": j.detected_state, "us_location_allowed": j.us_location_allowed,
        "discovered_at": j.discovered_at.isoformat(), "alert_sent": j.alert_sent
    } for j in jobs]

@app.get("/health")
def health():
    return {"status": "ok", "mode": "next-level-real-time", "fresh_hours": settings.fresh_hours, "us_only": settings.us_only}
