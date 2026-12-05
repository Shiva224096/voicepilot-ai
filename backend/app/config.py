"""Runtime configuration. All secrets come from environment variables (or a local .env file),
never from source code or the browser bundle (Blueprint §11: Secrets exposure)."""
from __future__ import annotations

import os
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent  # backend/
load_dotenv(BASE_DIR / ".env")


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    app_name = "VoicePilot AI"
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{(BASE_DIR / 'voicepilot.db').as_posix()}")
    # Gemini — leave empty to run in offline "seeded demo mode" (rule-based intent router).
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    # Used to sign demo session tokens. Replace with Firebase Auth in production.
    secret_key: str = os.getenv("SECRET_KEY", "dev-only-change-me")
    timezone: str = os.getenv("APP_TIMEZONE", "Asia/Kolkata")
    # Optional fixed "today" for rehearsed demos, e.g. DEMO_TODAY=2026-11-26
    demo_today: str = os.getenv("DEMO_TODAY", "").strip()
    # Delivery: "simulated" (default, safe) or "live". Live mode redirects every message to the
    # LIVE_TEST_* recipients so synthetic contacts are never messaged.
    delivery_mode: str = os.getenv("DELIVERY_MODE", "simulated").strip().lower()
    live_test_email: str = os.getenv("LIVE_TEST_EMAIL", "").strip()
    live_test_whatsapp: str = os.getenv("LIVE_TEST_WHATSAPP", "").strip()
    smtp_host: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
    smtp_user: str = os.getenv("SMTP_USER", "")
    smtp_password: str = os.getenv("SMTP_PASSWORD", "")
    whatsapp_token: str = os.getenv("WHATSAPP_TOKEN", "")
    whatsapp_phone_number_id: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
    reports_dir: Path = Path(os.getenv("REPORTS_DIR", str(BASE_DIR / "reports")))
    frontend_dist: Path = Path(os.getenv("FRONTEND_DIST", str(BASE_DIR.parent / "frontend" / "dist")))
    auto_seed: bool = _bool("AUTO_SEED", True)
    cors_origins: list[str] = [o for o in os.getenv("CORS_ORIGINS", "*").split(",") if o]

    # ---- Public demo mode (free public hosting: Hugging Face Spaces / Render / Cloud Run) ----
    # Anyone with the link can use the app, so: delivery is forced to "simulated", requests are
    # rate-limited per visitor, Gemini calls have a daily budget (then the offline engine answers),
    # and the synthetic data resets itself on a schedule.
    public_demo: bool = _bool("PUBLIC_DEMO", False)
    rate_limit_per_min: int = int(os.getenv("RATE_LIMIT_PER_MIN", "20"))        # assistant/voice calls per visitor per minute
    write_limit_per_min: int = int(os.getenv("WRITE_LIMIT_PER_MIN", "60"))      # other POST/PATCH calls per visitor per minute
    gemini_daily_limit: int = int(os.getenv("GEMINI_DAILY_LIMIT", "300"))       # 0 = unlimited
    demo_reset_hours: float = float(os.getenv("DEMO_RESET_HOURS", "6" if public_demo else "0"))  # 0 = never


settings = Settings()
if settings.public_demo:
    # Never message real people from a public link, whatever the env says.
    settings.delivery_mode = "simulated"
    if settings.secret_key in ("", "dev-only-change-me", "change-me-to-a-long-random-string"):
        import secrets as _secrets
        settings.secret_key = _secrets.token_hex(32)
TZ = ZoneInfo(settings.timezone)


def now() -> datetime:
    return datetime.now(TZ)


def today() -> date:
    if settings.demo_today:
        return date.fromisoformat(settings.demo_today)
    return now().date()
