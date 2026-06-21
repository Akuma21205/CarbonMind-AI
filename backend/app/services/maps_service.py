"""
maps_service.py — Google Maps API Service

Handles calls to the Google Maps Distance Matrix API to calculate
hyper-accurate commute distances and transit alternatives.
"""

import httpx
from fastapi import HTTPException

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

async def get_commute_distance(origin: str, destination: str, mode: str = "driving") -> dict:
    """
    Calls the Google Maps Distance Matrix API to get the distance between two addresses.
    mode can be: 'driving', 'walking', 'bicycling', 'transit'
    """
    if not settings.GOOGLE_MAPS_API_KEY or settings.GOOGLE_MAPS_API_KEY == "your_google_maps_api_key_here":
        # Return mock data if API key is not configured, to avoid breaking local dev
        logger.warning("GOOGLE_MAPS_API_KEY not configured. Returning mock commute data.")
        return {
            "distance_km": 15.5,
            "duration_mins": 45,
            "origin_address": f"Mock Origin ({origin})",
            "destination_address": f"Mock Destination ({destination})",
            "mode": mode
        }

    url = "https://maps.googleapis.com/maps/api/distancematrix/json"
    params = {
        "origins": origin,
        "destinations": destination,
        "mode": mode,
        "key": settings.GOOGLE_MAPS_API_KEY
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, params=params, timeout=10.0)
            response.raise_for_status()
            data = response.json()
            
            if data.get("status") != "OK":
                logger.error("Maps API error: %s", data)
                raise HTTPException(status_code=400, detail=f"Maps API Error: {data.get('status')}")

            element = data["rows"][0]["elements"][0]
            if element.get("status") != "OK":
                raise HTTPException(status_code=400, detail="Could not calculate route between these addresses.")

            # extract values
            distance_meters = element["distance"]["value"]
            duration_seconds = element["duration"]["value"]
            
            return {
                "distance_km": round(distance_meters / 1000.0, 1),
                "duration_mins": round(duration_seconds / 60.0),
                "origin_address": data["origin_addresses"][0],
                "destination_address": data["destination_addresses"][0],
                "mode": mode
            }
            
        except httpx.RequestError as exc:
            logger.exception("Google Maps API request failed")
            raise HTTPException(status_code=503, detail="Failed to reach Google Maps service.")
