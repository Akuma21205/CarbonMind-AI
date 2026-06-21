"""
planner_agent.py — Planner Agent using Gemini Function Calling

WHAT: Turn a sustainability goal into a 4-week step-by-step plan.
WHY:  Awareness is not enough; users need a concrete action path.
HOW:  Gemini function calling enforces structured GoalPlan JSON output.
WHERE: Called by routes_goals.py directly (not via LangGraph for simplicity)
WHEN: When the user creates a new goal.
"""

import json
from google import genai
from google.genai import types

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)
MODEL = "gemini-2.5-flash"

SYSTEM_INSTRUCTION = """\
You are CarbonMind Planner Agent.
Break down the user's sustainability goal into a practical 4-week action plan.
Assign estimated CO2 savings (kg) and INR savings for each weekly action.
Actions must be realistic, specific, and achievable for an Indian city dweller.
Return ONLY the structured function call for create_goal_plan.
"""

TOOLS = [{
    "name": "create_goal_plan",
    "description": "Output the final structured 4-week goal plan.",
    "parameters": {
        "type": "object",
        "properties": {
            "goal_id": {"type": "string"},
            "target_reduction_percent": {"type": "integer"},
            "projected_co2_saving_kg": {"type": "number"},
            "projected_score_improvement": {"type": "integer"},
            "weekly_actions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "week":         {"type": "integer", "description": "Week number: 1, 2, 3, or 4"},
                        "action":       {"type": "string"},
                        "co2_saving_kg":{"type": "number"},
                        "inr_saving":   {"type": "number"},
                        "category":     {"type": "string"},
                    },
                    "required": ["week", "action", "co2_saving_kg", "inr_saving", "category"],
                },
            },
        },
        "required": [
            "goal_id", "target_reduction_percent",
            "projected_co2_saving_kg", "projected_score_improvement", "weekly_actions",
        ],
    },
}]


async def run_planner_agent(state: dict) -> dict:
    """LangGraph node / direct call: generates a 4-week plan and updates state."""
    logger.info(
        "planner_agent started | user_id=%s | target_reduction=%s%%",
        state.get("user_id"),
        state.get("goal_request", {}).get("target_reduction_percent")
        if isinstance(state.get("goal_request"), dict)
        else getattr(state.get("goal_request"), "target_reduction_percent", "?"),
    )

    try:
        goal_req = state.get("goal_request")
        profile = state.get("carbon_profile")

        if not goal_req or not profile:
            raise ValueError("planner_agent requires goal_request and carbon_profile")

        goal_req_dict = goal_req.model_dump() if hasattr(goal_req, "model_dump") else goal_req

        prompt = (
            f"User's current profile:\n{json.dumps(profile, indent=2)}\n\n"
            f"User's requested goal:\n{json.dumps(goal_req_dict, indent=2)}\n\n"
            "Create a practical 4-week plan. Call the create_goal_plan function."
        )

        client = genai.Client(api_key=settings.GEMINI_API_KEY)

        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=MODEL,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        tools=TOOLS,
                        tool_config=types.ToolConfig(
                            function_calling_config=types.FunctionCallingConfig(mode="ANY")
                        ),
                    ),
                )
                fc = response.candidates[0].content.parts[0].function_call
                goal_data = json.loads(json.dumps(dict(fc.args)))
                break
            except Exception as exc:
                if attempt == 0:
                    logger.warning("planner_agent Gemini call failed (attempt 1), retrying: %s", exc)
                else:
                    raise

        state["goal_plan"] = goal_data
        state.setdefault("agent_trace", []).append("planner_agent: completed")
        logger.info(
            "planner_agent completed | actions=%d | projected_kg=%.1f",
            len(goal_data.get("weekly_actions", [])),
            goal_data.get("projected_co2_saving_kg", 0),
        )
        return state

    except Exception as exc:
        logger.exception("planner_agent failed")
        state["error"] = str(exc)
        state.setdefault("agent_trace", []).append(f"planner_agent error: {exc}")
        return state
