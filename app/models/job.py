from datetime import datetime
from sqlalchemy import Integer, String, Text, DateTime, Float, Boolean, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (UniqueConstraint("company", "title", "url", name="uq_job"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source: Mapped[str] = mapped_column(String(80), index=True)
    company: Mapped[str] = mapped_column(String(200), index=True)
    title: Mapped[str] = mapped_column(String(300), index=True)
    location: Mapped[str] = mapped_column(String(250), default="")
    url: Mapped[str] = mapped_column(Text)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    discovered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    experience_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    experience_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sponsorship_score: Mapped[float] = mapped_column(Float, default=0.0)
    sponsorship_label: Mapped[str] = mapped_column(String(80), default="unknown", index=True)
    clearance_blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    citizenship_blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    no_sponsorship_blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    seniority_blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    role_family: Mapped[str] = mapped_column(String(80), default="other", index=True)
    us_location_allowed: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    location_label: Mapped[str] = mapped_column(String(80), default="unknown", index=True)
    detected_state: Mapped[str] = mapped_column(String(10), default="", index=True)
    recency_label: Mapped[str] = mapped_column(String(40), default="unknown", index=True)
    alert_sent: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    raw: Mapped[str] = mapped_column(Text, default="")
