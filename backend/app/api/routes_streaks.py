"""
routes_streaks.py — Streak & Badge Tracking Endpoint

GET /api/streaks/status
  - Computes current streak and longest streak from DB
  - Awards badges based on milestone thresholds
  - Returns StreakStatus with earned badges and the next badge to unlock
"""

from datetime import datetime, timedelta, date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.core.security import get_current_user
from app.db.database import get_db, User, GoalAction, UserBadge, CarbonLog
from app.models.schemas import Badge, StreakStatus

logger = get_logger(__name__)
router = APIRouter()

# ─── Badge Catalogue ──────────────────────────────────────────────────────────
# Ordered from easiest to hardest — first unearned badge becomes `next_badge`

ALL_BADGES: list[Badge] = [
    Badge(
        id="first_step",
        name="First Step",
        emoji="🌱",
        description="Completed your first carbon calculation",
    ),
    Badge(
        id="action_hero",
        name="Action Hero",
        emoji="⚡",
        description="Completed 5 weekly goal actions",
    ),
    Badge(
        id="week_streak",
        name="Week Warrior",
        emoji="🔥",
        description="Maintained a 7-day logging streak",
    ),
    Badge(
        id="carbon_crusher",
        name="Carbon Crusher",
        emoji="💪",
        description="Completed 20 weekly goal actions",
    ),
    Badge(
        id="month_streak",
        name="Eco Champion",
        emoji="🏆",
        description="Maintained a 30-day logging streak",
    ),
]


def _compute_streak(log_dates: list[date]) -> tuple[int, int]:
    """
    Given a sorted list of unique dates (desc), compute:
    (current_streak, longest_streak)
    """
    if not log_dates:
        return 0, 0

    today = date.today()
    current = 0
    longest = 0
    streak = 0
    prev: date | None = None

    for d in sorted(set(log_dates), reverse=True):
        if prev is None:
            # streak still counts if last log was today or yesterday
            if d >= today - timedelta(days=1):
                streak = 1
            else:
                break
        elif (prev - d).days == 1:
            streak += 1
        else:
            break
        prev = d
        longest = max(longest, streak)

    current = streak
    # Also compute overall longest (not just current run)
    streak2, max_streak = 0, 0
    prev2: date | None = None
    for d in sorted(set(log_dates), reverse=True):
        if prev2 is None or (prev2 - d).days == 1:
            streak2 += 1
        else:
            streak2 = 1
        max_streak = max(max_streak, streak2)
        prev2 = d

    return current, max_streak


@router.get("/status", response_model=StreakStatus)
async def get_streak_status(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Return the authenticated user's current streak, longest streak,
    earned badges, and the next badge to unlock.
    """
    # ── Compute streak from carbon log dates ─────────────────────────────────
    logs_result = await db.execute(
        select(CarbonLog.created_at).where(CarbonLog.user_id == current_user.id)
    )
    log_dates = [row[0].date() for row in logs_result.all()]
    current_streak, longest_streak = _compute_streak(log_dates)

    # ── Count completed actions ───────────────────────────────────────────────
    count_result = await db.execute(
        select(func.count(GoalAction.id))
        .join(GoalAction.goal)
        .where(
            GoalAction.is_completed.is_(True),
        )
    )
    completed_actions = count_result.scalar() or 0

    # ── Determine which badges are earned ────────────────────────────────────
    earned_ids: set[str] = set()
    total_logs = len(log_dates)

    if total_logs >= 1:
        earned_ids.add("first_step")
    if completed_actions >= 5:
        earned_ids.add("action_hero")
    if current_streak >= 7:
        earned_ids.add("week_streak")
    if completed_actions >= 20:
        earned_ids.add("carbon_crusher")
    if current_streak >= 30:
        earned_ids.add("month_streak")

    # ── Sync earned badges to DB ──────────────────────────────────────────────
    existing_result = await db.execute(
        select(UserBadge).where(UserBadge.user_id == current_user.id)
    )
    db_badge_map: dict[str, UserBadge] = {
        b.badge_id: b for b in existing_result.scalars().all()
    }

    for badge_id in earned_ids:
        if badge_id not in db_badge_map:
            new_badge = UserBadge(user_id=current_user.id, badge_id=badge_id)
            db.add(new_badge)
            logger.info("Badge awarded: %s → user_id=%s", badge_id, current_user.id)

    await db.commit()

    # Refresh after commit
    existing_result = await db.execute(
        select(UserBadge).where(UserBadge.user_id == current_user.id)
    )
    db_badge_map = {b.badge_id: b for b in existing_result.scalars().all()}

    # ── Build response ────────────────────────────────────────────────────────
    earned_badges: list[Badge] = []
    next_badge: Badge | None = None

    for badge in ALL_BADGES:
        if badge.id in earned_ids:
            earned_at = db_badge_map[badge.id].earned_at if badge.id in db_badge_map else datetime.utcnow()
            earned_badges.append(badge.model_copy(update={"earned_at": earned_at}))
        elif next_badge is None:
            next_badge = badge

    logger.info(
        "Streak status for user_id=%s | current=%d | longest=%d | badges=%d",
        current_user.id,
        current_streak,
        longest_streak,
        len(earned_badges),
    )

    return StreakStatus(
        current_streak=current_streak,
        longest_streak=longest_streak,
        badges=earned_badges,
        next_badge=next_badge,
    )
