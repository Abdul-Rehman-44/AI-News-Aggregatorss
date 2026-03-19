# AI News Aggregator (PostgreSQL + Groq + Email + Web Dashboard)

An end-to-end AI news aggregation system that:
- Scrapes AI-related sources (YouTube, OpenAI, Anthropic, BBC, The Verge)
- Stores everything in **PostgreSQL**
- Creates **digests** (AI summaries) and **personalized ranking**
- Sends a daily **email digest**
- Provides a **professional web dashboard** (HTML/CSS) with search, sentiment tags, and bookmarking

## Architecture Diagram

<p align="center">
  <img src="docs/architecture.png" alt="AI News Aggregator System Architecture" width="1000" />
</p>

## Features

- **Multi-source scraping**: YouTube + RSS (OpenAI, Anthropic, BBC, The Verge)
- **Database**: PostgreSQL via SQLAlchemy
- **LLM**: Groq (OpenAI-compatible API) for digest generation + ranking + email intro
- **Email**: Gmail SMTP (app password)
- **Dashboard**: Flask + HTML/CSS/JS
  - Keyword search
  - Source filters
  - Sentiment tagging (VADER)
  - Bookmarking
  - Countdown to next daily email (12:00 AM local time)

## Project Structure (important files)

- `main.py`: entry point for the full pipeline
- `app/daily_runner.py`: pipeline orchestration
- `app/runner.py`: runs scrapers and stores results
- `app/database/`: SQLAlchemy models + repository + table creation/migrations
- `app/services/`: processing steps (transcripts, digests, email)
- `web/app.py`: Flask server (dashboard + APIs + daily email scheduler)
- `web/static/`: HTML/CSS/JS frontend assets

## Requirements

- Windows 10/11 (or any OS with Python 3.12)
- Python **3.12+**
- PostgreSQL (local install or Docker)
- A Groq API key
- A Gmail account + **App Password** (for SMTP email sending)

## Setup (Windows / PowerShell)

### 1) Create a virtual environment (recommended)

```powershell
cd "C:\path\to\ai-news-aggregator-master"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2) Install dependencies

```powershell
python -m pip install -U pip
python -m pip install .
```

### 3) Configure environment variables

Create/edit: `app/.env`

Minimum required:

```env
# LLM (Groq)
OPENAI_API_KEY=your_groq_key
OPENAI_BASE_URL=https://api.groq.com/openai/v1
OPENAI_MODEL=llama-3.3-70b-versatile

# Email (Gmail SMTP)
MY_EMAIL=your_gmail@gmail.com
APP_PASSWORD=your_16_char_app_password

# PostgreSQL
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
POSTGRES_DB=ai_news_aggregator
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
```

Optional (recommended):

```env
# YouTube transcript language preferences
YOUTUBE_TRANSCRIPT_LANGS=en,en-US,en-GB,hi,ur

# Daily digest tuning (avoid Groq rate limits)
DIGESTS_PER_RUN=5
EMAIL_MIN_YOUTUBE=2
EMAIL_RANK_POOL_SIZE=50

# Data retention (default: 30 days)
DIGEST_RETENTION_HOURS=720
```

## Database: create/update tables

Run once (safe to run multiple times):

```powershell
python app\database\create_tables.py
python -m app.database.migrate
```

## Run the Pipeline (scrape → store → digest → rank → email)

Run for the last 24 hours and email top 10:

```powershell
python main.py 24 10
```

Run for the last 7 days:

```powershell
python main.py 168 10
```

## Run the Web Dashboard

```powershell
python web\app.py
```

Open:
- `http://127.0.0.1:5000`

The dashboard can show:
- **Digests** (when available)
- plus **raw source items** as a fallback (so multi-day ranges still display items)

## Automatic Daily Email at 12:00 AM (local time)

If you keep `python web\app.py` running, it will automatically:
- send the email at **12:00 AM local machine time**
- using **only the last 24 hours** (`hours=24`)
- store a log row in Postgres table: `email_runs`

To verify:

```sql
SELECT * FROM public.email_runs ORDER BY created_at DESC;
```

## Troubleshooting

### Email not sending

- Ensure `MY_EMAIL` and `APP_PASSWORD` are correct in `app/.env`
- Gmail requires **2-step verification** + **App Password**

### Groq errors (429 Too Many Requests)

Groq can rate-limit daily token usage. Reduce workload:

```env
DIGESTS_PER_RUN=3
EMAIL_RANK_POOL_SIZE=30
```

### Postgres connection errors

- Make sure Postgres is running
- Use IPv4: `POSTGRES_HOST=127.0.0.1`
- Confirm credentials match your Postgres user/password

### Secrets safety

Do **NOT** commit `app/.env` to GitHub. Keep secrets only in env vars on your machine/host.
