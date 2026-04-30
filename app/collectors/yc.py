import httpx
from bs4 import BeautifulSoup
from app.collectors.base import Collector

class YCCollector(Collector):
    name = "yc_workatastartup"

    async def fetch(self) -> list[dict]:
        # Public pages can change often; this collector is intentionally best-effort.
        url = "https://www.ycombinator.com/jobs"
        results = []
        try:
            async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
                r = await client.get(url)
            if r.status_code != 200:
                return []
            soup = BeautifulSoup(r.text, "html.parser")
            for a in soup.find_all("a", href=True):
                text = " ".join(a.get_text(" ").split())
                href = a["href"]
                if any(k in text.lower() for k in ["engineer", "data", "analyst", "scientist"]):
                    results.append({
                        "source": self.name,
                        "company": "YC company",
                        "title": text[:250],
                        "location": "US/Remote",
                        "url": href if href.startswith("http") else f"https://www.ycombinator.com{href}",
                        "posted_at": None,
                        "description": text,
                        "raw": text,
                    })
        except Exception:
            return []
        return results[:80]
