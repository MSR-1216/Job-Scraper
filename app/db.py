from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.models.job import Base

engine = create_engine(settings.database_url, connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def _sqlite_light_migration():
    if not settings.database_url.startswith("sqlite"):
        return
    with engine.begin() as conn:
        cols = {row[1] for row in conn.execute(text("PRAGMA table_info(jobs)")).fetchall()}
        add_cols = {
            "last_seen_at": "ALTER TABLE jobs ADD COLUMN last_seen_at DATETIME",
            "recency_label": "ALTER TABLE jobs ADD COLUMN recency_label VARCHAR(40) DEFAULT 'unknown'",
            "alert_sent": "ALTER TABLE jobs ADD COLUMN alert_sent BOOLEAN DEFAULT 0",
            "us_location_allowed": "ALTER TABLE jobs ADD COLUMN us_location_allowed BOOLEAN DEFAULT 0",
            "location_label": "ALTER TABLE jobs ADD COLUMN location_label VARCHAR(80) DEFAULT 'unknown'",
            "detected_state": "ALTER TABLE jobs ADD COLUMN detected_state VARCHAR(10) DEFAULT ''",
        }
        for col, ddl in add_cols.items():
            if cols and col not in cols:
                conn.execute(text(ddl))

def init_db():
    Base.metadata.create_all(bind=engine)
    _sqlite_light_migration()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
