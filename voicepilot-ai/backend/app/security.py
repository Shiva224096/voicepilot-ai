"""Auth + role-based access control (Blueprint §11).

Prototype auth: signed demo tokens (pick a persona on the login screen). In production swap
`decode_token` for Firebase Authentication ID-token verification — the rest of the code only
depends on `current_user` returning a User with org_id and role."""
from __future__ import annotations

import base64
import hashlib
import hmac

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from . import models as m
from .config import settings
from .db import get_db

DOMAINS = ("compliance", "ar", "inventory", "vendor", "ops", "reports", "audit")

ROLE_READ: dict[str, set[str]] = {
    "owner": set(DOMAINS),
    "finance": {"compliance", "ar", "vendor", "reports", "audit", "ops"},
    "warehouse": {"inventory", "reports"},
    "operations": {"ops", "inventory", "compliance", "reports"},
    "procurement": {"vendor", "inventory", "reports"},
    "viewer": set(DOMAINS),
}
ROLE_APPROVE: dict[str, set[str]] = {
    "owner": set(DOMAINS),
    "finance": {"compliance", "ar", "vendor", "reports"},
    "warehouse": {"inventory"},
    "operations": {"ops"},
    "procurement": {"vendor"},
    "viewer": set(),
}


class AccessDenied(Exception):
    def __init__(self, domain: str, verb: str = "read"):
        super().__init__(f"access_denied: your role cannot {verb} '{domain}' data")
        self.domain, self.verb = domain, verb


def can_read(user: m.User, domain: str) -> bool:
    return domain in ROLE_READ.get(user.role, set())


def can_approve(user: m.User, domain: str) -> bool:
    return domain in ROLE_APPROVE.get(user.role, set())


def require_read(user: m.User, domain: str) -> None:
    if not can_read(user, domain):
        raise AccessDenied(domain, "read")


def require_approve(user: m.User, domain: str) -> None:
    if not can_approve(user, domain):
        raise AccessDenied(domain, "approve")


def _sign(payload: str) -> str:
    return hmac.new(settings.secret_key.encode(), payload.encode(), hashlib.sha256).hexdigest()[:32]


def make_token(user_id: int) -> str:
    raw = base64.urlsafe_b64encode(str(user_id).encode()).decode().rstrip("=")
    return f"{raw}.{_sign(raw)}"


def decode_token(token: str) -> int | None:
    try:
        raw, sig = token.split(".", 1)
        if not hmac.compare_digest(sig, _sign(raw)):
            return None
        return int(base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)).decode())
    except Exception:
        return None


def current_user(authorization: str = Header(default=""), db: Session = Depends(get_db)) -> m.User:
    token = authorization.removeprefix("Bearer ").strip()
    uid = decode_token(token) if token else None
    user = db.get(m.User, uid) if uid else None
    if not user:
        raise HTTPException(status_code=401, detail="Not signed in")
    return user
