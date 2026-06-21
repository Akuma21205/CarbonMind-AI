"""
insight_agent.py — Insight Agent (Non-Streaming Gemini Call)

WHAT: Conversational AI coaching based on the user's Carbon Profile.
WHY:  Translate raw numbers into actionable, quantified advice.
HOW:  Pass CarbonProfile as system context, call Gemini, return text response.
WHERE: Called as a LangGraph node (chat_message flow)
WHEN: Whenever the user sends a message via the LangGraph orchestrator.

NOTE: The SSE streaming endpoint (routes_chat.py) uses Gemini directly.
      This agent is used when chat goes through the full LangGraph graph.
"""

import json
from google import genai
from google.genai import types

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)
MODEL = "gemini-2.5-flash"

SYSTEM_INSTRUCTION_TEMPLATE = """\
You are CarbonMind, an expert sustainability coach for India.
The user is asking for advice. Here is their current carbon profile:
{profile_json}

Rules:
1. Provide specific, quantified coaching rather than generic tips.
2. Translate abstract CO2 numbers into tangible concepts (trees, car trips, etc.).
3. Mention INR savings when suggesting reductions.
4. Keep responses concise, warm, and encouraging (≤ 4 sentences).
"""


async def run_insight_agent(state: dict) -> dict:
    """LangGraph node: generates coaching advice and updates state."""
    logger.info("insight_agent started | user_id=%s", state.get("user_id"))

    try:
        profile_data = state.get("carbon_profile")
        user_message = state.get("chat_message")

        if not profile_data or not user_message:
            raise ValueError("insight_agent requires both carbon_profile and chat_message in state")

        system_instruction = SYSTEM_INSTRUCTION_TEMPLATE.format(
            profile_json=json.dumps(profile_data, indent=2)
        )

        client = genai.Client(api_key=settings.GEMINI_API_KEY)

        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=MODEL,
                    contents=user_message,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction
                    ),
                )
                break
            except Exception as exc:
                if attempt == 0:
                    logger.warning("insight_agent Gemini call failed (attempt 1), retrying: %s", exc)
                else:
                    raise

        state["chat_message"] = response.text
        state.setdefault("agent_trace", []).append("insight_agent: completed")
        logger.info("insight_agent completed | response_len=%d", len(response.text))
        return state

    except Exception as exc:
        logger.exception("insight_agent failed")
        state["error"] = str(exc)
        state.setdefault("agent_trace", []).append(f"insight_agent error: {exc}")
        return state
