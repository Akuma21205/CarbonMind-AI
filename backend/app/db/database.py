"""
SQLAlchemy async database setup + ORM models.

WHY async SQLAlchemy?
- FastAPI is async; blocking DB calls would nullify the performance benefit
- aiosqlite is the async SQLite driver — zero config, works on all platforms
- SQLAlchemy 2.0 style with async session is the modern pattern
"""
from __future__ import annotations

import os
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./carbonmind.db")

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


# ─────────────────────────────────────────────
#  ORM Models
# ─────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    firebase_uid: Mapped[str] = mapped_column(String, unique=True, index=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    hashed_password: Mapped[str | None] = mapped_column(String, nullable=True)
    name: Mapped[str] = mapped_column(String)
    city: Mapped[str] = mapped_column(String, default="hyderabad")
    age_group: Mapped[str] = mapped_column(String, default="18-25")
    streak_days: Mapped[int] = mapped_column(Integer, default=0)
    longest_streak: Mapped[int] = mapped_column(Integer, default=0)
    last_log_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    carbon_logs: Mapped[list["CarbonLog"]] = relationship(back_populates="user")
    goals: Mapped[list["Goal"]] = relationship(back_populates="user")
    badges: Mapped[list["UserBadge"]] = relationship(back_populates="user")
    weekly_reports: Mapped[list["WeeklyReport"]] = relationship(back_populates="user")


class CarbonLog(Base):
    """One row per footprint calculation. Enables trend analysis."""
    __tablename__ = "carbon_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True)
    total_kg_co2: Mapped[float] = mapped_column(Float)
    overall_score: Mapped[int] = mapped_column(Integer)
    transport_score: Mapped[int] = mapped_column(Integer, default=0)
    energy_score: Mapped[int] = mapped_column(Integer, default=0)
    food_score: Mapped[int] = mapped_column(Integer, default=0)
    shopping_score: Mapped[int] = mapped_column(Integer, default=0)
    waste_score: Mapped[int] = mapped_column(Integer, default=0)
    transport_kg: Mapped[float] = mapped_column(Float, default=0.0)
    energy_kg: Mapped[float] = mapped_column(Float, default=0.0)
    food_kg: Mapped[float] = mapped_column(Float, default=0.0)
    shopping_kg: Mapped[float] = mapped_column(Float, default=0.0)
    waste_kg: Mapped[float] = mapped_column(Float, default=0.0)
    lifestyle_json: Mapped[str] = mapped_column(Text)  # raw input JSON
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="carbon_logs")

    # Composite index: most common query is history ordered by date per user
    __table_args__ = (
        Index("ix_carbon_logs_user_created", "user_id", "created_at"),
    )


class Goal(Base):
    __tablename__ = "goals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True)
    goal_id: Mapped[str] = mapped_column(String, unique=True)
    target_reduction_percent: Mapped[int] = mapped_column(Integer)
    projected_saving_kg: Mapped[float] = mapped_column(Float)
    projected_score_improvement: Mapped[int] = mapped_column(Integer)
    plan_json: Mapped[str] = mapped_column(Text)  # GoalPlan JSON
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="goals")
    actions: Mapped[list["GoalAction"]] = relationship(back_populates="goal")

    # Composite index: fetch active goals per user is a hot query
    __table_args__ = (
        Index("ix_goals_user_active", "user_id", "is_active"),
    )


class GoalAction(Base):
    __tablename__ = "goal_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    goal_id: Mapped[int] = mapped_column(Integer, ForeignKey("goals.id"), index=True)
    week: Mapped[int] = mapped_column(Integer)
    action: Mapped[str] = mapped_column(Text)
    co2_saving_kg: Mapped[float] = mapped_column(Float)
    inr_saving: Mapped[float] = mapped_column(Float)
    category: Mapped[str] = mapped_column(String)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    goal: Mapped["Goal"] = relationship(back_populates="actions")


class UserBadge(Base):
    __tablename__ = "user_badges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True)
    badge_id: Mapped[str] = mapped_column(String)
    earned_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="badges")


class WeeklyReport(Base):
    __tablename__ = "weekly_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True)
    week_start: Mapped[datetime] = mapped_column(DateTime)
    week_end: Mapped[datetime] = mapped_column(DateTime)
    report_text: Mapped[str] = mapped_column(Text)
    co2_saved_kg: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="weekly_reports")


# ─────────────────────────────────────────────
#  DB Lifecycle
# ─────────────────────────────────────────────

async def init_db() -> None:
    """Create all tables on startup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db() -> AsyncSession:  # type: ignore[return]
    """FastAPI dependency: yields an async session per request."""
    async with AsyncSessionLocal() as session:
        yield session
