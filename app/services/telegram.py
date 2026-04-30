import httpx
from app.config import settings
from app.models.job import Job

async def send_telegram(text: str) -> bool:
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        return False
    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.post(url, json={"chat_id": settings.telegram_chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True})
        return r.status_code == 200

def format_job(job: Job) -> str:
    posted = job.posted_at.strftime("%Y-%m-%d %H:%M UTC") if job.posted_at else "unknown"
    return (
        f"<b>{job.title}</b>\n"
        f"Company: {job.company}\n"
        f"Location: {job.location}\n"
        f"Posted: {posted} ({job.recency_label})\n"
        f"Role: {job.role_family}\n"
        f"Sponsorship: {job.sponsorship_label} ({job.sponsorship_score})\n"
        f"Source: {job.source}\n"
        f"{job.url}"
    )
