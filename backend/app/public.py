"""Guards for running VoicePilot on a free public URL (PUBLIC_DEMO=true).

- Per-visitor rate limits (in memory, sliding 60-second window) -> HTTP 429.
- A daily Gemini call budget so a public link cannot run up the API bill; when it is used up the
  offline rule engine answers from the same data.
- Scheduled reset of the synthetic data so every visitor gets a clean demo.
"""
from __future__ import annotations

import threading
import time
from collections import deque
from datetime import datetime, timedelta

from fastapi import Request
from fastapi.responses import JSONResponse

from .config import now, settings

_LOCK = threading.Lock()
_HITS: dict[tuple[str, str], deque] = {}
_MAX_KEYS = 20_000


def client_ip(request: Request) -> str:
    # Behind Hugging Face / Render / Cloud Run the real visitor is the first X-Forwarded-For entry.
    fwd = request.headers.get("x-forwarded-for", "")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _bucket(path: str, method: str) -> tuple[str, int] | None:
    if not path.startswith("/api/") or method not in ("POST", "PATCH", "PUT", "DELETE"):
        return None
    if path in ("/api/chat", "/api/voice/transcribe"):
        return "assistant", settings.rate_limit_per_min
    if path == "/api/admin/reset-demo":
        return "reset", 2
    return "write", settings.write_limit_per_min


def check_rate(ip: str, path: str, method: str) -> int | None:
    """Returns seconds to wait if the visitor is over the limit, else None."""
    b = _bucket(path, method)
    if not b or b[1] <= 0:
        return None
    name, limit = b
    t = time.monotonic()
    with _LOCK:
        if len(_HITS) > _MAX_KEYS:
            _HITS.clear()
        q = _HITS.setdefault((ip, name), deque())
        while q and t - q[0] > 60:
            q.popleft()
        if len(q) >= limit:
            return int(60 - (t - q[0])) + 1
        q.append(t)
    return None


async def rate_limit_middleware(request: Request, call_next):
    if settings.public_demo:
        wait = check_rate(client_ip(request), request.url.path, request.method)
        if wait:
            return JSONResponse(status_code=429, headers={"Retry-After": str(wait)},
                                content={"detail": f"Too many requests from your connection. Please wait {wait} seconds and try again.",
                                         "code": "rate_limited"})
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "microphone=(self), camera=(), geolocation=()")
    return response


# ---------------------------------------------------------------------------------- Gemini budget
_GEMINI = {"day": "", "count": 0}


def gemini_allowed() -> bool:
    """Reserve one Gemini call from today's budget (IST day). False when the budget is used up."""
    if not settings.public_demo or settings.gemini_daily_limit <= 0:
        return True
    day = now().date().isoformat()
    with _LOCK:
        if _GEMINI["day"] != day:
            _GEMINI.update(day=day, count=0)
        if _GEMINI["count"] >= settings.gemini_daily_limit:
            return False
        _GEMINI["count"] += 1
        return True


def gemini_usage() -> dict:
    return {"used_today": _GEMINI["count"] if _GEMINI["day"] == now().date().isoformat() else 0,
            "daily_limit": settings.gemini_daily_limit}


# ---------------------------------------------------------------------------------- scheduled reset
STATE: dict = {"last_reset": None, "next_reset": None}


def _reset_once() -> None:
    from . import agent
    from .db import SessionLocal
    from .seed import reseed
    db = SessionLocal()
    try:
        reseed(db)
        agent.clear_sessions()
    finally:
        db.close()


def start_reset_scheduler() -> None:
    hours = settings.demo_reset_hours
    if hours <= 0:
        return
    STATE["last_reset"] = now()
    STATE["next_reset"] = now() + timedelta(hours=hours)

    def loop():
        while True:
            time.sleep(max(60.0, hours * 3600))
            try:
                _reset_once()
                STATE["last_reset"] = now()
            except Exception as e:  # keep the scheduler alive; next run retries
                print(f"[public-demo] scheduled reset failed: {e!r}", flush=True)
            STATE["next_reset"] = now() + timedelta(hours=hours)

    threading.Thread(target=loop, name="demo-reset", daemon=True).start()


def info() -> dict:
    nr: datetime | None = STATE["next_reset"]
    return {"public_demo": settings.public_demo, "reset_hours": settings.demo_reset_hours,
            "next_reset": nr.isoformat() if nr else None}
