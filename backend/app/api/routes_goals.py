"""
routes_goals.py — Goal Planning API Endpoints

POST /api/goals/create                          — Run Planner Agent, save goal to DB
GET  /api/goals/active                          — Fetch active goal with DB completion status
POST /api/goals/{goal_db_id}/toggle/{action_id} — Toggle a weekly action completed/incomplete
DELETE /api/goals/{goal_db_id}                  — Deactivate a goal
"""

import json
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.agents.planner_agent import run_planner_agent
from app.core.logging import get_logger
from app.core.security import get_current_user
from app.db.database import get_db, Goal, GoalAction, User
from app.core.limiter import limiter
from app.models.schemas import GoalCreateRequest, GoalPlan, SuccessResponse

logger = get_logger(__name__)
router = APIRouter()


@router.post("/create", response_model=GoalPlan, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
async def create_goal(
    request: Request,
    body: GoalCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Run the Planner Agent to generate a 4-week action plan,
    then persist the goal and its weekly actions to the database.
    """
    logger.info(
        "Goal creation started for user_id=%s | target_reduction=%s%%",
        current_user.id,
        body.goal_request.target_reduction_percent,
    )

    state = {
        "user_id": current_user.id,
        "lifestyle_input": None,
        "carbon_profile": body.carbon_profile,
        "chat_message": None,
        "goal_request": body.goal_request,
        "goal_plan": None,
        "simulation_request": None,
        "simulation_result": None,
        "agent_trace": [],
        "error": None,
    }

    result = await run_planner_agent(state)

    if result.get("error"):
        logger.error("Planner agent error for user_id=%s: %s", current_user.id, result["error"])
        raise HTTPException(status_code=500, detail=result["error"])

    goal_data = result.get("goal_plan")
    if not goal_data:
        raise HTTPException(status_code=500, detail="Planner agent returned no plan.")

    # Ensure a stable unique goal_id
    goal_id = str(goal_data.get("goal_id") or uuid.uuid4())[:16]

    # Deactivate any previous active goals for this user
    prev_goals = await db.execute(
        select(Goal).where(Goal.user_id == current_user.id, Goal.is_active.is_(True))
    )
    for old_goal in prev_goals.scalars().all():
        old_goal.is_active = False

    # Persist new goal
    db_goal = Goal(
        user_id=current_user.id,
        goal_id=goal_id,
        target_reduction_percent=goal_data["target_reduction_percent"],
        projected_saving_kg=goal_data["projected_co2_saving_kg"],
        projected_score_improvement=goal_data["projected_score_improvement"],
        plan_json=json.dumps(goal_data),
        is_active=True,
    )
    db.add(db_goal)
    await db.flush()  # get db_goal.id before inserting actions

    for action in goal_data.get("weekly_actions", []):
        db.add(
            GoalAction(
                goal_id=db_goal.id,
                week=action["week"],
                action=action["action"],
                co2_saving_kg=action["co2_saving_kg"],
                inr_saving=action["inr_saving"],
                category=action["category"],
                is_completed=False,
            )
        )

    await db.commit()

    logger.info(
        "Goal saved for user_id=%s | goal_db_id=%s | actions=%d",
        current_user.id,
        db_goal.id,
        len(goal_data.get("weekly_actions", [])),
    )

    return GoalPlan(**goal_data)


@router.get("/active")
async def get_active_goal(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Return the user's current active goal with real-time completion status
    merged from the database.
    """
    result = await db.execute(
        select(Goal)
        .where(Goal.user_id == current_user.id, Goal.is_active.is_(True))
        .options(selectinload(Goal.actions))
        .order_by(Goal.created_at.desc())
        .limit(1)
    )
    goal = result.scalar_one_or_none()

    if not goal:
        return {"goal": None, "message": "No active goal. Create one to get started!"}

    plan = json.loads(goal.plan_json)

    # Merge live completion status from DB into the plan
    db_action_map: dict[tuple, GoalAction] = {
        (a.week, a.action): a for a in goal.actions
    }
    for plan_action in plan.get("weekly_actions", []):
        key = (plan_action["week"], plan_action["action"])
        if key in db_action_map:
            db_act = db_action_map[key]
            plan_action["is_completed"] = db_act.is_completed
            plan_action["action_id"] = db_act.id
            plan_action["completed_at"] = (
                db_act.completed_at.isoformat() if db_act.completed_at else None
            )

    return {
        "goal_db_id": goal.id,
        "goal_id": goal.goal_id,
        "created_at": goal.created_at.isoformat(),
        "goal": plan,
    }


@router.post("/{goal_db_id}/toggle/{action_id}", response_model=SuccessResponse)
async def toggle_action(
    goal_db_id: int,
    action_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Toggle a weekly action between completed / incomplete."""
    # Verify the goal belongs to this user
    goal_result = await db.execute(
        select(Goal).where(Goal.id == goal_db_id, Goal.user_id == current_user.id)
    )
    if not goal_result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found.")

    action_result = await db.execute(
        select(GoalAction).where(
            GoalAction.id == action_id,
            GoalAction.goal_id == goal_db_id,
        )
    )
    action = action_result.scalar_one_or_none()
    if not action:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action not found.")

    action.is_completed = not action.is_completed
    action.completed_at = datetime.utcnow() if action.is_completed else None
    await db.commit()

    logger.info(
        "Action toggled: action_id=%s | is_completed=%s | user_id=%s",
        action_id,
        action.is_completed,
        current_user.id,
    )

    return SuccessResponse(
        message="Action marked as completed." if action.is_completed else "Action marked as incomplete.",
        data={"action_id": action_id, "is_completed": action.is_completed},
    )


@router.delete("/{goal_db_id}", response_model=SuccessResponse)
async def deactivate_goal(
    goal_db_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Deactivate (soft-delete) a goal."""
    result = await db.execute(
        select(Goal).where(Goal.id == goal_db_id, Goal.user_id == current_user.id)
    )
    goal = result.scalar_one_or_none()
    if not goal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found.")

    goal.is_active = False
    await db.commit()

    logger.info("Goal deactivated: goal_db_id=%s | user_id=%s", goal_db_id, current_user.id)
    return SuccessResponse(message="Goal deactivated successfully.")
