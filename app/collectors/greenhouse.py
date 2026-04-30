import httpx
from app.collectors.base import Collector
from app.config import settings

GREENHOUSE_COMPANIES = [
    "stripe", "airbnb", "coinbase", "doordash", "instacart", "databricks", "figma", "reddit",
    "notion", "scaleai", "rippling", "benchling", "robinhood", "affirm", "asana", "brex"
]

class GreenhouseCollector(Collector):
    name = "greenhouse"

    async def fetch(self) -> list[dict]:
        results = []
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            for company in GREENHOUSE_COMPANIES:
                url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs?content=true"
                try:
                    r = await client.get(url)
                    if r.status_code != 200:
                        continue
                    for j in r.json().get("jobs", [])[: settings.max_jobs_per_source]:
                        loc = ", ".join([o.get("name", "") for o in j.get("offices", [])]) or j.get("location", {}).get("name", "")
                        results.append({
                            "source": self.name,
                            "company": company,
                            "title": j.get("title", ""),
                            "location": loc,
                            "url": j.get("absolute_url", ""),
                            "posted_at": j.get("updated_at"),
                            "description": j.get("content", ""),
                            "raw": str(j)[:10000],
                        })
                except Exception:
                    continue
        return results
