"""
simulation_agent.py — Simulation Agent using Gemini Function Calling

WHAT: Evaluate hypothetical lifestyle change scenarios.
WHY:  Let users "try before they buy" — see the exact impact before committing.
HOW:  Gemini function calling enforces SimulationResult JSON schema.
WHERE: Called by routes_simulation.py directly.
WHEN: When the user submits what-if scenarios via the simulator.
"""

import json
from google import genai
from google.genai import types

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)
MODEL = "gemini-2.5-flash"

SYSTEM_INSTRUCTION = """\
You are CarbonMind Simulation Agent.
Evaluate the user's proposed lifestyle changes against their current carbon profile.
Calculate the precise difference (delta) in CO2 emissions and estimate monthly INR savings.
Be realistic — do not over-estimate savings. Base estimates on Indian energy costs and commute patterns.
Return ONLY the structured function call for create_simulation_result.
"""

TOOLS = [{
    "name": "create_simulation_result",
    "description": "Output the evaluated simulation scenarios with projected savings.",
    "parameters": {
        "type": "object",
        "properties": {
            "scenarios": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "description":        {"type": "string"},
                        "current_kg_co2":     {"type": "number"},
                        "projected_kg_co2":   {"type": "number"},
                        "monthly_saving_kg":  {"type": "number"},
                        "monthly_saving_inr": {"type": "number"},
                        "score_delta":        {"type": "integer"},
                        "feasibility":        {"type": "string", "enum": ["easy", "moderate", "challenging"]},
                    },
                    "required": [
                        "description", "current_kg_co2", "projected_kg_co2",
                        "monthly_saving_kg", "monthly_saving_inr", "score_delta", "feasibility",
                    ],
                },
            },
            "best_scenario":      {"type": "string"},
            "combined_saving_kg": {"type": "number"},
        },
        "required": ["scenarios", "best_scenario", "combined_saving_kg"],
    },
}]


async def run_simulation_agent(state: dict) -> dict:
    """LangGraph node / direct call: evaluates simulation scenarios and updates state."""
    logger.info("simulation_agent started | user_id=%s", state.get("user_id"))

    try:
        sim_req = state.get("simulation_request")
        profile = state.get("carbon_profile")

        if not sim_req or not profile:
            raise ValueError("simulation_agent requires simulation_request and carbon_profile")

        sim_req_dict = sim_req.model_dump() if hasattr(sim_req, "model_dump") else sim_req

        prompt = (
            f"User's current profile:\n{json.dumps(profile, indent=2)}\n\n"
            f"Scenarios to evaluate:\n{json.dumps(sim_req_dict, indent=2)}\n\n"
            "Evaluate these scenarios and call create_simulation_result."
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
                sim_data = json.loads(json.dumps(dict(fc.args)))
                break
            except Exception as exc:
                if attempt == 0:
                    logger.warning("simulation_agent Gemini call failed (attempt 1), retrying: %s", exc)
                else:
                    raise

        state["simulation_result"] = sim_data
        state.setdefault("agent_trace", []).append("simulation_agent: completed")
        logger.info(
            "simulation_agent completed | scenarios=%d | combined_saving_kg=%.1f",
            len(sim_data.get("scenarios", [])),
            sim_data.get("combined_saving_kg", 0),
        )
        return state

    except Exception as exc:
        logger.exception("simulation_agent failed")
        state["error"] = str(exc)
        state.setdefault("agent_trace", []).append(f"simulation_agent error: {exc}")
        return state