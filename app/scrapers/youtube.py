from datetime import datetime, timedelta, timezone
from typing import List, Optional
import os
import feedparser
from pydantic import BaseModel
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    NoTranscriptFound,
    TranscriptsDisabled,
    VideoUnavailable,
)
from youtube_transcript_api.proxies import WebshareProxyConfig


class Transcript(BaseModel):
    text: str
    language: Optional[str] = None


class ChannelVideo(BaseModel):
    title: str
    url: str
    video_id: str
    published_at: datetime
    description: str
    transcript: Optional[str] = None


class YouTubeScraper:
    def __init__(self):
        proxy_config = None
        proxy_username = os.getenv("PROXY_USERNAME")
        proxy_password = os.getenv("PROXY_PASSWORD")
        
        if proxy_username and proxy_password:
            proxy_config = WebshareProxyConfig(
                proxy_username=proxy_username,
                proxy_password=proxy_password
            )
        
        self.transcript_api = YouTubeTranscriptApi(proxy_config=proxy_config)

    def _preferred_languages(self) -> list[str]:
        """
        Comma-separated list of language codes to try first.
        Example: YOUTUBE_TRANSCRIPT_LANGS=en,en-US,hi,ur
        """
        raw = (os.getenv("YOUTUBE_TRANSCRIPT_LANGS") or "").strip()
        if raw:
            return [x.strip() for x in raw.split(",") if x.strip()]
        # Sensible defaults: prefer English, then common South Asian languages.
        return ["en", "en-US", "en-GB", "hi", "ur"]

    def _get_rss_url(self, channel_id: str) -> str:
        return f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"

    def _extract_video_id(self, video_url: str) -> str:
        if "youtube.com/watch?v=" in video_url:
            return video_url.split("v=")[1].split("&")[0]
        if "youtube.com/shorts/" in video_url:
            return video_url.split("shorts/")[1].split("?")[0]
        if "youtu.be/" in video_url:
            return video_url.split("youtu.be/")[1].split("?")[0]
        return video_url

    def get_transcript(self, video_id: str) -> Optional[Transcript]:
        try:
            langs = self._preferred_languages()

            # This codebase uses a youtube-transcript-api version where only
            # `fetch()` exists on the client.
            transcript = self.transcript_api.fetch(video_id, languages=langs)
            text = " ".join([snippet.text for snippet in transcript.snippets]).strip()
            return Transcript(text=text, language=None) if text else None

        except (TranscriptsDisabled, NoTranscriptFound, VideoUnavailable) as e:
            if (os.getenv("YOUTUBE_TRANSCRIPT_DEBUG") or "").strip() == "1":
                print(f"[transcript] unavailable video_id={video_id} err={type(e).__name__}: {e}")
            return None
        except Exception as e:
            if (os.getenv("YOUTUBE_TRANSCRIPT_DEBUG") or "").strip() == "1":
                print(f"[transcript] error video_id={video_id} err={type(e).__name__}: {e}")
            return None

    def get_latest_videos(self, channel_id: str, hours: int = 24) -> list[ChannelVideo]:
        feed = feedparser.parse(self._get_rss_url(channel_id))
        if not feed.entries:
            return []
        
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
        videos = []
        
        for entry in feed.entries:
            if "/shorts/" in entry.link:
                continue
            published_time = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
            if published_time >= cutoff_time:
                video_id = self._extract_video_id(entry.link)
                videos.append(ChannelVideo(
                    title=entry.title,
                    url=entry.link,
                    video_id=video_id,
                    published_at=published_time,
                    description=entry.get("summary", "")
                ))
        
        return videos

    def scrape_channel(self, channel_id: str, hours: int = 150) -> list[ChannelVideo]:
        videos = self.get_latest_videos(channel_id, hours)
        result = []
        for video in videos:
            transcript = self.get_transcript(video.video_id)
            result.append(video.model_copy(update={"transcript": transcript.text if transcript else None}))
        return result
    
    
    
if __name__ == "__main__":
    scraper = YouTubeScraper()
    transcript: Transcript = scraper.get_transcript("jqd6_bbjhS8")
    print(transcript.text)
    channel_videos: List[ChannelVideo] = scraper.scrape_channel("UCn8ujwUInbJkBhffxqAPBVQ", hours=200)
    
