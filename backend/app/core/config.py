"""
core/config.py — Centralized Configuration via Pydantic Settings

Single source of truth for all environment variables.
Usage:
    from app.core.config import settings
    client = genai.Client(api_key=settings.GEMINI_API_KEY)

Security notes:
    - ALLOWED_ORIGINS: set to your frontend domain in production (e.g. "https://yourapp.com")
    - SECRET_KEY: must be a long, random string — never use the default in production
    - FIREBASE_CREDENTIALS_PATH: path to your Firebase Admin SDK service account JSON
"""

import warnings
from pydantic_settings import BaseSettings, SettingsConfigDict


_INSECURE_SECRET_KEY = "change-me-in-production-use-a-long-random-string"


class Settings(BaseSettings):
    # Gemini AI
    GEMINI_API_KEY: str

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./carbonmind.db"

    # JWT / Session
    # IMPORTANT: Override SECRET_KEY with a long random string in production.
    # Generate with: python -c "import secrets; print(secrets.token_hex(32))"
    SECRET_KEY: str = _INSECURE_SECRET_KEY
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # Google / Firebase
    # FIREBASE_CREDENTIALS_PATH: path to your Firebase Admin SDK service account JSON file.
    FIREBASE_CREDENTIALS_PATH: str = "carbonmind-ai-3a574-firebase-adminsdk-fbsvc-454e31e911.json"
    GOOGLE_MAPS_API_KEY: str | None = None

    # App metadata
    APP_TITLE: str = "CarbonMind AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # CORS — comma-separated list of allowed origins.
    # Example: ALLOWED_ORIGINS=https://carbonmind.app,https://www.carbonmind.app
    # Set to ["*"] only for development.
    ALLOWED_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # Rate limiting (requests per minute per IP for AI-heavy endpoints)
    RATE_LIMIT_AI_PER_MINUTE: int = 10

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    def model_post_init(self, __context: object) -> None:
        """Warn loudly if insecure defaults are detected at startup."""
        if self.SECRET_KEY == _INSECURE_SECRET_KEY and not self.DEBUG:
            warnings.warn(
                "SECRET_KEY is using the insecure default value. "
                "Set a strong SECRET_KEY in your .env file for production.",
                stacklevel=2,
            )


# Module-level singleton — import this everywhere
settings = Settings()
