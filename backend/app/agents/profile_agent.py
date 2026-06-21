"""
profile_agent.py — Profile Agent using Gemini 2.5 Flash + Function Calling

WHAT: Parse lifestyle data → compute CO2 → return CarbonProfile schema
WHY:  Profile is the entry point for ALL other agents
HOW:  Deterministic math (carbon_calculator) + Gemini function calling for interpretation
WHERE: Called by langgraph_graph.py as the first node
WHEN: On user onboarding + every "recalculate" request

Pattern: deterministic math + AI natural language interpretation.
  1. carbon_calculator.py computes raw numbers (deterministic)
  2. Gemini interprets them with function calling → typed JSON
"""

import json
from google import genai
from google.genai import types

from app.core.config import settings
from app.core.logging import get_logger
from app.services.carbon_calculator import calculate_full_profile

logger = get_logger(__name__)
MODEL = "gemini-2.5-flash"

SYSTEM_INSTRUCTION = """\
You are the CarbonMind Profile Agent — a sustainability data analyst.

Your job:
1. Receive pre-calculated carbon emissions data (already computed by our deterministic calculator)
2. Interpret the numbers in the context of India's national averages
3. Identify the single highest-impact area for the user to focus on
4. Return ONLY the structured function call with the carbon profile

Be precise. Use the exact numbers provided. Do not invent data.
Always call the calculate_carbon_profile function — never respond in plain text.
"""

TOOLS = [{
    "name": "calculate_carbon_profile",
    "description": "Output the final interpreted carbon footprint profile.",
    "parameters": {
        "type": "object",
        "properties": {
            "total_kg_co2_month":      {"type": "number"},
            "overall_score":           {"type": "integer", "minimum": 0, "maximum": 100},
            "overall_label":           {"type": "string", "enum": ["Excellent", "Good", "Moderate", "Needs Improvement", "Critical"]},
            "domain_scores":           {"type": "object"},
            "highest_impact_domain":   {"type": "string"},
            "highest_impact_percent":  {"type": "number"},
            "vs_city_average_percent": {"type": "number"},
            "monthly_cost_inr":        {"type": "number"},
        },
        "required": [
            "total_kg_co2_month", "overall_score", "overall_label",
            "domain_scores", "highest_impact_domain",
            "highest_impact_percent", "vs_city_average_percent", "monthly_cost_inr",
        ],
    },
}]


async def run_profile_agent(state: dict) -> dict:
    """LangGraph node: computes carbon profile and updates state."""
    logger.info("profile_agent started | user_id=%s", state.get("user_id"))

    try:
        lifestyle = state["lifestyle_input"]
        if not lifestyle:
            raise ValueError("No lifestyle_input in state")

        lifestyle_dict = lifestyle.model_dump() if hasattr(lifestyle, "model_dump") else lifestyle

        # ── Step 1: Deterministic calculation ──────────────────────────────
        raw_profile = calculate_full_profile(lifestyle_dict)
        logger.debug("Raw profile computed: total_kg=%.1f", raw_profile["total_kg_co2_month"])

        # ── Step 2: Gemini interpretation (with 1 retry) ───────────────────
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        prompt = (
            f"Pre-calculated carbon data for user:\n{json.dumps(raw_profile, indent=2)}\n\n"
            "Please call calculate_carbon_profile with the interpreted profile."
        )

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
                profile_data = json.loads(json.dumps(dict(fc.args)))
                break
            except Exception as exc:
                if attempt == 0:
                    logger.warning("profile_agent Gemini call failed (attempt 1), retrying: %s", exc)
                else:
                    raise

        state["carbon_profile"] = profile_data
        state.setdefault("agent_trace", []).append("profile_agent: completed")
        logger.info(
            "profile_agent completed | score=%s | label=%s",
            profile_data.get("overall_score"),
            profile_data.get("overall_label"),
        )
        return state

    except Exception as exc:
        logger.exception("profile_agent failed")
        state["error"] = str(exc)
        state.setdefault("agent_trace", []).append(f"profile_agent error: {exc}")
        return state