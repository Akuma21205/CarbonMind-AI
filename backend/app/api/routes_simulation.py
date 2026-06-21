"""
routes_simulation.py — What-If Scenario Simulation Endpoint

POST /api/simulation/run
  - Accepts SimulationRunRequest (scenarios + current CarbonProfile)
  - Runs Simulation Agent via Gemini function calling
  - Returns projected CO2 and INR savings per scenario
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.agents.simulation_agent import run_simulation_agent
from app.core.logging import get_logger
from app.core.security import get_current_user
from app.db.database import User
from app.core.limiter import limiter
from app.models.schemas import SimulationRunRequest, SimulationResult

logger = get_logger(__name__)
router = APIRouter()


@router.post("/run", response_model=SimulationResult, status_code=status.HTTP_200_OK)
@limiter.limit("5/minute")
async def run_simulation(
    request: Request,
    body: SimulationRunRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Evaluate what-if lifestyle scenarios using the Simulation Agent.

    Supply the user's current CarbonProfile alongside the scenarios to get
    precise CO2 deltas and projected INR savings for each change.
    """
    logger.info(
        "Simulation started for user_id=%s | scenarios=%d",
        current_user.id,
        len(body.simulation_request.scenarios),
    )

    state = {
        "user_id": current_user.id,
        "lifestyle_input": None,
        "carbon_profile": body.carbon_profile,
        "chat_message": None,
        "goal_request": None,
        "goal_plan": None,
        "simulation_request": body.simulation_request,
        "simulation_result": None,
        "agent_trace": [],
        "error": None,
    }

    result = await run_simulation_agent(state)

    if result.get("error"):
        logger.error(
            "Simulation agent error for user_id=%s: %s",
            current_user.id,
            result["error"],
        )
        raise HTTPException(status_code=500, detail=result["error"])

    sim_data = result.get("simulation_result")
    if not sim_data:
        raise HTTPException(
            status_code=500, detail="Simulation agent returned no results."
        )

    logger.info(
        "Simulation completed for user_id=%s | best_scenario=%s | combined_saving_kg=%.1f",
        current_user.id,
        sim_data.get("best_scenario"),
        sim_data.get("combined_saving_kg", 0),
    )

    return SimulationResult(**sim_data)
