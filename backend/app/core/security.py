"""
core/security.py — Firebase Authentication Utilities

Provides:
  - FastAPI dependency `get_current_user` for protected routes using Firebase ID tokens.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import firebase_admin
from firebase_admin import auth
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db.database import get_db, User

logger = get_logger(__name__)

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Validates the Firebase ID token and fetches the User from the database.
    Raises 401 if the token is invalid or the user does not exist in our DB.
    """
    token = credentials.credentials

    try:
        # Verify the Firebase token
        decoded_token = auth.verify_id_token(token)
        firebase_uid = decoded_token.get("uid")
        
        if not firebase_uid:
            raise ValueError("No UID in token")
            
    except Exception as exc:
        logger.warning("Firebase token verification failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Fetch the user from the database using firebase_uid
    result = await db.execute(select(User).where(User.firebase_uid == firebase_uid))
    user = result.scalar_one_or_none()

    if not user:
        logger.warning("Authenticated Firebase user %s not found in SQLite DB.", firebase_uid)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found. Please sync your account first.",
        )

    return user
