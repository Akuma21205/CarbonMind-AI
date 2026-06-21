"""
carbon_calculator.py — Pure Python emission calculator (NO AI here)

MENTOR NOTE:
This is the foundation of the whole app. Pure deterministic math.
The Profile Agent will CALL these functions, not replace them.
Separation of concerns = testable + reliable.

WHAT: Converts lifestyle inputs → kg CO2/month per domain
WHY:  Agents should reason, not do arithmetic. Keep math here.
HOW:  Load the JSON factors → multiply by usage → sum per domain
WHERE: Called by profile_agent.py and by tests directly
WHEN: Every time a user submits or updates their lifestyle profile
"""
import json
from pathlib import Path

# Load India MoEFCC 2023 emission factors from local JSON
# Path resolves relative to this file: backend/app/services/ → project root
with open(Path(__file__).parents[3] / "emission_factors" / "india_moefcc_2023.json", "r") as f:
    FACTORS = json.load(f)

# ─── Transport ───────────────────────────────────────────────────────────────
def calc_transport_kg(transport: dict) -> float:
    """
    Calculate monthly CO2 (kg) from transport inputs.

    INPUTS (from TransportInput schema):
      - mode: str (e.g. "car_petrol", "metro", "bicycle")
      - km_per_week: float
      - flights_per_year: int
      - avg_flight_km: float

    FORMULA:
      weekly_kg = km_per_week × FACTORS["transport"][mode]["factor"]
      monthly_kg = weekly_kg × 4.33   ← (52 weeks / 12 months)
      flight_kg = (flights_per_year × avg_flight_km × flight_factor) / 12

    TODO:
      1. Look up the emission factor for transport["mode"] from FACTORS
      2. Calculate monthly road CO2 using the formula above
      3. Calculate monthly flight CO2 (factor is FACTORS["transport"]["domestic_flight"]["factor"])
      4. Return road + flight total
      5. Handle edge case: if mode is "bicycle" or "walking", factor is 0
    """

    mode = transport["mode"]
    if mode == "bicycle" or mode == "walking":
      return 0.0

    factor = FACTORS["transport"][mode]["factor"]
    flight = FACTORS["transport"]["domestic_flight"]["factor"]

    monthly_kg = transport["km_per_week"] * factor * 4.33
    flight_kg = (transport["flights_per_year"] * transport["avg_flight_km"] * flight) / 12
    return monthly_kg + flight_kg

# ─── Energy ──────────────────────────────────────────────────────────────────
def calc_energy_kg(energy: dict) -> float:
    """
    Calculate monthly CO2 (kg) from home energy inputs.

    INPUTS:
      - monthly_kwh: float
      - has_solar: bool
      - solar_kwh_monthly: float (subtract this from grid usage)
      - cooking_fuel: str ("lpg" | "png" | "electric" | "none")
      - cooking_hours_per_day: float

    FORMULA:
      net_kwh = monthly_kwh - solar_kwh_monthly (if has_solar)
      electricity_kg = net_kwh × FACTORS["grid_electricity"]["factor"]  (0.716)
      
      For LPG cooking: avg 0.4 kg LPG/hour → cooking_kg = hours/day × 30 × 0.4 × 2.983
      For PNG: similar but use FACTORS["png_cooking"]["factor"]
      For electric: already captured in electricity
      For none: 0

    TODO:
      1. Calculate net grid electricity after solar offset
      2. Multiply by 0.716 (grid factor)
      3. Calculate cooking fuel CO2 based on fuel type
      4. Return total
    """ 
    net_kwh = energy["monthly_kwh"]
    if energy["has_solar"]:  # '== True' is optional in Python
      net_kwh -= energy["solar_kwh_monthly"]

    net_kwh = max(0, net_kwh)
    
    # Remove the (0.716) at the end, as Python thinks you are trying to call a function
    electricity_kg = net_kwh * FACTORS["grid_electricity"]["factor"]

    # Delete the broken 'cooking_kg=...*FACTORS[]' line.
    cooking_kg = 0.0 # set a default

    if energy["cooking_fuel"] == "lpg":
      cooking_kg = energy["cooking_hours_per_day"] * 30 * 0.4 * FACTORS["cooking"]["lpg"]["factor"]
    elif energy["cooking_fuel"] == "png": # Use elif
      cooking_kg = energy["cooking_hours_per_day"] * 30 * 0.4 * FACTORS["cooking"]["png"]["factor"]
    elif energy["cooking_fuel"] in ("electric", "none"): # Use 'in' instead of '==' for tuples
      cooking_kg = 0.0
    
    return electricity_kg + cooking_kg

# ─── Food ────────────────────────────────────────────────────────────────────
def calc_food_kg(food: dict) -> float:
    """
    Calculate monthly CO2 (kg) from food habits.

    INPUTS:
      - diet_type: str (vegan/vegetarian/pescatarian/omnivore_low_meat/omnivore_high_meat)
      - meals_per_week_meat: int
      - food_waste_kg_per_week: float
      - local_produce_percent: int (0-100, local = 20% lower emissions)

    APPROACH — use diet_type as a baseline lookup:
      Diet baselines (kg CO2/month):
        vegan: 30, vegetarian: 50, pescatarian: 70,
        omnivore_low_meat: 90, omnivore_high_meat: 150

    FORMULA:
      base = diet_baseline[diet_type]
      meat_adjustment = meals_per_week_meat × 4.33 × avg_meal_kg(0.15) × beef_factor(27)
      waste_kg = food_waste_kg_per_week × 4.33 × FACTORS["food"]["food_waste_landfill"]["factor"]
      local_discount = base × (local_produce_percent / 100) × 0.20

    TODO:
      1. Define diet_baseline dict
      2. Calculate meat adjustment (use chicken factor 6.9 as average meat)
      3. Calculate food waste CO2
      4. Apply local produce discount
      5. Return total (ensure >= 0)
    """
    diet_baseline = {
      "vegan": 30,
      "vegetarian": 50,
      "pescatarian": 70,
      "omnivore_low_meat": 90,
      "omnivore_high_meat": 150,
    }
    base = diet_baseline[food["diet_type"]]
    meat_adjustment = food["meals_per_week_meat"] *4.33*0.15*FACTORS["food"]["chicken"]["factor"]
    waste_kg = food["food_waste_kg_per_week"]*4.33*FACTORS["food"]["food_waste_landfill"]["factor"]
    local_discount = base * (food["local_produce_percent"]/100)*0.20
    total = base + meat_adjustment + waste_kg - local_discount


    return max(0, total)
    


# ─── Shopping ────────────────────────────────────────────────────────────────
def calc_shopping_kg(shopping: dict) -> float:
    """
    Calculate monthly CO2 (kg) from shopping inputs.
    """
    delivery_kg = shopping["online_orders_per_week"] * 4.33 * FACTORS["shopping"]["online_delivery_package"]["factor"]
    fashion_kg = (shopping["clothing_items_per_year"] / 12) * FACTORS["shopping"]["fast_fashion_garment"]["factor"]
    electronics_kg = (shopping["electronics_per_year"] / 12) * FACTORS["shopping"]["electronics_smartphone"]["factor"]
    return delivery_kg + fashion_kg + electronics_kg

# ─── Waste ───────────────────────────────────────────────────────────────────
def calc_waste_kg(waste: dict) -> float:
    """
    Calculate monthly CO2 (kg) from waste inputs.
    """
    raw_kg = waste["waste_bins_per_week"] * 5 * 4.33
    if waste["recycles"]:
        raw_kg *= 0.6
    if waste["composts"]:
        raw_kg *= 0.8
    
    co2 = raw_kg * FACTORS["waste"]["landfill_waste"]["factor"]
    return co2

# ─── Domain Score ────────────────────────────────────────────────────────────
def kg_to_score(kg_co2: float, domain: str) -> int:
    """
    Convert raw kg CO2 → a 0–100 Impact Score for a domain.
    Higher score = BETTER (lower emissions).
    """
    domain_baselines = {
        "transport": 120,
        "energy": 95,
        "food": 90,
        "shopping": 40,
        "waste": 25
    }
    
    baseline = domain_baselines.get(domain, 100)
    score = 100 - ((kg_co2 / baseline) * 50)
    return int(max(0, min(100, score)))


def score_to_label(score: int) -> str:
    """
    Map score to label string.
    """
    if score >= 90:
        return "Excellent"
    elif score >= 70:
        return "Good"
    elif score >= 50:
        return "Moderate"
    elif score >= 30:
        return "Needs Improvement"
    else:
        return "Critical"

# ─── Main entry point ────────────────────────────────────────────────────────
def calculate_full_profile(lifestyle: dict) -> dict:
    """
    Orchestrates all domain calculators → returns a dict that matches
    the CarbonProfile Pydantic schema (for use by Profile Agent).
    """
    # 1. Calculate each domain
    transport_kg = calc_transport_kg(lifestyle["transport"])
    energy_kg = calc_energy_kg(lifestyle["energy"])
    food_kg = calc_food_kg(lifestyle["food"])
    shopping_kg = calc_shopping_kg(lifestyle["shopping"])
    waste_kg = calc_waste_kg(lifestyle["waste"])
    
    # 2. Sum
    total_kg_co2_month = transport_kg + energy_kg + food_kg + shopping_kg + waste_kg
    
    # 3. Calculate Scores
    scores = {
        "transport": {"kg": transport_kg, "score": kg_to_score(transport_kg, "transport")},
        "energy": {"kg": energy_kg, "score": kg_to_score(energy_kg, "energy")},
        "food": {"kg": food_kg, "score": kg_to_score(food_kg, "food")},
        "shopping": {"kg": shopping_kg, "score": kg_to_score(shopping_kg, "shopping")},
        "waste": {"kg": waste_kg, "score": kg_to_score(waste_kg, "waste")}
    }
    
    # Overall score (average of domain scores)
    overall_score = int(sum(s["score"] for s in scores.values()) / 5)
    
    # 4. Highest impact domain
    highest_impact_domain = max(scores.items(), key=lambda x: x[1]["kg"])[0]
    highest_impact_kg = scores[highest_impact_domain]["kg"]
    highest_impact_percent = (highest_impact_kg / total_kg_co2_month) * 100 if total_kg_co2_month > 0 else 0
    
    # 5. City average
    city_averages = FACTORS["india_averages"]["city_averages_monthly_kg"]
    city = lifestyle.get("city", "hyderabad").lower()
    city_avg = city_averages.get(city, 584)
    
    # 6. vs_city_average_percent
    vs_city_average_percent = ((total_kg_co2_month - city_avg) / city_avg) * 100
    
    # 7. cost proxy
    monthly_cost_inr = total_kg_co2_month * 0.5
    
    # Build Domain Score Dict
    domain_scores_dict = {}
    for dom, data in scores.items():
        dom_avg_kg = city_avg * (data["kg"]/total_kg_co2_month) if total_kg_co2_month > 0 else city_avg / 5 # rough domain avg
        vs_avg = ((data["kg"] - dom_avg_kg) / dom_avg_kg) * 100 if dom_avg_kg > 0 else 0
        domain_scores_dict[dom] = {
            "kg_co2_month": data["kg"],
            "score": data["score"],
            "label": score_to_label(data["score"]),
            "vs_average_percent": vs_avg
        }
        
    return {
        "total_kg_co2_month": total_kg_co2_month,
        "overall_score": overall_score,
        "overall_label": score_to_label(overall_score),
        "domain_scores": domain_scores_dict,
        "highest_impact_domain": highest_impact_domain,
        "highest_impact_percent": highest_impact_percent,
        "vs_city_average_percent": vs_city_average_percent,
        "monthly_cost_inr": monthly_cost_inr
    }
