import logging
import os
from dotenv import load_dotenv

load_dotenv()

from app.agent.email_agent import EmailAgent, RankedArticleDetail, EmailDigestResponse
from app.agent.curator_agent import CuratorAgent
from app.profiles.user_profile import USER_PROFILE
from app.database.repository import Repository
from app.services.email import send_email, digest_to_html

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


def generate_email_digest(hours: int = 24, top_n: int = 10) -> EmailDigestResponse:
    curator = CuratorAgent(USER_PROFILE)
    email_agent = EmailAgent(USER_PROFILE)
    repo = Repository()
    
    digests = repo.get_recent_digests(hours=hours)
    total = len(digests)
    
    if total == 0:
        logger.warning(f"No digests found from the last {hours} hours")
        raise ValueError("No digests available")
    
    # Rank only a recent "pool" so the email reflects the latest items.
    # Defaults to max(50, top_n*5) but can be overridden.
    default_pool = max(50, top_n * 5)
    pool_size = int(os.getenv("EMAIL_RANK_POOL_SIZE", str(default_pool)))
    digests_for_ranking = digests[:pool_size]

    # Ensure YouTube is represented when available (so emails don't look like "no YouTube").
    min_youtube = int(os.getenv("EMAIL_MIN_YOUTUBE", "2"))
    if min_youtube > 0:
        youtube_digests = [d for d in digests if d.get("article_type") == "youtube"]
        have_youtube = sum(1 for d in digests_for_ranking if d.get("article_type") == "youtube")
        if have_youtube < min_youtube and youtube_digests:
            need = min(min_youtube - have_youtube, len(youtube_digests))
            extra = []
            for d in youtube_digests:
                if d not in digests_for_ranking:
                    extra.append(d)
                if len(extra) >= need:
                    break
            digests_for_ranking = (extra + digests_for_ranking)[:pool_size]
        # If we still don't have enough YouTube digests, fall back to recent YouTube videos
        # so the email always includes some video items.
        have_youtube = sum(1 for d in digests_for_ranking if d.get("article_type") == "youtube")
        if have_youtube < min_youtube:
            fallback = repo.get_recent_youtube_items(hours=hours, limit=min_youtube * 2)
            if fallback:
                existing_ids = {d.get("id") for d in digests_for_ranking}
                to_add = []
                for d in fallback:
                    if d.get("id") not in existing_ids:
                        to_add.append(d)
                    if len(to_add) >= (min_youtube - have_youtube):
                        break
                if to_add:
                    digests_for_ranking = (to_add + digests_for_ranking)[:pool_size]

    logger.info(f"Ranking {len(digests_for_ranking)}/{total} most recent digests for email generation")
    ranked_articles = curator.rank_digests(digests_for_ranking)

    if not ranked_articles:
        # If LLM-based ranking fails (e.g. API issues), fall back to a simple
        # non-LLM ranking so the pipeline can still succeed.
        logger.warning("Failed to rank digests with LLM – falling back to default ordering")
        top_digests = digests_for_ranking[:top_n]
        article_details = [
            RankedArticleDetail(
                digest_id=d["id"],
                rank=idx + 1,
                relevance_score=5.0,
                reasoning="Fallback ranking without LLM.",
                title=d.get("title", ""),
                summary=d.get("summary", ""),
                url=d.get("url", ""),
                article_type=d.get("article_type", ""),
            )
            for idx, d in enumerate(top_digests)
        ]
    else:
        logger.info(f"Generating email digest with top {top_n} articles")
        article_details = [
            RankedArticleDetail(
                digest_id=a.digest_id,
                rank=a.rank,
                relevance_score=a.relevance_score,
                reasoning=a.reasoning,
                title=next((d["title"] for d in digests_for_ranking if d["id"] == a.digest_id), ""),
                summary=next((d["summary"] for d in digests_for_ranking if d["id"] == a.digest_id), ""),
                url=next((d["url"] for d in digests_for_ranking if d["id"] == a.digest_id), ""),
                article_type=next((d["article_type"] for d in digests_for_ranking if d["id"] == a.digest_id), "")
            )
            for a in ranked_articles
        ]
    
    email_digest = email_agent.create_email_digest_response(
        ranked_articles=article_details,
        total_ranked=len(ranked_articles),
        limit=top_n
    )
    
    logger.info("Email digest generated successfully")
    logger.info(f"\n=== Email Introduction ===")
    logger.info(email_digest.introduction.greeting)
    logger.info(f"\n{email_digest.introduction.introduction}")
    
    return email_digest


def send_digest_email(hours: int = 24, top_n: int = 10) -> dict:
    try:
        result = generate_email_digest(hours=hours, top_n=top_n)
        markdown_content = result.to_markdown()
        html_content = digest_to_html(result)
        
        subject = f"Daily AI News Digest - {result.introduction.greeting.split('for ')[-1] if 'for ' in result.introduction.greeting else 'Today'}"
        
        send_email(
            subject=subject,
            body_text=markdown_content,
            body_html=html_content
        )
        
        logger.info("Email sent successfully!")
        return {
            "success": True,
            "subject": subject,
            "articles_count": len(result.articles)
        }
    except ValueError as e:
        logger.error(f"Error sending email: {e}")
        return {
            "success": False,
            "error": str(e)
        }


if __name__ == "__main__":
    result = send_digest_email(hours=24, top_n=10)
    if result["success"]:
        print("\n=== Email Digest Sent ===")
        print(f"Subject: {result['subject']}")
        print(f"Articles: {result['articles_count']}")
    else:
        print(f"Error: {result['error']}")

