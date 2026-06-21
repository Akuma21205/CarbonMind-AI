"""
test_schemas.py — Pydantic schema validation tests.

Verifies that CarbonMind's Pydantic v2 schemas correctly:
  - Accept valid inputs
  - Reject invalid inputs with meaningful errors
  - Apply field-level validators and constraints
"""
import pytest
from datetime import datetime
from pydantic import ValidationError
from app.models.schemas import (
    TransportInput,
    EnergyInput,
    FoodInput,
    ShoppingInput,
    WasteInput,
    LifestyleInput,
    CarbonProfile,
    GoalRequest,
    ChatMessageRequest,
    ChatMessage,
    DomainScore,
    ScoreLabel,
    TransportMode,
    DietType,
)


# ── TransportInput ────────────────────────────────────────────────────────────

class TestTransportInput:
    def test_valid_transport(self):
        t = TransportInput(mode="car_petrol", km_per_week=100.0)
        assert t.mode == TransportMode.car_petrol
        assert t.km_per_week == 100.0

    def test_negative_km_rejected(self):
        with pytest.raises(ValidationError):
            TransportInput(mode="car_petrol", km_per_week=-10.0)

    def test_km_over_limit_rejected(self):
        with pytest.raises(ValidationError):
            TransportInput(mode="car_petrol", km_per_week=9999.0)

    def test_invalid_mode_rejected(self):
        with pytest.raises(ValidationError):
            TransportInput(mode="hovercraft", km_per_week=50.0)

    def test_defaults_for_flights(self):
        t = TransportInput(mode="metro", km_per_week=50.0)
        assert t.flights_per_year == 0
        assert t.avg_flight_km == 1500.0

    def test_all_valid_modes(self):
        """All defined TransportMode enum members should be accepted."""
        for mode in TransportMode:
            t = TransportInput(mode=mode, km_per_week=50.0)
            assert t.mode == mode


# ── EnergyInput ───────────────────────────────────────────────────────────────

class TestEnergyInput:
    def test_valid_energy(self):
        e = EnergyInput(monthly_kwh=200.0, cooking_fuel="lpg", cooking_hours_per_day=1.5)
        assert e.monthly_kwh == 200.0

    def test_negative_kwh_rejected(self):
        with pytest.raises(ValidationError):
            EnergyInput(monthly_kwh=-50.0)

    def test_kwh_over_limit_rejected(self):
        with pytest.raises(ValidationError):
            EnergyInput(monthly_kwh=99999.0)

    def test_default_values(self):
        e = EnergyInput(monthly_kwh=100.0)
        assert e.has_solar is False
        assert e.solar_kwh_monthly == 0.0
        assert e.cooking_fuel == "lpg"

    def test_cooking_hours_limit(self):
        with pytest.raises(ValidationError):
            EnergyInput(monthly_kwh=100.0, cooking_hours_per_day=25.0)


# ── FoodInput ─────────────────────────────────────────────────────────────────

class TestFoodInput:
    def test_valid_food(self):
        f = FoodInput(diet_type="vegetarian", meals_per_week_meat=0)
        assert f.diet_type == DietType.vegetarian

    def test_invalid_diet_rejected(self):
        with pytest.raises(ValidationError):
            FoodInput(diet_type="keto")

    def test_local_produce_over_100_rejected(self):
        with pytest.raises(ValidationError):
            FoodInput(diet_type="vegan", local_produce_percent=150)

    def test_negative_local_produce_rejected(self):
        with pytest.raises(ValidationError):
            FoodInput(diet_type="vegan", local_produce_percent=-10)

    def test_all_diet_types_valid(self):
        for diet in DietType:
            f = FoodInput(diet_type=diet)
            assert f.diet_type == diet


# ── ShoppingInput ─────────────────────────────────────────────────────────────

class TestShoppingInput:
    def test_valid_shopping(self):
        s = ShoppingInput(online_orders_per_week=3, clothing_items_per_year=20)
        assert s.online_orders_per_week == 3

    def test_defaults(self):
        s = ShoppingInput()
        assert s.online_orders_per_week == 3
        assert s.clothing_items_per_year == 20
        assert s.electronics_per_year == 1

    def test_negative_orders_rejected(self):
        with pytest.raises(ValidationError):
            ShoppingInput(online_orders_per_week=-1)


# ── WasteInput ────────────────────────────────────────────────────────────────

class TestWasteInput:
    def test_valid_waste(self):
        w = WasteInput(waste_bins_per_week=2.0, recycles=True, composts=False)
        assert w.recycles is True

    def test_negative_bins_rejected(self):
        with pytest.raises(ValidationError):
            WasteInput(waste_bins_per_week=-1.0)

    def test_defaults(self):
        w = WasteInput(waste_bins_per_week=2.0)
        assert w.recycles is True
        assert w.composts is False


# ── LifestyleInput ────────────────────────────────────────────────────────────

class TestLifestyleInput:
    def test_defaults_work(self):
        """LifestyleInput can be created with explicit sub-model instances."""
        l = LifestyleInput(
            transport=TransportInput(mode="metro", km_per_week=50.0),
            energy=EnergyInput(monthly_kwh=200.0),
            food=FoodInput(diet_type="vegetarian"),
            shopping=ShoppingInput(),
            waste=WasteInput(waste_bins_per_week=2.0),
        )
        assert l.transport is not None
        assert l.energy is not None
        assert l.food is not None
        assert l.shopping is not None
        assert l.waste is not None

    def test_full_lifestyle_from_dict(self):
        data = {
            "transport": {"mode": "metro", "km_per_week": 80.0},
            "energy": {"monthly_kwh": 200.0},
            "food": {"diet_type": "vegetarian"},
            "shopping": {},
            "waste": {"waste_bins_per_week": 1.5},
        }
        l = LifestyleInput(**data)
        assert l.transport.mode == TransportMode.metro


# ── GoalRequest ───────────────────────────────────────────────────────────────

class TestGoalRequest:
    def test_valid_goal_request(self):
        g = GoalRequest(target_reduction_percent=20)
        assert g.target_reduction_percent == 20

    def test_reduction_below_minimum_rejected(self):
        """GoalRequest has ge=5, so values < 5 should fail."""
        with pytest.raises(ValidationError):
            GoalRequest(target_reduction_percent=1)

    def test_reduction_above_maximum_rejected(self):
        """GoalRequest has le=50, so values > 50 should fail."""
        with pytest.raises(ValidationError):
            GoalRequest(target_reduction_percent=99)

    def test_defaults(self):
        g = GoalRequest()
        assert g.target_reduction_percent == 20
        assert g.timeframe_days == 30
        assert g.focus_domains == []


# ── ChatMessageRequest ────────────────────────────────────────────────────────

class TestChatMessageRequest:
    def test_valid_message(self):
        r = ChatMessageRequest(message="How can I reduce my transport emissions?")
        assert r.message == "How can I reduce my transport emissions?"

    def test_empty_message_rejected(self):
        with pytest.raises(ValidationError):
            ChatMessageRequest(message="")

    def test_message_over_limit_rejected(self):
        with pytest.raises(ValidationError):
            ChatMessageRequest(message="x" * 4001)

    def test_optional_profile(self):
        r = ChatMessageRequest(message="Hello")
        assert r.carbon_profile is None
        assert r.conversation_history == []

    def test_with_conversation_history(self):
        r = ChatMessageRequest(
            message="Follow up question",
            conversation_history=[
                ChatMessage(role="user", content="Initial question"),
                ChatMessage(role="assistant", content="Initial answer"),
            ]
        )
        assert len(r.conversation_history) == 2


# ── ScoreLabel Enum ───────────────────────────────────────────────────────────

class TestScoreLabelEnum:
    def test_all_labels_exist(self):
        labels = {label.value for label in ScoreLabel}
        assert "Excellent" in labels
        assert "Good" in labels
        assert "Moderate" in labels
        assert "Needs Improvement" in labels
        assert "Critical" in labels

    def test_score_label_from_string(self):
        label = ScoreLabel("Excellent")
        assert label == ScoreLabel.excellent


# ── DomainScore ───────────────────────────────────────────────────────────────

class TestDomainScore:
    def test_valid_domain_score(self):
        ds = DomainScore(
            kg_co2_month=100.0,
            score=70,
            label=ScoreLabel.good,
            vs_average_percent=-10.0,
        )
        assert ds.score == 70

    def test_score_above_100_rejected(self):
        with pytest.raises(ValidationError):
            DomainScore(
                kg_co2_month=10.0, score=150,
                label=ScoreLabel.excellent, vs_average_percent=0.0,
            )

    def test_score_below_0_rejected(self):
        with pytest.raises(ValidationError):
            DomainScore(
                kg_co2_month=10.0, score=-5,
                label=ScoreLabel.critical, vs_average_percent=0.0,
            )

    def test_label_must_be_valid_enum(self):
        with pytest.raises(ValidationError):
            DomainScore(
                kg_co2_month=10.0, score=50,
                label="SuperGood", vs_average_percent=0.0,
            )
