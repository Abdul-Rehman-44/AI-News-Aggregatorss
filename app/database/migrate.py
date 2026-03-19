from sqlalchemy import text

from app.database.connection import engine
from app.database.models import Base


def ensure_schema():
    """
    Lightweight migration without Alembic.
    - Creates base tables if missing
    - Adds sentiment columns to digests if missing
    - Creates bookmarks table if missing
    """
    # Ensure the core ORM tables exist first (new/empty database).
    Base.metadata.create_all(bind=engine)

    with engine.begin() as conn:
        # Add columns if not exist (Postgres)
        conn.execute(text("ALTER TABLE IF EXISTS digests ADD COLUMN IF NOT EXISTS sentiment_label varchar"))
        conn.execute(text("ALTER TABLE IF EXISTS digests ADD COLUMN IF NOT EXISTS sentiment_score double precision"))

        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS bookmarks (
                    digest_id varchar PRIMARY KEY,
                    created_at timestamp without time zone DEFAULT now()
                )
                """
            )
        )

        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS email_runs (
                    id bigserial PRIMARY KEY,
                    created_at timestamp without time zone DEFAULT now(),
                    hours integer NOT NULL,
                    top_n integer NOT NULL,
                    success boolean NOT NULL,
                    subject varchar,
                    articles_count integer,
                    error text
                )
                """
            )
        )


if __name__ == "__main__":
    ensure_schema()
    print("Migration complete")

