from datetime import datetime, timedelta, timezone
from typing import List, Optional

import feedparser
import requests
from pydantic import BaseModel


class VergeArticle(BaseModel):
    title: str
    description: str
    url: str
    guid: str
    published_at: datetime
    category: Optional[str] = None


class VergeScraper:
    def __init__(self):
        self.rss_url = "https://www.theverge.com/rss/index.xml"

    def _parse_rss(self):
        resp = requests.get(
            self.rss_url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; ai-news-aggregator/1.0)"},
            timeout=30,
        )
        resp.raise_for_status()
        return feedparser.parse(resp.content)

    def get_articles(self, hours: int = 24) -> List[VergeArticle]:
        try:
            feed = self._parse_rss()
        except Exception:
            return []

        if not feed.entries:
            return []

        now = datetime.now(timezone.utc)
        cutoff_time = now - timedelta(hours=hours)
        articles: List[VergeArticle] = []

        for entry in feed.entries:
            published_parsed = getattr(entry, "published_parsed", None)
            if not published_parsed:
                continue

            published_time = datetime(*published_parsed[:6], tzinfo=timezone.utc)
            if published_time < cutoff_time:
                continue

            link = entry.get("link", "") or ""
            guid = entry.get("id") or entry.get("guid") or link
            if not guid:
                continue

            category = None
            if entry.get("tags"):
                category = entry.get("tags", [{}])[0].get("term")

            articles.append(
                VergeArticle(
                    title=entry.get("title", ""),
                    description=entry.get("summary", "") or entry.get("description", ""),
                    url=link,
                    guid=guid,
                    published_at=published_time,
                    category=category,
                )
            )

        return articles


if __name__ == "__main__":
    scraper = VergeScraper()
    items = scraper.get_articles(hours=24)
    print(f"Verge articles: {len(items)}")

