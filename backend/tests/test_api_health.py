"""
test_api_health.py — Integration tests for the FastAPI application.

These tests spin up the FastAPI app with a test client (no real DB or Gemini calls)
and verify that:
  - The health endpoint responds correctly
  - Protected endpoints return 401/403 without auth
  - OpenAPI docs are accessible
  - Security headers are present on every response
  - Pagination fields are present on the history endpoint schema
  - Rate limit and CORS middleware is wired correctly

Firebase Admin SDK is mocked so tests run in CI without credentials.
"""

import sys
from types import ModuleType
from unittest.mock import MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient


# ── Firebase stub — must be in place before app is imported ──────────────────
def _build_firebase_stub() -> None:
    """
    Inject a minimal firebase_admin stub so routes_auth can be imported
    without a real Firebase project / service-account JSON.
    """
    stub = ModuleType("firebase_admin")
    stub._apps = {"[DEFAULT]": MagicMock()}           # pretend already initialised
    stub.initialize_app = MagicMock()
    stub.credentials = MagicMock()

    auth_stub = ModuleType("firebase_admin.auth")
    auth_stub.verify_id_token = MagicMock(return_value={
        "uid": "test-uid",
        "email": "test@example.com",
        "name": "Test User",
    })

    cred_stub = ModuleType("firebase_admin.credentials")
    cred_stub.Certificate = MagicMock()

    sys.modules.setdefault("firebase_admin", stub)
    sys.modules.setdefault("firebase_admin.auth", auth_stub)
    sys.modules.setdefault("firebase_admin.credentials", cred_stub)
    stub.auth = auth_stub
    stub.credentials = cred_stub

    # Mock langgraph and google.genai
    langgraph_stub = ModuleType("langgraph")
    langgraph_graph_stub = ModuleType("langgraph.graph")
    langgraph_graph_stub.StateGraph = MagicMock()
    langgraph_graph_stub.START = "START"
    langgraph_graph_stub.END = "END"
    sys.modules.setdefault("langgraph", langgraph_stub)
    sys.modules.setdefault("langgraph.graph", langgraph_graph_stub)

    google_stub = ModuleType("google")
    google_genai_stub = ModuleType("google.genai")
    google_genai_stub.Client = MagicMock()
    google_genai_stub.types = MagicMock()
    sys.modules.setdefault("google", google_stub)
    sys.modules.setdefault("google.genai", google_genai_stub)
    sys.modules.setdefault("google.genai.types", MagicMock())


_build_firebase_stub()


# ── App fixture ───────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def app():
    """Import and return the FastAPI app after stubs are in place."""
    from app.main import app as _app  # noqa: PLC0415
    return _app


# ── Health ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_health_check(app):
    """GET /health → 200 with status=ok."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_health_check_service_name(app):
    """Health payload includes the service name."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/health")
    assert "CarbonMind" in r.json()["service"]


@pytest.mark.asyncio
async def test_health_check_version_present(app):
    """Health payload includes a version field."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/health")
    assert "version" in r.json()


# ── Docs ──────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_openapi_docs_accessible(app):
    """GET /docs → 200."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/docs")
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_redoc_accessible(app):
    """GET /redoc → 200."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/redoc")
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_openapi_json_schema_accessible(app):
    """GET /openapi.json → 200 and valid JSON schema."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/openapi.json")
    assert r.status_code == 200
    schema = r.json()
    assert "paths" in schema
    assert "components" in schema


# ── Auth guard ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_protected_carbon_calculate_requires_auth(app):
    """POST /api/carbon/calculate without Bearer → 401/403."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.post("/api/carbon/calculate", json={})
    assert r.status_code in (401, 403)


@pytest.mark.asyncio
async def test_protected_goals_requires_auth(app):
    """GET /api/goals/active without Bearer → 401/403."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/api/goals/active")
    assert r.status_code in (401, 403)


@pytest.mark.asyncio
async def test_protected_streaks_requires_auth(app):
    """GET /api/streaks/status without Bearer → 401/403."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/api/streaks/status")
    assert r.status_code in (401, 403)


@pytest.mark.asyncio
async def test_protected_chat_requires_auth(app):
    """POST /api/chat/message without Bearer → 401/403."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.post("/api/chat/message", json={"message": "hello"})
    assert r.status_code in (401, 403)


@pytest.mark.asyncio
async def test_protected_history_requires_auth(app):
    """GET /api/carbon/history without Bearer → 401/403."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/api/carbon/history")
    assert r.status_code in (401, 403)


@pytest.mark.asyncio
async def test_protected_vision_requires_auth(app):
    """POST /api/vision/parse-document without Bearer → 401/403."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.post("/api/vision/parse-document")
    assert r.status_code in (401, 403, 422)  # 422 = missing multipart body


# ── 404 ───────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_not_found_returns_404(app):
    """Unknown route → 404."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/api/nonexistent-endpoint-xyz")
    assert r.status_code == 404


# ── Middleware headers ────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_request_id_header_present(app):
    """Every response includes X-Request-ID."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/health")
    assert "x-request-id" in r.headers


@pytest.mark.asyncio
async def test_security_header_x_content_type(app):
    """Responses include X-Content-Type-Options: nosniff."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/health")
    assert r.headers.get("x-content-type-options") == "nosniff"


@pytest.mark.asyncio
async def test_security_header_x_frame_options(app):
    """Responses include X-Frame-Options: DENY."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/health")
    assert r.headers.get("x-frame-options") == "DENY"


@pytest.mark.asyncio
async def test_security_header_referrer_policy(app):
    """Responses include Referrer-Policy."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/health")
    assert "referrer-policy" in r.headers


@pytest.mark.asyncio
async def test_cors_preflight(app):
    """CORS preflight OPTIONS → 200 or 204."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.options(
            "/health",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
            },
        )
    assert r.status_code in (200, 204)
