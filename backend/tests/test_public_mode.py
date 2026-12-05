"""Safeguards for the free public link (PUBLIC_DEMO=true)."""
import pytest

from app import public
from app.config import settings


@pytest.fixture
def public_mode(monkeypatch):
    monkeypatch.setattr(settings, "public_demo", True)
    monkeypatch.setattr(settings, "rate_limit_per_min", 3)
    public._HITS.clear()
    yield
    public._HITS.clear()


def test_public_flag_exposed(client, owner, public_mode):
    assert client.get("/api/health").json()["public_demo"] is True
    assert client.get("/api/me", headers=owner).json()["public_demo"] is True


def test_assistant_rate_limited_per_visitor(client, owner, public_mode):
    a = {**owner, "X-Forwarded-For": "203.0.113.7"}
    b = {**owner, "X-Forwarded-For": "198.51.100.9"}
    codes = [client.post("/api/chat", json={"message": "briefing"}, headers=a).status_code for _ in range(4)]
    assert codes[:3] == [200, 200, 200] and codes[3] == 429
    r = client.post("/api/chat", json={"message": "briefing"}, headers=a)
    assert r.status_code == 429 and int(r.headers["Retry-After"]) > 0
    # another visitor is not affected
    assert client.post("/api/chat", json={"message": "briefing"}, headers=b).status_code == 200


def test_reads_not_rate_limited(client, owner, public_mode):
    for _ in range(10):
        assert client.get("/api/ar/aging", headers=owner).status_code == 200


def test_no_limits_when_not_public(client, owner):
    assert settings.public_demo is False
    for _ in range(25):
        assert client.post("/api/chat", json={"message": "briefing"}, headers=owner).status_code == 200


def test_gemini_daily_budget(monkeypatch):
    monkeypatch.setattr(settings, "public_demo", True)
    monkeypatch.setattr(settings, "gemini_daily_limit", 2)
    public._GEMINI.update(day="", count=0)
    assert [public.gemini_allowed() for _ in range(3)] == [True, True, False]
    public._GEMINI.update(day="", count=0)


def test_security_headers(client):
    r = client.get("/api/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
