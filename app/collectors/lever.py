import httpx
from app.collectors.base import Collector
from app.config import settings

LEVER_COMPANIES = [
    "netflix", "nvidia", "scaleai", "anduril", "ramp", "plaid", "chime", "rubrik", "samsara", "box", "openai"
]

class LeverCollector(Collector):
    name = "lever"

    async def fetch(self) -> list[dict]:
        results = []
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            for company in LEVER_COMPANIES:
                url = f"https://api.lever.co/v0/postings/{company}?mode=json"
                try:
                    r = await client.get(url)
                    if r.status_code != 200:
                        continue
                    for j in r.json()[: settings.max_jobs_per_source]:
                        desc = "\n".join([j.get("descriptionPlain", ""), j.get("additionalPlain", "")])
                        results.append({
                            "source": self.name,
                            "company": company,
                            "title": j.get("text", ""),
                            "location": j.get("categories", {}).get("location", ""),
                            "url": j.get("hostedUrl", ""),
                            "posted_at": j.get("createdAt"),
                            "description": desc,
                            "raw": str(j)[:10000],
                        })
                except Exception:
                    continue
        return results
