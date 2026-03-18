import os
import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from flask import Flask, jsonify, request, send_from_directory
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# When executed directly (python web/app.py), the script directory is put first on
# sys.path and the project root may be missing. Ensure project root is importable.
_PROJECT_ROOT = str(Path(__file__).resolve().parents[1])
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from app.database.migrate import ensure_schema
from app.database.repository import Repository
from app.profiles.user_profile import USER_PROFILE
from app.services.process_email import send_digest_email

import threading

_NEXT_EMAIL_LOCAL: Optional[datetime] = None


def _compute_next_midnight_local() -> datetime:
    """
    Compute next local midnight based on the server's local time
    (your Windows time zone).
    """
    now = datetime.now()
    tomorrow = (now + timedelta(days=1)).date()
    return datetime(tomorrow.year, tomorrow.month, tomorrow.day, 0, 0, 0)


def _scheduler_loop():
    global _NEXT_EMAIL_LOCAL
    repo = Repository()
    hours = 24
    top_n = int(os.getenv("WEB_AUTO_TOP_N", "10"))
    while True:
        _NEXT_EMAIL_LOCAL = _compute_next_midnight_local()
        sleep_for = max(1.0, (_NEXT_EMAIL_LOCAL - datetime.now()).total_seconds())
        threading.Event().wait(sleep_for)
        result = send_digest_email(hours=hours, top_n=top_n)
        repo.create_email_run(
            hours=hours,
            top_n=top_n,
            success=bool(result.get("success")),
            subject=result.get("subject"),
            articles_count=result.get("articles_count"),
            error=result.get("error"),
        )


def _score_personalized(item: Dict[str, Any]) -> float:
    """
    Simple personalized ranking without LLM:
    - keyword match with user interests (title+summary)
    - recency boost
    """
    text = f"{item.get('title','')} {item.get('summary','')}".lower()
    interests = [x.lower() for x in USER_PROFILE.get("interests", [])]
    kw_score = 0.0
    for kw in interests:
        if not kw:
            continue
        if kw.lower() in text:
            kw_score += 2.0

    created_at = item.get("created_at")
    recency = 0.0
    if isinstance(created_at, datetime):
        age_hours = (datetime.now(timezone.utc) - created_at.replace(tzinfo=timezone.utc)).total_seconds() / 3600.0
        recency = max(0.0, 24.0 - min(24.0, age_hours)) / 24.0  # 0..1

    return kw_score + recency


def create_app() -> Flask:
    ensure_schema()
    app = Flask(__name__, static_folder="static", static_url_path="/static")
    analyzer = SentimentIntensityAnalyzer()

    # Start background scheduler thread once.
    t = threading.Thread(target=_scheduler_loop, daemon=True)
    t.start()

    @app.get("/")
    def index():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/api/me")
    def me():
        return jsonify({"name": USER_PROFILE.get("name", "User")})

    @app.get("/api/config")
    def config():
        next_local = _NEXT_EMAIL_LOCAL or _compute_next_midnight_local()
        return jsonify(
            {
                "autoEmailOnLoad": False,
                "autoDays": 1,
                "topN": int(os.getenv("WEB_AUTO_TOP_N", "10")),
                "nextEmailLocal": next_local.isoformat(),
            }
        )

    @app.post("/api/run-email")
    def run_email():
        repo = Repository()
        days = int(request.args.get("days", os.getenv("WEB_AUTO_DAYS", "15")))
        days = max(1, min(30, days))
        top_n = int(request.args.get("top_n", os.getenv("WEB_AUTO_TOP_N", "10")))
        hours = days * 24

        result = send_digest_email(hours=hours, top_n=top_n)
        run_id = repo.create_email_run(
            hours=hours,
            top_n=top_n,
            success=bool(result.get("success")),
            subject=result.get("subject"),
            articles_count=result.get("articles_count"),
            error=result.get("error"),
        )
        return jsonify({"run_id": run_id, **result})

    @app.get("/api/items")
    def items():
        """
        Query params:
        - hours (default 24)
        - q (keyword search)
        - source (youtube/openai/anthropic/bbc/all)
        - bookmarked (0/1)
        """
        repo = Repository()
        hours = int(request.args.get("hours", "24"))
        q = (request.args.get("q") or "").strip().lower()
        source = (request.args.get("source") or "all").strip().lower()
        bookmarked = request.args.get("bookmarked")

        # Primary: digests (AI summaries). Fallback: raw items from source tables.
        digests = repo.get_recent_digests(hours=hours)
        raw_items = repo.get_recent_raw_items(hours=hours, limit=500, source=source)

        # Merge: keep digests first, then raw items not already present.
        seen = {d.get("id") for d in digests}
        merged = list(digests)
        for it in raw_items:
            if it.get("id") not in seen:
                merged.append(it)
                seen.add(it.get("id"))

        if source != "all":
            merged = [d for d in merged if d.get("article_type") == source]

        if q:
            merged = [
                d
                for d in merged
                if q in (d.get("title") or "").lower()
                or q in (d.get("summary") or "").lower()
                or q in (d.get("url") or "").lower()
            ]

        if bookmarked in ("1", "true", "True"):
            bm = set(repo.list_bookmarks())
            merged = [d for d in merged if d.get("id") in bm]

        # Enrich with sentiment + bookmark
        bm = set(repo.list_bookmarks())
        out: List[Dict[str, Any]] = []
        for d in merged:
            sid = d["id"]
            text = (d.get("summary") or "")[:2000]
            vs = analyzer.polarity_scores(text)
            compound = float(vs.get("compound", 0.0))
            label = "neutral"
            if compound >= 0.2:
                label = "positive"
            elif compound <= -0.2:
                label = "negative"

            out.append(
                {
                    **d,
                    "bookmarked": sid in bm,
                    "sentiment": {"label": label, "score": compound},
                }
            )

        # Personalized ranking
        out.sort(key=_score_personalized, reverse=True)
        return jsonify(out)

    @app.post("/api/bookmarks/<path:digest_id>")
    def add_bookmark(digest_id: str):
        repo = Repository()
        repo.add_bookmark(digest_id)
        return jsonify({"ok": True})

    @app.delete("/api/bookmarks/<path:digest_id>")
    def remove_bookmark(digest_id: str):
        repo = Repository()
        repo.remove_bookmark(digest_id)
        return jsonify({"ok": True})

    return app


if __name__ == "__main__":
    app = create_app()
    port = int(os.getenv("WEB_PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=False)

