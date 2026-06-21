"""
main.py — FastAPI Application Entry Point

Wires together:
  - Startup/shutdown lifecycle (DB init, logging setup)
  - CORS, Request-ID, Timing, and GZip middleware
  - Rate limiting via slowapi (AI-heavy endpoints: 10 req/min/IP)
  - Global exception handler returning standardised ErrorResponse
  - All API routers
"""

from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.middleware import RequestIDMiddleware, SecurityHeadersMiddleware, TimingMiddleware
from app.db.database import init_db

# ── Routes ────────────────────────────────────────────────────────────────────
from app.api.routes_auth import router as auth_router
from app.api.routes_carbon import router as carbon_router
from app.api.routes_chat import router as chat_router
from app.api.routes_goals import router as goals_router
from app.api.routes_simulation import router as simulation_router
from app.api.routes_streaks import router as streaks_router
from app.api.routes_vision import router as vision_router
from app.api.routes_maps import router as maps_router

logger = get_logger(__name__)

from app.core.limiter import limiter

# ── Lifespan ──────────────────────────────────────────────────────────────────

import firebase_admin
from firebase_admin import credentials

@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    logger.info("CarbonMind AI starting up (version=%s)", settings.APP_VERSION)
    
    # Initialize Firebase Admin
    if not firebase_admin._apps:
        try:
            cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
            firebase_admin.initialize_app(cred)
            logger.info("Firebase Admin initialized via %s", settings.FIREBASE_CREDENTIALS_PATH)
        except Exception as e:
            logger.error("Failed to initialize Firebase Admin: %s", e)

    await init_db()
    logger.info("Database initialized")
    yield
    logger.info("CarbonMind AI shutting down")


# ── Application ───────────────────────────────────────────────────────────────

app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    description="AI-powered personal carbon footprint coach for India",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Attach rate limiter state to app
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


# ── Middleware (order matters: first added = outermost) ───────────────────────

app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(TimingMiddleware)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(SecurityHeadersMiddleware)  # outermost — wraps all responses


# ── Global Exception Handler ──────────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all handler: return a standardised error JSON instead of a raw 500."""
    request_id = getattr(request.state, "request_id", "-")
    logger.exception(
        "Unhandled exception on %s %s | req_id=%s",
        request.method,
        request.url.path,
        request_id,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "An unexpected error occurred. Please try again.",
            "code": "internal_error",
            "timestamp": datetime.utcnow().isoformat(),
            "request_id": request_id,
        },
    )


# ── Health Check ──────────────────────────────────────────────────────────────

@app.get("/health", tags=["health"])
async def health_check():
    return {
        "status": "ok",
        "service": settings.APP_TITLE,
        "version": settings.APP_VERSION,
    }


# ── Routers ───────────────────────────────────────────────────────────────────

app.include_router(auth_router,       prefix="/api/auth",       tags=["auth"])
app.include_router(carbon_router,     prefix="/api/carbon",     tags=["carbon"])
app.include_router(chat_router,       prefix="/api/chat",       tags=["chat"])
app.include_router(goals_router,      prefix="/api/goals",      tags=["goals"])
app.include_router(simulation_router, prefix="/api/simulation", tags=["simulation"])
app.include_router(streaks_router,    prefix="/api/streaks",    tags=["streaks"])
app.include_router(vision_router,     prefix="/api/vision",     tags=["vision"])
app.include_router(maps_router,       prefix="/api/maps",       tags=["maps"])
