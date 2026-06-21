"""
routes_carbon.py — Carbon Footprint Calculation Endpoint

POST /api/carbon/calculate
  - Accepts LifestyleInput
  - Runs LangGraph (profile_agent) to compute CarbonProfile
  - Persists the result to CarbonLog table
  - Returns CarbonProfile

GET /api/carbon/history
  - Returns the authenticated user's last 10 carbon logs
"""

import json
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.core.security import get_current_user
from app.db.database import get_db, User, CarbonLog
from app.core.limiter import limiter
from app.models.schemas import LifestyleInput, CarbonProfile
from app.orchestrator.langgraph_graph import graph

logger = get_logger(__name__)
router = APIRouter()


@router.post("/calculate", response_model=CarbonProfile, status_code=status.HTTP_200_OK)
@limiter.limit("10/minute")
async def calculate_carbon_footprint(
    request: Request,
    lifestyle: LifestyleInput,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Run the Profile Agent on submitted lifestyle data.
    Saves the result to CarbonLog and returns a structured CarbonProfile.
    """
    logger.info("Carbon calculation started for user_id=%s", current_user.id)

    try:
        initial_state = {
            "user_id": current_user.id,
            "lifestyle_input": lifestyle,
            "carbon_profile": None,
            "chat_message": None,
            "goal_request": None,
            "goal_plan": None,
            "simulation_request": None,
            "simulation_result": None,
            "agent_trace": [],
            "error": None,
        }

        result_state = await graph.ainvoke(initial_state)

        if result_state.get("error"):
            logger.error(
                "Profile agent error for user_id=%s: %s",
                current_user.id,
                result_state["error"],
            )
            raise HTTPException(status_code=500, detail=result_state["error"])

        profile_dict = result_state.get("carbon_profile")
        if not profile_dict:
            raise HTTPException(
                status_code=500, detail="Profile Agent returned no data."
            )

        profile = CarbonProfile(**profile_dict)

        # ── Persist to CarbonLog ───────────────────────────────────────────
        domain = profile.domain_scores
        log = CarbonLog(
            user_id=current_user.id,
            total_kg_co2=profile.total_kg_co2_month,
            overall_score=profile.overall_score,
            transport_score=domain.get("transport", {}).get("score", 0),
            energy_score=domain.get("energy", {}).get("score", 0),
            food_score=domain.get("food", {}).get("score", 0),
            shopping_score=domain.get("shopping", {}).get("score", 0),
            waste_score=domain.get("waste", {}).get("score", 0),
            transport_kg=domain.get("transport", {}).get("kg_co2_month", 0.0),
            energy_kg=domain.get("energy", {}).get("kg_co2_month", 0.0),
            food_kg=domain.get("food", {}).get("kg_co2_month", 0.0),
            shopping_kg=domain.get("shopping", {}).get("kg_co2_month", 0.0),
            waste_kg=domain.get("waste", {}).get("kg_co2_month", 0.0),
            lifestyle_json=lifestyle.model_dump_json(),
        )
        db.add(log)
        await db.commit()

        logger.info(
            "Carbon log saved for user_id=%s | score=%s | total_kg=%.1f",
            current_user.id,
            profile.overall_score,
            profile.total_kg_co2_month,
        )

        # Log agent trace at debug level
        for step in result_state.get("agent_trace", []):
            logger.debug("Agent trace: %s", step)

        return profile

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unhandled error in calculate_carbon_footprint")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/history")
async def get_carbon_history(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = 10,
    offset: int = 0,
):
    """
    Return the user's carbon footprint history with pagination.

    Query params:
      - limit: number of records to return (1–50, default 10)
      - offset: number of records to skip (default 0)

    Response includes `total_count` and `has_more` for client-side pagination.
    """
    clamped_limit = max(1, min(limit, 50))
    clamped_offset = max(0, offset)

    # Total count for pagination metadata
    from sqlalchemy import func
    count_result = await db.execute(
        select(func.count(CarbonLog.id)).where(CarbonLog.user_id == current_user.id)
    )
    total_count = count_result.scalar() or 0

    result = await db.execute(
        select(CarbonLog)
        .where(CarbonLog.user_id == current_user.id)
        .order_by(CarbonLog.created_at.desc())
        .limit(clamped_limit)
        .offset(clamped_offset)
    )
    logs = result.scalars().all()

    return {
        "total_count": total_count,
        "limit": clamped_limit,
        "offset": clamped_offset,
        "has_more": (clamped_offset + clamped_limit) < total_count,
        "items": [
            {
                "id": log.id,
                "total_kg_co2": log.total_kg_co2,
                "overall_score": log.overall_score,
                "created_at": log.created_at.isoformat(),
                "domain_scores": {
                    "transport": log.transport_score,
                    "energy": log.energy_score,
                    "food": log.food_score,
                    "shopping": log.shopping_score,
                    "waste": log.waste_score,
                },
            }
            for log in logs
        ],
    }
