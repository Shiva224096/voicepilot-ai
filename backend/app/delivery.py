"""Outbound message delivery (Gmail / WhatsApp).

DELIVERY_MODE=simulated (default): an in-app notification simulator — clearly labelled SIMULATED in
the UI (Blueprint §16: "Use in-app notification simulator for demo; label clearly as simulated").
It still validates addresses, so an invalid phone number produces an honest FAILED status.

DELIVERY_MODE=live: real Gmail SMTP (app password) and WhatsApp Cloud API. For safety every message
is redirected to LIVE_TEST_EMAIL / LIVE_TEST_WHATSAPP so synthetic contacts are never messaged."""
from __future__ import annotations

import re
import smtplib
import uuid
from email.message import EmailMessage

import httpx
from sqlalchemy.orm import Session

from . import models as m
from .config import now, settings

PHONE_RE = re.compile(r"^\+91[6-9]\d{9}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate(channel: str, address: str) -> str | None:
    if channel == "whatsapp" and not PHONE_RE.match(address or ""):
        return f"invalid WhatsApp number '{address}'"
    if channel == "email" and not EMAIL_RE.match(address or ""):
        return f"invalid email address '{address}'"
    if channel not in ("whatsapp", "email", "in_app"):
        return f"unsupported channel '{channel}'"
    return None


def _send_live(channel: str, subject: str, message: str) -> tuple[str, str, str]:
    """Returns (status, provider_id, error)."""
    if channel == "email":
        if not (settings.smtp_user and settings.smtp_password and settings.live_test_email):
            return "failed", "", "live email not configured (SMTP_USER/SMTP_PASSWORD/LIVE_TEST_EMAIL)"
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = settings.smtp_user, settings.live_test_email, subject or "VoicePilot AI"
        msg.set_content(message)
        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as s:
                s.starttls()
                s.login(settings.smtp_user, settings.smtp_password)
                s.send_message(msg)
            return "sent", f"smtp-{uuid.uuid4().hex[:10]}", ""
        except Exception as e:
            return "failed", "", f"SMTP error: {e.__class__.__name__}"
    if channel == "whatsapp":
        if not (settings.whatsapp_token and settings.whatsapp_phone_number_id and settings.live_test_whatsapp):
            return "failed", "", "live WhatsApp not configured (WHATSAPP_TOKEN/WHATSAPP_PHONE_NUMBER_ID/LIVE_TEST_WHATSAPP)"
        try:
            r = httpx.post(f"https://graph.facebook.com/v21.0/{settings.whatsapp_phone_number_id}/messages",
                           headers={"Authorization": f"Bearer {settings.whatsapp_token}"}, timeout=15,
                           json={"messaging_product": "whatsapp", "to": settings.live_test_whatsapp.lstrip("+"),
                                 "type": "text", "text": {"body": message[:4000]}})
            if r.status_code < 300:
                mid = (r.json().get("messages") or [{}])[0].get("id", "")
                return ("sent" if mid else "unknown"), mid, ""
            return "failed", "", f"WhatsApp API HTTP {r.status_code}"
        except Exception as e:
            return "unknown", "", f"WhatsApp API error: {e.__class__.__name__}"
    return "failed", "", "unsupported channel"


def deliver(db: Session, org_id: int, approval_id: int | None, r: dict) -> m.Notification:
    channel, address = r.get("channel", "email"), r.get("address", "")
    err = _validate(channel, address)
    if err:
        status, provider, pid = "failed", "validation", ""
    elif settings.delivery_mode == "live":
        provider = "gmail-smtp" if channel == "email" else "whatsapp-cloud-api"
        status, pid, err = _send_live(channel, r.get("subject", ""), r.get("message", ""))
    else:
        provider = f"simulated-{channel}"
        status, pid, err = "sent", f"SIM-{uuid.uuid4().hex[:12].upper()}", ""
    n = m.Notification(org_id=org_id, approval_id=approval_id, recipient_name=r.get("name", ""), recipient=address,
                       channel=channel, subject=r.get("subject", ""), message=r.get("message", ""), status=status,
                       provider=provider, provider_id=pid, error=err or "", created_at=now().replace(tzinfo=None, microsecond=0))
    db.add(n)
    db.flush()
    return n
