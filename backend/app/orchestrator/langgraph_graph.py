"""
langgraph_graph.py — StateGraph Orchestrator

WHAT: Orchestrate the multi-agent workflow.
WHY:  LangGraph allows conditional routing — if error → END, if chat → insight_agent, etc.

Exported singleton `graph` is compiled once at import time and reused across all requests.
"""

from typing import TypedDict
from langgraph.graph import StateGraph, START, END

from app.agents.profile_agent import run_profile_agent
from app.agents.insight_agent import run_insight_agent
from app.agents.planner_agent import run_planner_agent
from app.agents.simulation_agent import run_simulation_agent
from app.core.logging import get_logger

logger = get_logger(__name__)


class GraphState(TypedDict):
    user_id: int
    lifestyle_input: dict | None
    carbon_profile: dict | None
    chat_message: str | None
    goal_request: dict | None
    goal_plan: dict | None
    simulation_request: dict | None
    simulation_result: dict | None
    agent_trace: list[str] | None
    error: str | None


def _route_after_profile(state: GraphState) -> str:
    """
    Conditional router called after profile_agent completes.
    Routes to the appropriate next agent based on what's set in state.
    """
    if state.get("error"):
        logger.warning("Routing to END due to error: %s", state["error"])
        return END

    if state.get("chat_message"):
        return "insight_agent"

    if state.get("goal_request"):
        return "planner_agent"

    if state.get("simulation_request"):
        return "simulation_agent"

    return END


def _build_graph():
    """Build and compile the LangGraph StateGraph. Called once at module load."""
    builder = StateGraph(GraphState)

    builder.add_node("profile_agent",    run_profile_agent)
    builder.add_node("insight_agent",    run_insight_agent)
    builder.add_node("planner_agent",    run_planner_agent)
    builder.add_node("simulation_agent", run_simulation_agent)

    builder.add_edge(START, "profile_agent")
    builder.add_conditional_edges(
        "profile_agent",
        _route_after_profile,
        {
            "insight_agent":    "insight_agent",
            "planner_agent":    "planner_agent",
            "simulation_agent": "simulation_agent",
            END:                END,
        },
    )

    builder.add_edge("insight_agent",    END)
    builder.add_edge("planner_agent",    END)
    builder.add_edge("simulation_agent", END)

    compiled = builder.compile()
    logger.info("LangGraph compiled successfully")
    return compiled


# ── Singleton — imported by routes_carbon.py ─────────────────────────────────
graph = _build_graph()