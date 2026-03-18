from datetime import datetime, timedelta, timezone
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from .models import (
    YouTubeVideo,
    OpenAIArticle,
    AnthropicArticle,
    BBCArticle,
    VergeArticle,
    Digest,
    Bookmark,
    EmailRun,
)
from .connection import get_session


class Repository:
    def __init__(self, session: Optional[Session] = None):
        self.session = session or get_session()
    
    def create_youtube_video(self, video_id: str, title: str, url: str, channel_id: str, 
                            published_at: datetime, description: str = "", transcript: Optional[str] = None) -> Optional[YouTubeVideo]:
        existing = self.session.query(YouTubeVideo).filter_by(video_id=video_id).first()
        if existing:
            return None
        video = YouTubeVideo(
            video_id=video_id,
            title=title,
            url=url,
            channel_id=channel_id,
            published_at=published_at,
            description=description,
            transcript=transcript
        )
        self.session.add(video)
        self.session.commit()
        return video
    
    def create_openai_article(self, guid: str, title: str, url: str, published_at: datetime,
                              description: str = "", category: Optional[str] = None) -> Optional[OpenAIArticle]:
        existing = self.session.query(OpenAIArticle).filter_by(guid=guid).first()
        if existing:
            return None
        article = OpenAIArticle(
            guid=guid,
            title=title,
            url=url,
            published_at=published_at,
            description=description,
            category=category
        )
        self.session.add(article)
        self.session.commit()
        return article
    
    def create_anthropic_article(self, guid: str, title: str, url: str, published_at: datetime,
                                description: str = "", category: Optional[str] = None) -> Optional[AnthropicArticle]:
        existing = self.session.query(AnthropicArticle).filter_by(guid=guid).first()
        if existing:
            return None
        article = AnthropicArticle(
            guid=guid,
            title=title,
            url=url,
            published_at=published_at,
            description=description,
            category=category
        )
        self.session.add(article)
        self.session.commit()
        return article

    def create_bbc_article(
        self,
        guid: str,
        title: str,
        url: str,
        published_at: datetime,
        description: str = "",
        category: Optional[str] = None,
    ) -> Optional[BBCArticle]:
        existing = self.session.query(BBCArticle).filter_by(guid=guid).first()
        if existing:
            return None
        article = BBCArticle(
            guid=guid,
            title=title,
            url=url,
            published_at=published_at,
            description=description,
            category=category,
        )
        self.session.add(article)
        self.session.commit()
        return article

    def create_verge_article(
        self,
        guid: str,
        title: str,
        url: str,
        published_at: datetime,
        description: str = "",
        category: Optional[str] = None,
    ) -> Optional[VergeArticle]:
        existing = self.session.query(VergeArticle).filter_by(guid=guid).first()
        if existing:
            return None
        article = VergeArticle(
            guid=guid,
            title=title,
            url=url,
            published_at=published_at,
            description=description,
            category=category,
        )
        self.session.add(article)
        self.session.commit()
        return article
    
    def bulk_create_youtube_videos(self, videos: List[dict]) -> int:
        new_videos = []
        for v in videos:
            existing = self.session.query(YouTubeVideo).filter_by(video_id=v["video_id"]).first()
            if not existing:
                new_videos.append(YouTubeVideo(
                    video_id=v["video_id"],
                    title=v["title"],
                    url=v["url"],
                    channel_id=v.get("channel_id", ""),
                    published_at=v["published_at"],
                    description=v.get("description", ""),
                    transcript=v.get("transcript")
                ))
        if new_videos:
            self.session.add_all(new_videos)
            self.session.commit()
        return len(new_videos)
    
    def bulk_create_openai_articles(self, articles: List[dict]) -> int:
        new_articles = []
        for a in articles:
            existing = self.session.query(OpenAIArticle).filter_by(guid=a["guid"]).first()
            if not existing:
                new_articles.append(OpenAIArticle(
                    guid=a["guid"],
                    title=a["title"],
                    url=a["url"],
                    published_at=a["published_at"],
                    description=a.get("description", ""),
                    category=a.get("category")
                ))
        if new_articles:
            self.session.add_all(new_articles)
            self.session.commit()
        return len(new_articles)
    
    def bulk_create_anthropic_articles(self, articles: List[dict]) -> int:
        new_articles = []
        for a in articles:
            existing = self.session.query(AnthropicArticle).filter_by(guid=a["guid"]).first()
            if not existing:
                new_articles.append(AnthropicArticle(
                    guid=a["guid"],
                    title=a["title"],
                    url=a["url"],
                    published_at=a["published_at"],
                    description=a.get("description", ""),
                    category=a.get("category")
                ))
        if new_articles:
            self.session.add_all(new_articles)
            self.session.commit()
        return len(new_articles)

    def bulk_create_bbc_articles(self, articles: List[dict]) -> int:
        new_articles = []
        for a in articles:
            existing = self.session.query(BBCArticle).filter_by(guid=a["guid"]).first()
            if not existing:
                new_articles.append(
                    BBCArticle(
                        guid=a["guid"],
                        title=a["title"],
                        url=a["url"],
                        published_at=a["published_at"],
                        description=a.get("description", ""),
                        category=a.get("category"),
                    )
                )
        if new_articles:
            self.session.add_all(new_articles)
            self.session.commit()
        return len(new_articles)

    def bulk_create_verge_articles(self, articles: List[dict]) -> int:
        new_articles = []
        for a in articles:
            existing = self.session.query(VergeArticle).filter_by(guid=a["guid"]).first()
            if not existing:
                new_articles.append(
                    VergeArticle(
                        guid=a["guid"],
                        title=a["title"],
                        url=a["url"],
                        published_at=a["published_at"],
                        description=a.get("description", ""),
                        category=a.get("category"),
                    )
                )
        if new_articles:
            self.session.add_all(new_articles)
            self.session.commit()
        return len(new_articles)
    
    def get_anthropic_articles_without_markdown(self, limit: Optional[int] = None) -> List[AnthropicArticle]:
        query = self.session.query(AnthropicArticle).filter(AnthropicArticle.markdown.is_(None))
        if limit:
            query = query.limit(limit)
        return query.all()
    
    def update_anthropic_article_markdown(self, guid: str, markdown: str) -> bool:
        article = self.session.query(AnthropicArticle).filter_by(guid=guid).first()
        if article:
            article.markdown = markdown
            self.session.commit()
            return True
        return False
    
    def get_youtube_videos_without_transcript(self, limit: Optional[int] = None) -> List[YouTubeVideo]:
        # Treat "__UNAVAILABLE__" as missing so we can retry later if
        # transcript availability changes or we improve transcript fetching.
        query = self.session.query(YouTubeVideo).filter(
            (YouTubeVideo.transcript.is_(None)) | (YouTubeVideo.transcript == "__UNAVAILABLE__")
        )
        if limit:
            query = query.limit(limit)
        return query.all()
    
    def update_youtube_video_transcript(self, video_id: str, transcript: str) -> bool:
        video = self.session.query(YouTubeVideo).filter_by(video_id=video_id).first()
        if video:
            video.transcript = transcript
            self.session.commit()
            return True
        return False
    
    def get_articles_without_digest(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        articles = []
        seen_ids = set()
        
        digests = self.session.query(Digest).all()
        for d in digests:
            seen_ids.add(f"{d.article_type}:{d.article_id}")
        
        youtube_videos = self.session.query(YouTubeVideo).filter(
            YouTubeVideo.transcript.isnot(None),
            YouTubeVideo.transcript != "__UNAVAILABLE__"
        ).order_by(YouTubeVideo.published_at.desc()).all()
        for video in youtube_videos:
            key = f"youtube:{video.video_id}"
            if key not in seen_ids:
                articles.append({
                    "type": "youtube",
                    "id": video.video_id,
                    "title": video.title,
                    "url": video.url,
                    "content": video.transcript or video.description or "",
                    "published_at": video.published_at
                })
        
        openai_articles = self.session.query(OpenAIArticle).order_by(OpenAIArticle.published_at.desc()).all()
        for article in openai_articles:
            key = f"openai:{article.guid}"
            if key not in seen_ids:
                articles.append({
                    "type": "openai",
                    "id": article.guid,
                    "title": article.title,
                    "url": article.url,
                    "content": article.description or "",
                    "published_at": article.published_at
                })
        
        bbc_articles = self.session.query(BBCArticle).order_by(BBCArticle.published_at.desc()).all()
        for article in bbc_articles:
            key = f"bbc:{article.guid}"
            if key not in seen_ids:
                articles.append(
                    {
                        "type": "bbc",
                        "id": article.guid,
                        "title": article.title,
                        "url": article.url,
                        "content": article.description or "",
                        "published_at": article.published_at,
                    }
                )

        anthropic_articles = self.session.query(AnthropicArticle).filter(
            AnthropicArticle.markdown.isnot(None)
        ).order_by(AnthropicArticle.published_at.desc()).all()
        for article in anthropic_articles:
            key = f"anthropic:{article.guid}"
            if key not in seen_ids:
                articles.append({
                    "type": "anthropic",
                    "id": article.guid,
                    "title": article.title,
                    "url": article.url,
                    "content": article.markdown or article.description or "",
                    "published_at": article.published_at
                })
        
        verge_articles = self.session.query(VergeArticle).order_by(VergeArticle.published_at.desc()).all()
        for article in verge_articles:
            key = f"verge:{article.guid}"
            if key not in seen_ids:
                articles.append(
                    {
                        "type": "verge",
                        "id": article.guid,
                        "title": article.title,
                        "url": article.url,
                        "content": article.description or "",
                        "published_at": article.published_at,
                    }
                )
        
        # Final ordering across all sources: newest first
        articles.sort(key=lambda a: (a.get("published_at") is not None, a.get("published_at")), reverse=True)

        if limit:
            articles = articles[:limit]
        
        return articles
    
    def create_digest(self, article_type: str, article_id: str, url: str, title: str, summary: str, published_at: Optional[datetime] = None) -> Optional[Digest]:
        digest_id = f"{article_type}:{article_id}"
        existing = self.session.query(Digest).filter_by(id=digest_id).first()
        if existing:
            return None
        
        if published_at:
            if published_at.tzinfo is None:
                published_at = published_at.replace(tzinfo=timezone.utc)
            created_at = published_at
        else:
            created_at = datetime.now(timezone.utc)
        
        digest = Digest(
            id=digest_id,
            article_type=article_type,
            article_id=article_id,
            url=url,
            title=title,
            summary=summary,
            created_at=created_at
        )
        self.session.add(digest)
        self.session.commit()
        return digest

    def set_digest_sentiment(self, digest_id: str, label: Optional[str], score: Optional[float]) -> bool:
        d = self.session.query(Digest).filter_by(id=digest_id).first()
        if not d:
            return False
        d.sentiment_label = label
        d.sentiment_score = score
        self.session.commit()
        return True

    def list_bookmarks(self) -> List[str]:
        rows = self.session.query(Bookmark).order_by(Bookmark.created_at.desc()).all()
        return [r.digest_id for r in rows]

    def is_bookmarked(self, digest_id: str) -> bool:
        return self.session.query(Bookmark).filter_by(digest_id=digest_id).first() is not None

    def add_bookmark(self, digest_id: str) -> bool:
        if self.is_bookmarked(digest_id):
            return True
        self.session.add(Bookmark(digest_id=digest_id))
        self.session.commit()
        return True

    def remove_bookmark(self, digest_id: str) -> bool:
        row = self.session.query(Bookmark).filter_by(digest_id=digest_id).first()
        if not row:
            return True
        self.session.delete(row)
        self.session.commit()
        return True

    def create_email_run(
        self,
        *,
        hours: int,
        top_n: int,
        success: bool,
        subject: Optional[str] = None,
        articles_count: Optional[int] = None,
        error: Optional[str] = None,
    ) -> int:
        row = EmailRun(
            hours=hours,
            top_n=top_n,
            success=success,
            subject=subject,
            articles_count=articles_count,
            error=error,
        )
        self.session.add(row)
        self.session.commit()
        return int(row.id)
    
    def get_recent_digests(self, hours: int = 24) -> List[Dict[str, Any]]:
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
        digests = self.session.query(Digest).filter(
            Digest.created_at >= cutoff_time
        ).order_by(Digest.created_at.desc()).all()
        
        return [
            {
                "id": d.id,
                "article_type": d.article_type,
                "article_id": d.article_id,
                "url": d.url,
                "title": d.title,
                "summary": d.summary,
                "created_at": d.created_at
            }
            for d in digests
        ]

    def get_recent_youtube_items(self, hours: int = 24, limit: int = 10) -> List[Dict[str, Any]]:
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
        videos = (
            self.session.query(YouTubeVideo)
            .filter(
                YouTubeVideo.published_at >= cutoff_time,
                YouTubeVideo.transcript.isnot(None),
                YouTubeVideo.transcript != "__UNAVAILABLE__",
            )
            .order_by(YouTubeVideo.published_at.desc())
            .limit(limit)
            .all()
        )
        items: List[Dict[str, Any]] = []
        for v in videos:
            items.append(
                {
                    "id": f"youtube:{v.video_id}",
                    "article_type": "youtube",
                    "article_id": v.video_id,
                    "url": v.url,
                    "title": v.title,
                    "summary": (v.transcript or v.description or "")[:600],
                    "created_at": v.published_at,
                }
            )
        return items

    def get_recent_raw_items(self, hours: int = 24, limit: int = 500, source: str = "all") -> List[Dict[str, Any]]:
        """
        Returns recent items directly from source tables (not digests).
        Shape matches get_recent_digests() so the web UI can render.
        """
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
        items: List[Dict[str, Any]] = []

        def want(s: str) -> bool:
            return source == "all" or source == s

        if want("youtube"):
            videos = (
                self.session.query(YouTubeVideo)
                .filter(
                    YouTubeVideo.published_at >= cutoff_time,
                    YouTubeVideo.transcript.isnot(None),
                    YouTubeVideo.transcript != "__UNAVAILABLE__",
                )
                .order_by(YouTubeVideo.published_at.desc())
                .limit(limit)
                .all()
            )
            for v in videos:
                items.append(
                    {
                        "id": f"youtube:{v.video_id}",
                        "article_type": "youtube",
                        "article_id": v.video_id,
                        "url": v.url,
                        "title": v.title,
                        "summary": (v.transcript or v.description or "")[:1200],
                        "created_at": v.published_at,
                    }
                )

        if want("bbc"):
            rows = (
                self.session.query(BBCArticle)
                .filter(BBCArticle.published_at >= cutoff_time)
                .order_by(BBCArticle.published_at.desc())
                .limit(limit)
                .all()
            )
            for a in rows:
                items.append(
                    {
                        "id": f"bbc:{a.guid}",
                        "article_type": "bbc",
                        "article_id": a.guid,
                        "url": a.url,
                        "title": a.title,
                        "summary": (a.description or "")[:1200],
                        "created_at": a.published_at,
                    }
                )

        if want("openai"):
            rows = (
                self.session.query(OpenAIArticle)
                .filter(OpenAIArticle.published_at >= cutoff_time)
                .order_by(OpenAIArticle.published_at.desc())
                .limit(limit)
                .all()
            )
            for a in rows:
                items.append(
                    {
                        "id": f"openai:{a.guid}",
                        "article_type": "openai",
                        "article_id": a.guid,
                        "url": a.url,
                        "title": a.title,
                        "summary": (a.description or "")[:1200],
                        "created_at": a.published_at,
                    }
                )

        if want("anthropic"):
            rows = (
                self.session.query(AnthropicArticle)
                .filter(AnthropicArticle.published_at >= cutoff_time)
                .order_by(AnthropicArticle.published_at.desc())
                .limit(limit)
                .all()
            )
            for a in rows:
                items.append(
                    {
                        "id": f"anthropic:{a.guid}",
                        "article_type": "anthropic",
                        "article_id": a.guid,
                        "url": a.url,
                        "title": a.title,
                        "summary": (a.markdown or a.description or "")[:1200],
                        "created_at": a.published_at,
                    }
                )

        if want("verge"):
            rows = (
                self.session.query(VergeArticle)
                .filter(VergeArticle.published_at >= cutoff_time)
                .order_by(VergeArticle.published_at.desc())
                .limit(limit)
                .all()
            )
            for a in rows:
                items.append(
                    {
                        "id": f"verge:{a.guid}",
                        "article_type": "verge",
                        "article_id": a.guid,
                        "url": a.url,
                        "title": a.title,
                        "summary": (a.description or "")[:1200],
                        "created_at": a.published_at,
                    }
                )

        items.sort(key=lambda x: (x.get("created_at") is not None, x.get("created_at")), reverse=True)
        return items[:limit]

    def delete_digests_older_than(self, hours: int = 24) -> int:
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
        deleted = (
            self.session.query(Digest)
            .filter(Digest.created_at < cutoff_time)
            .delete(synchronize_session=False)
        )
        self.session.commit()
        return int(deleted or 0)

