"""
test_carbon_calculator.py — Unit tests for the deterministic carbon calculator.

Tests cover:
  - Each domain calculator (transport, energy, food, shopping, waste)
  - Edge cases (zero inputs, solar offset, bicycle/walking, composting)
  - Scoring & label functions
  - Full profile orchestration
  - Output schema compliance
"""
import pytest
from app.services.carbon_calculator import (
    calc_transport_kg,
    calc_energy_kg,
    calc_food_kg,
    calc_shopping_kg,
    calc_waste_kg,
    kg_to_score,
    score_to_label,
    calculate_full_profile,
)


# ── Transport ─────────────────────────────────────────────────────────────────

class TestCalcTransportKg:
    def test_car_petrol_basic(self):
        # 100 km/week × 0.192 factor × 4.33 = 83.136
        result = calc_transport_kg({
            "mode": "car_petrol",
            "km_per_week": 100.0,
            "flights_per_year": 0,
            "avg_flight_km": 0.0,
        })
        assert pytest.approx(result, rel=1e-2) == 83.136

    def test_bicycle_returns_zero(self):
        result = calc_transport_kg({
            "mode": "bicycle",
            "km_per_week": 200.0,
            "flights_per_year": 5,
            "avg_flight_km": 1000.0,
        })
        assert result == 0.0

    def test_walking_returns_zero(self):
        result = calc_transport_kg({
            "mode": "walking",
            "km_per_week": 50.0,
            "flights_per_year": 0,
            "avg_flight_km": 0.0,
        })
        assert result == 0.0

    def test_metro_lower_than_car(self):
        car = calc_transport_kg({
            "mode": "car_petrol", "km_per_week": 100.0,
            "flights_per_year": 0, "avg_flight_km": 0.0,
        })
        metro = calc_transport_kg({
            "mode": "metro", "km_per_week": 100.0,
            "flights_per_year": 0, "avg_flight_km": 0.0,
        })
        assert metro < car

    def test_flights_add_to_road_emissions(self):
        without_flights = calc_transport_kg({
            "mode": "car_petrol", "km_per_week": 100.0,
            "flights_per_year": 0, "avg_flight_km": 0.0,
        })
        with_flights = calc_transport_kg({
            "mode": "car_petrol", "km_per_week": 100.0,
            "flights_per_year": 4, "avg_flight_km": 1200.0,
        })
        assert with_flights > without_flights

    def test_zero_km_zero_emissions(self):
        result = calc_transport_kg({
            "mode": "car_petrol", "km_per_week": 0.0,
            "flights_per_year": 0, "avg_flight_km": 0.0,
        })
        assert result == 0.0

    def test_car_diesel_lower_than_petrol(self):
        """Diesel car (0.171) should produce less CO2 than petrol (0.192) for same km."""
        petrol = calc_transport_kg({
            "mode": "car_petrol", "km_per_week": 100.0,
            "flights_per_year": 0, "avg_flight_km": 0.0,
        })
        diesel = calc_transport_kg({
            "mode": "car_diesel", "km_per_week": 100.0,
            "flights_per_year": 0, "avg_flight_km": 0.0,
        })
        assert diesel < petrol

    def test_two_wheeler_lower_than_car(self):
        car = calc_transport_kg({
            "mode": "car_petrol", "km_per_week": 100.0,
            "flights_per_year": 0, "avg_flight_km": 0.0,
        })
        bike = calc_transport_kg({
            "mode": "two_wheeler_petrol", "km_per_week": 100.0,
            "flights_per_year": 0, "avg_flight_km": 0.0,
        })
        assert bike < car

    def test_flight_emissions_per_month(self):
        """12 flights × 1000 km × 0.255 / 12 = 255 kg/month."""
        result = calc_transport_kg({
            "mode": "car_petrol", "km_per_week": 0.0,
            "flights_per_year": 12, "avg_flight_km": 1000.0,
        })
        assert pytest.approx(result, rel=1e-2) == 255.0

    def test_result_always_non_negative(self):
        result = calc_transport_kg({
            "mode": "metro", "km_per_week": 0.0,
            "flights_per_year": 0, "avg_flight_km": 0.0,
        })
        assert result >= 0.0


# ── Energy ────────────────────────────────────────────────────────────────────

class TestCalcEnergyKg:
    def test_basic_electricity_lpg(self):
        # electricity: 200 × 0.716 = 143.2
        # lpg cooking: 1.5 × 30 × 0.4 × 2.983 = 53.694
        result = calc_energy_kg({
            "monthly_kwh": 200.0,
            "has_solar": False,
            "solar_kwh_monthly": 0.0,
            "cooking_fuel": "lpg",
            "cooking_hours_per_day": 1.5,
        })
        expected = 200.0 * 0.716 + 1.5 * 30 * 0.4 * 2.983
        assert pytest.approx(result, rel=1e-2) == expected

    def test_solar_reduces_electricity(self):
        without_solar = calc_energy_kg({
            "monthly_kwh": 200.0, "has_solar": False,
            "solar_kwh_monthly": 0.0, "cooking_fuel": "none",
            "cooking_hours_per_day": 0,
        })
        with_solar = calc_energy_kg({
            "monthly_kwh": 200.0, "has_solar": True,
            "solar_kwh_monthly": 80.0, "cooking_fuel": "none",
            "cooking_hours_per_day": 0,
        })
        assert with_solar < without_solar

    def test_solar_cannot_go_negative(self):
        """Solar offset larger than consumption should give 0, not negative."""
        result = calc_energy_kg({
            "monthly_kwh": 50.0, "has_solar": True,
            "solar_kwh_monthly": 200.0, "cooking_fuel": "none",
            "cooking_hours_per_day": 0,
        })
        assert result >= 0.0

    def test_no_cooking_fuel(self):
        # Only electricity
        result = calc_energy_kg({
            "monthly_kwh": 100.0, "has_solar": False,
            "solar_kwh_monthly": 0.0, "cooking_fuel": "none",
            "cooking_hours_per_day": 0,
        })
        assert pytest.approx(result, rel=1e-2) == 100.0 * 0.716

    def test_electric_cooking_gives_no_extra(self):
        """Electric cooking is already captured in monthly_kwh, so no additional cooking_kg."""
        electric = calc_energy_kg({
            "monthly_kwh": 100.0, "has_solar": False,
            "solar_kwh_monthly": 0.0, "cooking_fuel": "electric",
            "cooking_hours_per_day": 2.0,
        })
        # cooking_kg == 0 for electric, so total == electricity only
        assert pytest.approx(electric, rel=1e-2) == 100.0 * 0.716

    def test_png_cooking(self):
        # Only PNG cooking: 1.0 × 30 × 0.4 × 2.0 = 24.0
        result = calc_energy_kg({
            "monthly_kwh": 0.0, "has_solar": False,
            "solar_kwh_monthly": 0.0, "cooking_fuel": "png",
            "cooking_hours_per_day": 1.0,
        })
        assert pytest.approx(result, rel=1e-2) == 24.0

    def test_zero_consumption_zero_emissions(self):
        result = calc_energy_kg({
            "monthly_kwh": 0.0, "has_solar": False,
            "solar_kwh_monthly": 0.0, "cooking_fuel": "none",
            "cooking_hours_per_day": 0,
        })
        assert result == 0.0


# ── Food ─────────────────────────────────────────────────────────────────────

class TestCalcFoodKg:
    def test_vegan_lower_than_omnivore(self):
        vegan = calc_food_kg({
            "diet_type": "vegan", "meals_per_week_meat": 0,
            "food_waste_kg_per_week": 1.0, "local_produce_percent": 50,
        })
        omnivore = calc_food_kg({
            "diet_type": "omnivore_high_meat", "meals_per_week_meat": 14,
            "food_waste_kg_per_week": 1.0, "local_produce_percent": 50,
        })
        assert vegan < omnivore

    def test_local_produce_reduces_emissions(self):
        non_local = calc_food_kg({
            "diet_type": "omnivore_low_meat", "meals_per_week_meat": 7,
            "food_waste_kg_per_week": 1.0, "local_produce_percent": 0,
        })
        local = calc_food_kg({
            "diet_type": "omnivore_low_meat", "meals_per_week_meat": 7,
            "food_waste_kg_per_week": 1.0, "local_produce_percent": 100,
        })
        assert local < non_local

    def test_zero_food_waste_reduces_emissions(self):
        with_waste = calc_food_kg({
            "diet_type": "vegetarian", "meals_per_week_meat": 0,
            "food_waste_kg_per_week": 5.0, "local_produce_percent": 50,
        })
        no_waste = calc_food_kg({
            "diet_type": "vegetarian", "meals_per_week_meat": 0,
            "food_waste_kg_per_week": 0.0, "local_produce_percent": 50,
        })
        assert no_waste < with_waste

    def test_result_non_negative(self):
        """Food emissions can never be negative."""
        result = calc_food_kg({
            "diet_type": "vegan", "meals_per_week_meat": 0,
            "food_waste_kg_per_week": 0.0, "local_produce_percent": 100,
        })
        assert result >= 0.0

    def test_all_diet_types_produce_positive_results(self):
        diet_types = ["vegan", "vegetarian", "pescatarian", "omnivore_low_meat", "omnivore_high_meat"]
        for diet in diet_types:
            result = calc_food_kg({
                "diet_type": diet, "meals_per_week_meat": 3,
                "food_waste_kg_per_week": 1.0, "local_produce_percent": 40,
            })
            assert result > 0, f"Expected positive emissions for diet type: {diet}"

    def test_diet_ordering(self):
        """Baseline emissions should increase: vegan < vegetarian < omnivore_low < omnivore_high."""
        params = {"meals_per_week_meat": 0, "food_waste_kg_per_week": 0.0, "local_produce_percent": 0}
        vegan     = calc_food_kg({**params, "diet_type": "vegan"})
        vegetarian = calc_food_kg({**params, "diet_type": "vegetarian"})
        omnivore_low = calc_food_kg({**params, "diet_type": "omnivore_low_meat"})
        omnivore_high = calc_food_kg({**params, "diet_type": "omnivore_high_meat"})
        assert vegan < vegetarian < omnivore_low < omnivore_high

    def test_vegan_baseline_is_30(self):
        """With zero waste and zero local discount, vegan baseline = 30 kg."""
        result = calc_food_kg({
            "diet_type": "vegan", "meals_per_week_meat": 0,
            "food_waste_kg_per_week": 0.0, "local_produce_percent": 0,
        })
        assert pytest.approx(result, rel=1e-2) == 30.0


# ── Shopping ──────────────────────────────────────────────────────────────────

class TestCalcShoppingKg:
    def test_basic_shopping(self):
        # delivery: 3 × 4.33 × 0.5 = 6.495
        # fashion: (20/12) × 33.4 = 55.667
        # electronics: (1/12) × 70.0 = 5.833
        result = calc_shopping_kg({
            "online_orders_per_week": 3,
            "clothing_items_per_year": 20,
            "electronics_per_year": 1,
        })
        expected = (3 * 4.33 * 0.5) + (20 / 12 * 33.4) + (1 / 12 * 70.0)
        assert pytest.approx(result, rel=1e-2) == expected

    def test_zero_shopping_zero_emissions(self):
        result = calc_shopping_kg({
            "online_orders_per_week": 0,
            "clothing_items_per_year": 0,
            "electronics_per_year": 0,
        })
        assert result == 0.0

    def test_more_electronics_more_emissions(self):
        low = calc_shopping_kg({
            "online_orders_per_week": 0, "clothing_items_per_year": 0,
            "electronics_per_year": 1,
        })
        high = calc_shopping_kg({
            "online_orders_per_week": 0, "clothing_items_per_year": 0,
            "electronics_per_year": 5,
        })
        assert high > low

    def test_more_deliveries_more_emissions(self):
        low = calc_shopping_kg({
            "online_orders_per_week": 1, "clothing_items_per_year": 0,
            "electronics_per_year": 0,
        })
        high = calc_shopping_kg({
            "online_orders_per_week": 10, "clothing_items_per_year": 0,
            "electronics_per_year": 0,
        })
        assert high > low


# ── Waste ─────────────────────────────────────────────────────────────────────

class TestCalcWasteKg:
    def test_recycling_reduces_emissions(self):
        no_recycle = calc_waste_kg({
            "waste_bins_per_week": 2.0, "recycles": False, "composts": False,
        })
        with_recycle = calc_waste_kg({
            "waste_bins_per_week": 2.0, "recycles": True, "composts": False,
        })
        assert with_recycle < no_recycle

    def test_composting_further_reduces_emissions(self):
        recycle_only = calc_waste_kg({
            "waste_bins_per_week": 2.0, "recycles": True, "composts": False,
        })
        recycle_and_compost = calc_waste_kg({
            "waste_bins_per_week": 2.0, "recycles": True, "composts": True,
        })
        assert recycle_and_compost < recycle_only

    def test_zero_waste_zero_emissions(self):
        result = calc_waste_kg({
            "waste_bins_per_week": 0.0, "recycles": True, "composts": True,
        })
        assert result == 0.0

    def test_more_bins_more_emissions(self):
        low = calc_waste_kg({"waste_bins_per_week": 1.0, "recycles": False, "composts": False})
        high = calc_waste_kg({"waste_bins_per_week": 5.0, "recycles": False, "composts": False})
        assert high > low


# ── Scoring & Labels ──────────────────────────────────────────────────────────

class TestKgToScore:
    def test_zero_kg_gives_max_score(self):
        score = kg_to_score(0.0, "transport")
        assert score == 100

    def test_high_kg_gives_zero_score(self):
        """Very high emissions should clamp to 0 (not go negative)."""
        score = kg_to_score(9999.0, "transport")
        assert score == 0

    def test_score_in_valid_range(self):
        for kg in [0, 50, 120, 300, 1000]:
            score = kg_to_score(kg, "transport")
            assert 0 <= score <= 100, f"Score {score} out of range for kg={kg}"

    def test_all_domains_produce_valid_scores(self):
        domains = ["transport", "energy", "food", "shopping", "waste"]
        for domain in domains:
            score = kg_to_score(100.0, domain)
            assert 0 <= score <= 100, f"Invalid score for domain: {domain}"

    def test_baseline_gives_50_score(self):
        """At exactly the domain baseline, score = 100 - 50 = 50."""
        # transport baseline = 120
        score = kg_to_score(120.0, "transport")
        assert score == 50

    def test_lower_kg_means_higher_score(self):
        low_score = kg_to_score(50.0, "energy")
        high_score = kg_to_score(10.0, "energy")
        assert high_score > low_score


class TestScoreToLabel:
    def test_excellent_label(self):
        assert score_to_label(95) == "Excellent"
        assert score_to_label(90) == "Excellent"

    def test_good_label(self):
        assert score_to_label(80) == "Good"
        assert score_to_label(70) == "Good"

    def test_moderate_label(self):
        assert score_to_label(60) == "Moderate"
        assert score_to_label(50) == "Moderate"

    def test_needs_improvement_label(self):
        assert score_to_label(40) == "Needs Improvement"
        assert score_to_label(30) == "Needs Improvement"

    def test_critical_label(self):
        assert score_to_label(29) == "Critical"
        assert score_to_label(0) == "Critical"

    def test_all_valid_scores_return_label(self):
        valid_labels = {"Excellent", "Good", "Moderate", "Needs Improvement", "Critical"}
        for score in range(0, 101):
            label = score_to_label(score)
            assert label in valid_labels


# ── Full Profile Integration ──────────────────────────────────────────────────

class TestCalculateFullProfile:
    def test_returns_required_keys(self, typical_lifestyle):
        profile = calculate_full_profile(typical_lifestyle)
        required_keys = [
            "total_kg_co2_month",
            "overall_score",
            "overall_label",
            "domain_scores",
            "highest_impact_domain",
            "highest_impact_percent",
            "vs_city_average_percent",
            "monthly_cost_inr",
        ]
        for key in required_keys:
            assert key in profile, f"Missing required key: {key}"

    def test_total_is_sum_of_domains(self, typical_lifestyle):
        profile = calculate_full_profile(typical_lifestyle)
        domain_sum = sum(
            v["kg_co2_month"] for v in profile["domain_scores"].values()
        )
        assert pytest.approx(profile["total_kg_co2_month"], rel=1e-3) == domain_sum

    def test_overall_score_is_valid(self, typical_lifestyle):
        profile = calculate_full_profile(typical_lifestyle)
        assert 0 <= profile["overall_score"] <= 100

    def test_eco_lifestyle_has_lower_footprint_than_high(self, eco_lifestyle, high_footprint_lifestyle):
        eco_profile = calculate_full_profile(eco_lifestyle)
        high_profile = calculate_full_profile(high_footprint_lifestyle)
        assert eco_profile["total_kg_co2_month"] < high_profile["total_kg_co2_month"]

    def test_eco_lifestyle_has_higher_score(self, eco_lifestyle, high_footprint_lifestyle):
        eco_profile = calculate_full_profile(eco_lifestyle)
        high_profile = calculate_full_profile(high_footprint_lifestyle)
        assert eco_profile["overall_score"] > high_profile["overall_score"]

    def test_domain_scores_have_required_fields(self, typical_lifestyle):
        profile = calculate_full_profile(typical_lifestyle)
        for domain, data in profile["domain_scores"].items():
            assert "kg_co2_month" in data, f"Missing kg_co2_month in {domain}"
            assert "score" in data, f"Missing score in {domain}"
            assert "label" in data, f"Missing label in {domain}"
            assert "vs_average_percent" in data, f"Missing vs_average_percent in {domain}"

    def test_highest_impact_domain_is_valid(self, typical_lifestyle):
        profile = calculate_full_profile(typical_lifestyle)
        valid_domains = {"transport", "energy", "food", "shopping", "waste"}
        assert profile["highest_impact_domain"] in valid_domains

    def test_highest_impact_percent_sums_correctly(self, typical_lifestyle):
        profile = calculate_full_profile(typical_lifestyle)
        # The highest impact percent should correspond to the domain with highest kg
        domain = profile["highest_impact_domain"]
        expected_pct = (
            profile["domain_scores"][domain]["kg_co2_month"]
            / profile["total_kg_co2_month"]
            * 100
        )
        assert pytest.approx(profile["highest_impact_percent"], rel=1e-2) == expected_pct

    def test_monthly_cost_inr_positive(self, typical_lifestyle):
        profile = calculate_full_profile(typical_lifestyle)
        assert profile["monthly_cost_inr"] > 0

    def test_all_five_domains_present(self, typical_lifestyle):
        profile = calculate_full_profile(typical_lifestyle)
        assert set(profile["domain_scores"].keys()) == {"transport", "energy", "food", "shopping", "waste"}

    def test_vs_city_average_direction(self, eco_lifestyle, high_footprint_lifestyle):
        """Eco user should be below city average; high user should be above."""
        eco_profile = calculate_full_profile(eco_lifestyle)
        high_profile = calculate_full_profile(high_footprint_lifestyle)
        assert eco_profile["vs_city_average_percent"] < 0
        assert high_profile["vs_city_average_percent"] > 0

    def test_profile_with_custom_city(self, typical_lifestyle):
        typical_lifestyle["city"] = "bangalore"
        profile = calculate_full_profile(typical_lifestyle)
        assert "vs_city_average_percent" in profile

    def test_profile_with_unknown_city_fallback(self, typical_lifestyle):
        typical_lifestyle["city"] = "unknown_city_xyz"
        profile = calculate_full_profile(typical_lifestyle)
        assert "vs_city_average_percent" in profile
