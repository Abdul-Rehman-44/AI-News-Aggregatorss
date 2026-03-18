from datetime import datetime, timedelta, timezone
from typing import List, Optional

import feedparser
import requests
from pydantic import BaseModel


class BBCArticle(BaseModel):
    title: str
    description: str
    url: str
    guid: str
    published_at: datetime
    category: Optional[str] = None


class BBCScraper:
    def __init__(self):
        self.rss_url = "https://feeds.bbci.co.uk/news/rss.xml"

    def _parse_rss(self):
        # BBC can be stricter with default python user agents.
        resp = requests.get(
            self.rss_url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; ai-news-aggregator/1.0)"},
            timeout=30,
        )
        resp.raise_for_status()
        return feedparser.parse(resp.content)

    def get_articles(self, hours: int = 24) -> List[BBCArticle]:
        try:
            feed = self._parse_rss()
        except Exception:
            return []

        if not feed.entries:
            return []

        now = datetime.now(timezone.utc)
        cutoff_time = now - timedelta(hours=hours)
        articles: List[BBCArticle] = []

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
                BBCArticle(
                    title=entry.get("title", ""),
                    description=entry.get("description", ""),
                    url=link,
                    guid=guid,
                    published_at=published_time,
                    category=category,
                )
            )

        return articles


if __name__ == "__main__":
    scraper = BBCScraper()
    items = scraper.get_articles(hours=24)
    print(f"BBC articles: {len(items)}")
