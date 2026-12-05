"""End-of-day FinOps report (Workflow 5). Grounded only in logged action records + live data.
Saved to REPORTS_DIR (local stand-in for Google Cloud Storage; mount a GCS bucket via Cloud Run
volume mounts or swap `_store` for google-cloud-storage in production)."""
from __future__ import annotations

import json
from datetime import datetime, timedelta

from . import models as m
from .config import now, settings, today
from .fmt import d, inr


def _store(org_id: int, name: str, content: dict, text: str) -> str:
    folder = settings.reports_dir / f"org-{org_id}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.json").write_text(json.dumps(content, indent=2, default=str), encoding="utf-8")
    (folder / f"{name}.txt").write_text(text, encoding="utf-8")
    return str((folder / f"{name}.json").relative_to(settings.reports_dir.parent)).replace("\\", "/")


def build_eod_report(ctx) -> m.Report:
    from .tools import get_morning_briefing  # local import to avoid cycle
    db, user = ctx.db, ctx.user
    t = today()
    start = datetime.combine(t, datetime.min.time())
    events = db.query(m.AuditEvent).filter(m.AuditEvent.org_id == user.org_id, m.AuditEvent.created_at >= start).order_by(m.AuditEvent.id).all()
    approvals = db.query(m.Approval).filter(m.Approval.org_id == user.org_id, m.Approval.decided_at >= start).all()
    pending = db.query(m.Approval).filter(m.Approval.org_id == user.org_id, m.Approval.status == "pending").all()
    notes = db.query(m.Notification).filter(m.Notification.org_id == user.org_id, m.Notification.created_at >= start).all()
    flagged = db.query(m.AuditEvent).filter(m.AuditEvent.org_id == user.org_id, m.AuditEvent.created_at >= start,
                                            m.AuditEvent.action == "flag_for_clearance").count()
    tasks_tomorrow = db.query(m.Task).filter(m.Task.org_id == user.org_id, m.Task.status != "done",
                                             m.Task.due_date <= t + timedelta(days=1)).all()
    brief = get_morning_briefing(ctx)
    sent = [n for n in notes if n.status == "sent"]
    failed = [n for n in notes if n.status != "sent"]
    ar_amount = sum(float((a.payload or {}).get("total") or 0) for a in approvals
                    if a.action_type == "send_ar_followup" and a.status in ("executed", "partial"))
    by_action: dict[str, int] = {}
    for a in approvals:
        by_action[a.action_type] = by_action.get(a.action_type, 0) + 1
    summary = {
        "approvals_decided": len(approvals), "approvals_pending": len(pending), "by_action": by_action,
        "messages_sent": len(sent), "messages_failed": len(failed), "ar_amount_followed_up": ar_amount,
        "skus_flagged_for_clearance": flagged, "tasks_due_by_tomorrow": len(tasks_tomorrow),
        "audit_events_today": len(events),
    }
    headline = (f"{len(approvals)} workflow(s) actioned today, {len(sent)} message(s) delivered, {len(failed)} failed; "
                f"{inr(ar_amount)} of overdue receivables followed up; {len(pending)} approval(s) still pending.")
    lines = [f"END-OF-DAY FINOPS REPORT — {ctx.org.name}", f"Date: {d(t)} | Generated: {now().strftime('%d %b %Y %H:%M')} {settings.timezone}",
             f"Prepared for: {user.name} ({user.title})", "", "SUMMARY", headline, "", "ACTIONS COMPLETED"]
    lines += [f"• #{a.id} {a.title} → {a.status.upper()}" for a in approvals] or ["• none"]
    lines += ["", "DELIVERY LOG"] + ([f"• {n.channel} → {n.recipient_name} ({n.recipient}): {n.status.upper()}"
                                       + (f" – {n.error}" if n.error else "") for n in notes] or ["• none"])
    lines += ["", "PENDING APPROVALS"] + ([f"• #{a.id} {a.title}" for a in pending] or ["• none"])
    lines += ["", "TOMORROW'S FOLLOW-UPS"] + ([f"• {tk.title} – {tk.assignee} (due {d(tk.due_date)})" for tk in tasks_tomorrow] or ["• none"])
    lines += ["", "OPEN PRIORITIES (live data)"] + [f"• {p['text']}" for p in brief["priorities"]]
    text = "\n".join(lines)
    content = {"headline": headline, "summary": summary, "text": text, "priorities": brief["priorities"],
               "actions": [{"id": a.id, "title": a.title, "status": a.status} for a in approvals],
               "deliveries": [{"recipient": n.recipient_name, "channel": n.channel, "status": n.status, "error": n.error} for n in notes],
               "pending": [{"id": a.id, "title": a.title} for a in pending],
               "period": {"from": start.isoformat(), "to": now().isoformat(timespec="seconds"), "timezone": settings.timezone}}
    name = f"eod-{t.isoformat()}-{now().strftime('%H%M%S')}"
    path = _store(user.org_id, name, content, text)
    rep = m.Report(org_id=user.org_id, title=f"End-of-day FinOps report – {d(t)}", report_date=t, content=content,
                   storage_path=path, created_by=user.id, created_at=now().replace(tzinfo=None, microsecond=0))
    db.add(rep)
    db.flush()
    from .approvals import audit
    audit(db, user.org_id, user, "report_generated", "report", rep.id, "ok", {"path": path})
    db.commit()
    return rep
