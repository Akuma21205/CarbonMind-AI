"""
routes_auth.py — Firebase Authentication Sync Endpoint

Since Firebase handles actual user registration and login on the frontend,
this endpoint allows the frontend to synchronize the Firebase user with our
local SQLite database. It extracts the UID, email, and name from the Firebase token
and creates or updates the user record.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import firebase_admin
from firebase_admin import auth
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db.database import get_db, User

logger = get_logger(__name__)
router = APIRouter()
security = HTTPBearer()

class SyncResponse(BaseModel):
    message: str
    user_id: int
    firebase_uid: str
    email: str
    name: str

@router.post("/sync", response_model=SyncResponse)
async def sync_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
):
    """
    Verifies the Firebase ID token and syncs the user to the local database.
    If the user doesn't exist, they are created. If they do, their basic info is updated.
    """
    token = credentials.credentials

    try:
        decoded_token = auth.verify_id_token(token)
        firebase_uid = decoded_token.get("uid")
        email = decoded_token.get("email", "")
        name = decoded_token.get("name", email.split("@")[0] if email else "Unknown User")
    except Exception as exc:
        logger.warning("Firebase token verification failed during sync: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )

    # Check if user exists
    result = await db.execute(select(User).where(User.firebase_uid == firebase_uid))
    user = result.scalar_one_or_none()

    if user:
        # Update existing user info
        user.email = email
        user.name = name
        logger.info("Synced existing user: %s (uid=%s)", email, firebase_uid)
    else:
        # Create new user
        user = User(
            firebase_uid=firebase_uid,
            email=email,
            name=name,
            # Defaults for local fields
            city="hyderabad",
            age_group="18-25"
        )
        db.add(user)
        logger.info("Created new user from Firebase sync: %s (uid=%s)", email, firebase_uid)

    await db.commit()
    await db.refresh(user)

    return SyncResponse(
        message="User synced successfully.",
        user_id=user.id,
        firebase_uid=user.firebase_uid,
        email=user.email,
        name=user.name
    )

# Avoid circular import by importing inside the function
@router.get("/me")
async def get_current_user_profile(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
):
    """Get the profile of the currently authenticated Firebase user."""
    from app.core.security import get_current_user
    current_user = await get_current_user(credentials, db)

    return {
        "id": current_user.id,
        "firebase_uid": current_user.firebase_uid,
        "email": current_user.email,
        "name": current_user.name,
        "city": current_user.city,
        "age_group": current_user.age_group,
        "streak_days": current_user.streak_days,
        "longest_streak": current_user.longest_streak,
    }
