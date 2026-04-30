# Visa-Friendly Job Pipeline — Next-Level Real-Time Mode

Employer-focused crawler for US roles:

- Software Engineer / Software Developer
- Data Engineer
- Data Scientist / AI / ML Engineer
- Data Analyst / BI Analyst
- 1–4 years / early-career-friendly roles
- Blocks secret/top-secret/security-clearance roles
- Blocks US-citizen-only roles
- Blocks explicit no-sponsorship roles
- Sponsorship scoring: explicit, likely, possible, unknown
- US-only filtering with remote-US and state controls

## What changed in this next-level upgrade

### 1. Strict US-only filtering

The pipeline keeps jobs that clearly look like:

- United States / USA / U.S.
- Remote US / US Remote / Anywhere in US
- US state names or abbreviations
- Major US cities such as Dallas, Austin, Seattle, New York, Chicago, Boston, Atlanta, Charlotte, etc.

It rejects obvious non-US locations such as India, Canada, UK, Europe, Germany, Australia, Singapore, Brazil, and Mexico.

Plain `Remote` is treated as ambiguous and excluded by default.

### 2. Optional state-level filtering

In `.env`:

```env
ALLOWED_STATES=TX,CA,NY,NJ,IL
```

Empty means all US states are allowed.

### 3. Sponsorship scoring controls

In `.env`:

```env
MIN_SPONSORSHIP_SCORE=0.0
ALERT_MIN_SPONSORSHIP_SCORE=0.1
```

Suggested modes:

- `0.0` = keep all non-blocked US jobs in dashboard
- `0.1` = hide totally unknown sponsorship jobs
- `0.45` = mostly likely sponsors + explicit sponsors
- `0.85` = explicit sponsorship only

### 4. Real-time alerting

Telegram alerts are still sent only for `fresh` jobs posted within the last `FRESH_HOURS`, default 24, and only once per job.

## Setup without Docker

```bash
cd job-pipeline
python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
# source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open:

```text
http://localhost:8000
```

Do not open `http://0.0.0.0:8000` in your browser. Use `localhost`.

## Docker setup

```bash
cp .env.example .env
docker compose up --build
```

Open:

```text
http://localhost:8000
```

## Important after upgrading an older copy

If you used an older version and the app errors because of missing database columns, either:

```bash
rm jobs.db
```

or on Windows PowerShell:

```powershell
Remove-Item .\jobs.db -Force
```

The app also includes a light SQLite migration for new columns.

## `.env` controls

```env
RUN_INTERVAL_MINUTES=30
MAX_JOBS_PER_SOURCE=120

FRESH_HOURS=24
RECENT_HOURS=72
ALERT_ONLY_FRESH=true
INCLUDE_UNKNOWN_POSTED_AT=false
ALERT_BATCH_SIZE=10

US_ONLY=true
ALLOW_UNKNOWN_LOCATION=false
ALLOWED_STATES=

MIN_SPONSORSHIP_SCORE=0.0
ALERT_MIN_SPONSORSHIP_SCORE=0.1

TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
```

## Sources included

- Greenhouse employer boards
- Lever employer boards
- Remotive API
- YC jobs page best-effort collector

Expand employer lists here:

- `app/collectors/greenhouse.py`
- `app/collectors/lever.py`

## API examples

```bash
curl http://localhost:8000/api/jobs?recency=fresh
curl http://localhost:8000/api/jobs?recency=fresh&role=software_engineer
curl http://localhost:8000/api/jobs?state=TX
```
