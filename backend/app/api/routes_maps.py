"""
routes_maps.py — Google Maps Integration Endpoint

Allows the frontend to request accurate commute distances
based on text addresses or coordinates.
"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.core.logging import get_logger
from app.core.security import get_current_user
from app.db.database import User
from app.services.maps_service import get_commute_distance

logger = get_logger(__name__)
router = APIRouter()

class CommuteDistanceResponse(BaseModel):
    distance_km: float
    duration_mins: int
    origin_address: str
    destination_address: str
    mode: str

@router.get("/distance", response_model=CommuteDistanceResponse)
async def get_distance(
    origin: str = Query(..., description="Starting address or lat,lng"),
    destination: str = Query(..., description="Ending address or lat,lng"),
    mode: str = Query("driving", description="driving, walking, bicycling, or transit"),
    current_user: User = Depends(get_current_user),
):
    """
    Get the exact commute distance between two locations using Google Maps APIs.
    """
    logger.info("Maps distance requested by user_id=%s: %s -> %s (%s)", current_user.id, origin, destination, mode)
    
    result = await get_commute_distance(origin, destination, mode)
    return CommuteDistanceResponse(**result)
