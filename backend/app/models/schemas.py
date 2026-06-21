"""
Pydantic v2 schemas for CarbonMind AI.

WHY Pydantic v2?
- Runtime type safety: if agents return malformed JSON, we catch it immediately
- FastAPI uses these for automatic request/response validation AND OpenAPI docs
- LangGraph typed state uses these schemas as the "contract" between agents
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ─────────────────────────────────────────────
#  Enums
# ─────────────────────────────────────────────

class TransportMode(str, Enum):
    car_petrol = "car_petrol"
    car_diesel = "car_diesel"
    two_wheeler = "two_wheeler_petrol"
    metro = "metro"
    bus = "bus"
    bicycle = "bicycle"
    walking = "walking"
    domestic_flight = "domestic_flight"


class DietType(str, Enum):
    vegan = "vegan"
    vegetarian = "vegetarian"
    pescatarian = "pescatarian"
    omnivore_low_meat = "omnivore_low_meat"
    omnivore_high_meat = "omnivore_high_meat"


class ScoreLabel(str, Enum):
    excellent = "Excellent"
    good = "Good"
    moderate = "Moderate"
    needs_improvement = "Needs Improvement"
    critical = "Critical"


# ─────────────────────────────────────────────
#  Auth
# ─────────────────────────────────────────────

class UserRegister(BaseModel):
    email: str
    password: str
    name: str
    city: str = "hyderabad"
    age_group: str = "18-25"


class UserLogin(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserProfile(BaseModel):
    id: int
    email: str
    name: str
    city: str
    age_group: str
    streak_days: int = 0
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ─────────────────────────────────────────────
#  Carbon Calculator Input
# ─────────────────────────────────────────────

class TransportInput(BaseModel):
    mode: TransportMode = TransportMode.car_petrol
    km_per_week: float = Field(ge=0, le=2000, description="Kilometres per week")
    flights_per_year: int = Field(ge=0, le=100, default=0)
    avg_flight_km: float = Field(ge=0, default=1500, description="Average flight distance in km")


class EnergyInput(BaseModel):
    monthly_kwh: float = Field(ge=0, le=5000, description="Monthly electricity consumption")
    has_solar: bool = False
    solar_kwh_monthly: float = Field(ge=0, default=0)
    cooking_fuel: str = Field(default="lpg", description="lpg | png | electric | none")
    cooking_hours_per_day: float = Field(ge=0, le=12, default=1.5)


class FoodInput(BaseModel):
    diet_type: DietType = DietType.omnivore_low_meat
    meals_per_week_meat: int = Field(ge=0, le=21, default=7)
    food_waste_kg_per_week: float = Field(ge=0, le=20, default=1.5)
    local_produce_percent: int = Field(ge=0, le=100, default=40)


class ShoppingInput(BaseModel):
    online_orders_per_week: int = Field(ge=0, le=50, default=3)
    clothing_items_per_year: int = Field(ge=0, le=200, default=20)
    electronics_per_year: int = Field(ge=0, le=20, default=1)


class WasteInput(BaseModel):
    waste_bins_per_week: float = Field(ge=0, le=20, default=2)
    recycles: bool = True
    composts: bool = False


class LifestyleInput(BaseModel):
    """Complete lifestyle profile submitted by user during onboarding."""
    transport: TransportInput = Field(default_factory=TransportInput)
    energy: EnergyInput = Field(default_factory=EnergyInput)
    food: FoodInput = Field(default_factory=FoodInput)
    shopping: ShoppingInput = Field(default_factory=ShoppingInput)
    waste: WasteInput = Field(default_factory=WasteInput)


# ─────────────────────────────────────────────
#  Carbon Score Output (Profile Agent)
# ─────────────────────────────────────────────

class DomainScore(BaseModel):
    kg_co2_month: float
    score: int = Field(ge=0, le=100)
    label: ScoreLabel
    vs_average_percent: float  # positive = worse than avg, negative = better


class CarbonProfile(BaseModel):
    """Structured output from Profile Agent via Gemini function calling."""
    total_kg_co2_month: float
    overall_score: int = Field(ge=0, le=100)
    overall_label: ScoreLabel
    domain_scores: dict[str, DomainScore]
    highest_impact_domain: str
    highest_impact_percent: float
    vs_city_average_percent: float
    monthly_cost_inr: float
    calculated_at: datetime = Field(default_factory=datetime.utcnow)


# ─────────────────────────────────────────────
#  Chat / Insight
# ─────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: str = Field(description="user | assistant")
    content: str


class ChatRequest(BaseModel):
    message: str
    conversation_history: list[ChatMessage] = Field(default_factory=list)


# ─────────────────────────────────────────────
#  Goals & Planner
# ─────────────────────────────────────────────

class WeeklyAction(BaseModel):
    week: int = Field(ge=1, le=4)
    action: str
    co2_saving_kg: float
    inr_saving: float
    category: str
    is_completed: bool = False


class GoalRequest(BaseModel):
    target_reduction_percent: int = Field(ge=5, le=50, default=20)
    timeframe_days: int = Field(default=30)
    focus_domains: list[str] = Field(default_factory=list)


class GoalPlan(BaseModel):
    """Structured output from Planner Agent."""
    goal_id: str
    target_reduction_percent: int
    projected_co2_saving_kg: float
    projected_score_improvement: int
    weekly_actions: list[WeeklyAction]
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ─────────────────────────────────────────────
#  Simulation
# ─────────────────────────────────────────────

class SimulationScenario(BaseModel):
    description: str
    changes: dict[str, Any]


class SimulationRequest(BaseModel):
    scenarios: list[SimulationScenario]
    current_profile: LifestyleInput | None = None


class ScenarioResult(BaseModel):
    description: str
    current_kg_co2: float
    projected_kg_co2: float
    monthly_saving_kg: float
    monthly_saving_inr: float
    score_delta: int
    feasibility: str  # "easy" | "moderate" | "challenging"


class SimulationResult(BaseModel):
    """Structured output from Simulation Agent."""
    scenarios: list[ScenarioResult]
    best_scenario: str
    combined_saving_kg: float


# ─────────────────────────────────────────────
#  Streaks & Badges
# ─────────────────────────────────────────────

class Badge(BaseModel):
    id: str
    name: str
    emoji: str
    description: str
    earned_at: datetime | None = None


class StreakStatus(BaseModel):
    current_streak: int
    longest_streak: int
    badges: list[Badge]
    next_badge: Badge | None = None


# ─────────────────────────────────────────────
#  Community
# ─────────────────────────────────────────────

class CommunityStats(BaseModel):
    city: str
    user_monthly_kg: float
    city_average_kg: float
    percentile: int
    age_group_average_kg: float
    top_city_action: str
    top_action_adopters: int


# ─────────────────────────────────────────────
#  LangGraph State
# ─────────────────────────────────────────────

class AgentState(BaseModel):
    """Typed state passed between LangGraph agents."""
    user_id: int
    lifestyle_input: LifestyleInput | None = None
    carbon_profile: CarbonProfile | None = None
    chat_message: str | None = None
    goal_request: GoalRequest | None = None
    goal_plan: GoalPlan | None = None
    simulation_request: SimulationRequest | None = None
    simulation_result: SimulationResult | None = None
    error: str | None = None
    agent_trace: list[str] = Field(default_factory=list)

    model_config = ConfigDict(arbitrary_types_allowed=True)


# ─────────────────────────────────────────────
#  Combined API Request Bodies
# ─────────────────────────────────────────────

class GoalCreateRequest(BaseModel):
    """Body for POST /api/goals/create — combines goal params + current profile."""
    goal_request: GoalRequest
    carbon_profile: dict[str, Any]


class SimulationRunRequest(BaseModel):
    """Body for POST /api/simulation/run — combines scenarios + current profile."""
    simulation_request: SimulationRequest
    carbon_profile: dict[str, Any]


class ChatMessageRequest(BaseModel):
    """Body for POST /api/chat/message — message + optional profile context."""
    message: str = Field(min_length=1, max_length=4000)
    carbon_profile: dict[str, Any] | None = None
    conversation_history: list[ChatMessage] = Field(default_factory=list)


# ─────────────────────────────────────────────
#  Standard API Responses
# ─────────────────────────────────────────────

class ErrorResponse(BaseModel):
    """Standard error payload returned by global exception handler."""
    detail: str
    code: str = "internal_error"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class SuccessResponse(BaseModel):
    """Generic success wrapper for simple operations."""
    message: str
    data: dict[str, Any] | None = None
