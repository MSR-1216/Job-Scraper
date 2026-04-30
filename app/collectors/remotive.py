import httpx
from app.collectors.base import Collector
from app.config import settings

class RemotiveCollector(Collector):
    name = "remotive"

    async def fetch(self) -> list[dict]:
        results = []
        queries = ["software engineer", "data engineer", "data scientist", "data analyst"]
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            for q in queries:
                try:
                    r = await client.get("https://remotive.com/api/remote-jobs", params={"search": q})
                    if r.status_code != 200:
                        continue
                    for j in r.json().get("jobs", [])[: settings.max_jobs_per_source]:
                        results.append({
                            "source": self.name,
                            "company": j.get("company_name", ""),
                            "title": j.get("title", ""),
                            "location": j.get("candidate_required_location", "Remote"),
                            "url": j.get("url", ""),
                            "posted_at": j.get("publication_date"),
                            "description": j.get("description", ""),
                            "raw": str(j)[:10000],
                        })
                except Exception:
                    continue
        return results
