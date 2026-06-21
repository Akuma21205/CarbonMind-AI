"""
conftest.py — Pytest fixtures shared across all test modules.
"""
import pytest
import sys
import os

# Ensure the backend app package is importable from the tests directory
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


# ── Shared lifestyle fixture ──────────────────────────────────────────────────

@pytest.fixture
def typical_lifestyle() -> dict:
    """A representative middle-class Indian urban lifestyle (Hyderabad)."""
    return {
        "transport": {
            "mode": "car_petrol",
            "km_per_week": 100.0,
            "flights_per_year": 2,
            "avg_flight_km": 1200.0,
        },
        "energy": {
            "monthly_kwh": 250.0,
            "has_solar": False,
            "solar_kwh_monthly": 0.0,
            "cooking_fuel": "lpg",
            "cooking_hours_per_day": 1.5,
        },
        "food": {
            "diet_type": "omnivore_low_meat",
            "meals_per_week_meat": 7,
            "food_waste_kg_per_week": 1.5,
            "local_produce_percent": 40,
        },
        "shopping": {
            "online_orders_per_week": 3,
            "clothing_items_per_year": 20,
            "electronics_per_year": 1,
        },
        "waste": {
            "waste_bins_per_week": 2.0,
            "recycles": True,
            "composts": False,
        },
    }


@pytest.fixture
def eco_lifestyle() -> dict:
    """A low-footprint lifestyle for boundary testing."""
    return {
        "transport": {
            "mode": "metro",
            "km_per_week": 50.0,
            "flights_per_year": 0,
            "avg_flight_km": 0.0,
        },
        "energy": {
            "monthly_kwh": 80.0,
            "has_solar": True,
            "solar_kwh_monthly": 60.0,
            "cooking_fuel": "lpg",
            "cooking_hours_per_day": 1.0,
        },
        "food": {
            "diet_type": "vegan",
            "meals_per_week_meat": 0,
            "food_waste_kg_per_week": 0.5,
            "local_produce_percent": 80,
        },
        "shopping": {
            "online_orders_per_week": 1,
            "clothing_items_per_year": 5,
            "electronics_per_year": 0,
        },
        "waste": {
            "waste_bins_per_week": 1.0,
            "recycles": True,
            "composts": True,
        },
    }


@pytest.fixture
def high_footprint_lifestyle() -> dict:
    """A high-impact lifestyle for upper-bound testing."""
    return {
        "transport": {
            "mode": "car_petrol",
            "km_per_week": 500.0,
            "flights_per_year": 10,
            "avg_flight_km": 2000.0,
        },
        "energy": {
            "monthly_kwh": 1000.0,
            "has_solar": False,
            "solar_kwh_monthly": 0.0,
            "cooking_fuel": "lpg",
            "cooking_hours_per_day": 3.0,
        },
        "food": {
            "diet_type": "omnivore_high_meat",
            "meals_per_week_meat": 14,
            "food_waste_kg_per_week": 5.0,
            "local_produce_percent": 10,
        },
        "shopping": {
            "online_orders_per_week": 10,
            "clothing_items_per_year": 50,
            "electronics_per_year": 3,
        },
        "waste": {
            "waste_bins_per_week": 5.0,
            "recycles": False,
            "composts": False,
        },
    }
