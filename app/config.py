from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    app_name: str = "Visa Friendly Job Pipeline"
    database_url: str = "sqlite:///./jobs.db"
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None
    run_interval_minutes: int = 30
    max_jobs_per_source: int = 120

    # Location mode
    us_only: bool = True
    allow_unknown_location: bool = False
    allowed_states: str = ""  # comma-separated, e.g. TX,CA,NY. Empty = all US states.

    # Real-time mode
    fresh_hours: int = 24
    recent_hours: int = 72
    alert_only_fresh: bool = True
    include_unknown_posted_at: bool = False
    alert_batch_size: int = 10

    # Sponsorship ranking/filtering
    min_sponsorship_score: float = 0.0
    alert_min_sponsorship_score: float = 0.1

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
