"""
core/limiter.py — Shared SlowAPI rate limiter instance.

Defined here (not in main.py) to prevent circular imports:
  main.py imports routers, routers import limiter — this breaks if limiter lives in main.py.

Usage in route files:
    from app.core.limiter import limiter
    @limiter.limit("10/minute")
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

# One shared instance: key by client IP, no default limits
# (each endpoint applies its own @limiter.limit decorator)
limiter = Limiter(key_func=get_remote_address, default_limits=[])
