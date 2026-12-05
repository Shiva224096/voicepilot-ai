"""Approval → Execute → Verify → Audit pipeline (Blueprint §4, §11).

Rules enforced here (server-side, cannot be bypassed by the model):
  * Nothing external is sent unless the Approval is approved by a user whose role may approve that domain.
  * Idempotency keys: replaying the same key returns the original result, never a second send.
  * An approval can only be executed once (status machine pending → executed|partial|failed|rejected).
  * Read-after-write: every state change is re-read from the DB before being reported as done.
  * Delivery failures are recorded and reported as failures, never as success.
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy.orm import Session

from . import models as m
from .config import now
from .delivery import deliver
from .security import require_approve


class ApprovalError(Exception):
    def __init__(self, code: str, message: str, http: int = 400):
        super().__init__(message)
        self.code, self.http = code, http


def _ts() -> datetime:
    return now().replace(tzinfo=None, microsecond=0)


def audit(db: Session, org_id: int, actor: m.User | None, action: str, entity_type: str = "", entity_id: str = "",
          result: str = "ok", details: dict | None = None) -> m.AuditEvent:
    ev = m.AuditEvent(org_id=org_id, actor_id=actor.id if actor else None, actor_name=actor.name if actor else "system",
                      action=action, entity_type=entity_type, entity_id=str(entity_id), result=result,
                      details=details or {}, created_at=_ts())
    db.add(ev)
    return ev


def create_approval(db: Session, user: m.User, domain: str, action_type: str, title: str, payload: dict,
                    dedupe_ids: list[str]) -> tuple[m.Approval, bool]:
    """Returns (approval, already_existed). Duplicate prepare commands reuse the pending approval."""
    key = f"{action_type}:{','.join(sorted(dedupe_ids))}"[:200]
    existing = db.query(m.Approval).filter(m.Approval.org_id == user.org_id, m.Approval.status == "pending",
                                           m.Approval.dedupe_key == key).first()
    if existing:
        return existing, True
    appr = m.Approval(org_id=user.org_id, requested_by=user.id, domain=domain, action_type=action_type, title=title,
                      payload=payload, dedupe_key=key, status="pending", created_at=_ts())
    db.add(appr)
    db.flush()
    audit(db, user.org_id, user, "approval_requested", "approval", appr.id, "pending",
          {"action_type": action_type, "title": title})
    db.commit()
    return appr, False


def serialize(a: m.Approval, db: Session | None = None) -> dict:
    req = db.get(m.User, a.requested_by) if db else None
    appr = db.get(m.User, a.approved_by) if (db and a.approved_by) else None
    return {"id": a.id, "domain": a.domain, "action_type": a.action_type, "title": a.title, "payload": a.payload,
            "status": a.status, "result": a.result, "created_at": a.created_at.isoformat(),
            "decided_at": a.decided_at.isoformat() if a.decided_at else None,
            "requested_by": req.name if req else a.requested_by, "approved_by": appr.name if appr else None}


def reject(db: Session, user: m.User, approval_id: int, reason: str = "") -> m.Approval:
    a = _load(db, user, approval_id)
    require_approve(user, a.domain)
    if a.status != "pending":
        raise ApprovalError("not_pending", f"Approval is already {a.status}", 409)
    a.status, a.approved_by, a.decided_at = "rejected", user.id, _ts()
    a.result = {"rejected_reason": reason}
    audit(db, user.org_id, user, "approval_rejected", "approval", a.id, "rejected", {"reason": reason})
    db.commit()
    return a


def _load(db: Session, user: m.User, approval_id: int) -> m.Approval:
    a = db.query(m.Approval).filter(m.Approval.id == approval_id, m.Approval.org_id == user.org_id).first()
    if not a:  # also hides other tenants' approvals
        raise ApprovalError("not_found", "Approval not found", 404)
    return a


def approve_and_execute(db: Session, user: m.User, approval_id: int, idempotency_key: str,
                        edits: dict[str, str] | None = None, exclude: list[int] | None = None) -> dict:
    if not idempotency_key or len(idempotency_key) < 8:
        raise ApprovalError("idempotency_key_required", "An idempotency key is required to execute an approval.")
    prior = db.get(m.IdempotencyKey, idempotency_key)
    if prior:
        if prior.org_id != user.org_id:
            raise ApprovalError("not_found", "Approval not found", 404)
        return {**prior.response_reference, "idempotent_replay": True}
    a = _load(db, user, approval_id)
    require_approve(user, a.domain)
    if a.status != "pending":
        raise ApprovalError("already_decided", f"This approval is already {a.status}; it will not run twice.", 409)

    payload = dict(a.payload)
    # Apply human edits to drafted messages (index → text) and exclusions
    if payload.get("recipients"):
        recips = []
        for idx, r in enumerate(payload["recipients"]):
            if exclude and idx in exclude:
                continue
            r = dict(r)
            if edits and str(idx) in edits and edits[str(idx)].strip():
                r["message"] = edits[str(idx)].strip()[:4000]
                r["edited"] = True
            recips.append(r)
        payload["recipients"] = recips
    if payload.get("skus") and exclude:
        payload["skus"] = [s for i, s in enumerate(payload["skus"]) if i not in exclude]

    a.status, a.approved_by, a.decided_at, a.payload = "executing", user.id, _ts(), payload
    audit(db, user.org_id, user, "approval_granted", "approval", a.id, "approved", {"action_type": a.action_type})
    db.commit()

    executor = EXECUTORS.get(a.action_type)
    try:
        outcomes = executor(db, user, a, payload) if executor else [{"ok": False, "error": "no executor"}]
    except Exception as e:  # tool failure → recoverable error, never claimed as success
        db.rollback()
        outcomes = [{"ok": False, "error": f"execution error: {e.__class__.__name__}"}]
    ok = sum(1 for o in outcomes if o.get("ok"))
    status = "executed" if ok == len(outcomes) and outcomes else "failed" if ok == 0 else "partial"
    a = db.get(m.Approval, approval_id)
    a.status = status
    a.result = {"status": status, "succeeded": ok, "failed": len(outcomes) - ok, "outcomes": outcomes,
                "verified_at": _ts().isoformat()}
    audit(db, user.org_id, user, f"executed:{a.action_type}", "approval", a.id, status,
          {"succeeded": ok, "failed": len(outcomes) - ok})
    response = {"approval_id": a.id, "status": status, "succeeded": ok, "failed": len(outcomes) - ok, "outcomes": outcomes}
    db.add(m.IdempotencyKey(key=idempotency_key, org_id=user.org_id, operation=f"approve:{a.id}",
                            response_reference=response, created_at=_ts()))
    db.commit()
    return response


# ------------------------------------------------------------------------------------------ executors
def _send_all(db: Session, user: m.User, a: m.Approval, payload: dict, after_send=None) -> list[dict]:
    outcomes = []
    for r in payload.get("recipients", []):
        n = deliver(db, user.org_id, a.id, r)
        # read-after-write: re-read the notification row to confirm persisted status
        db.flush()
        persisted = db.get(m.Notification, n.id)
        ok = persisted is not None and persisted.status == "sent"
        if ok and after_send:
            after_send(r)
        audit(db, user.org_id, user, "message_send", "notification", n.id, persisted.status if persisted else "unknown",
              {"recipient": r.get("name"), "channel": r.get("channel"), "amount": r.get("amount")})
        outcomes.append({"ok": ok, "recipient": r.get("name"), "channel": r.get("channel"), "address": n.recipient,
                         "status": persisted.status if persisted else "unknown", "provider": n.provider,
                         "provider_id": n.provider_id, "error": n.error or None, "notification_id": n.id})
    db.commit()
    return outcomes


def _exec_ar(db, user, a, payload):
    def mark(r):
        ts = _ts()
        for e in db.query(m.ARLedger).filter(m.ARLedger.org_id == user.org_id, m.ARLedger.customer_id == r["customer_id"],
                                             m.ARLedger.invoice_no.in_(r.get("invoices", []))).all():
            e.last_reminder_at = ts
    return _send_all(db, user, a, payload, mark)


def _exec_compliance(db, user, a, payload):
    def mark(r):
        c = db.query(m.ComplianceItem).filter(m.ComplianceItem.org_id == user.org_id,
                                              m.ComplianceItem.id == r.get("compliance_item_id")).first()
        if c:
            c.reminder_sent_at = _ts()
            if c.status == "pending":
                c.status = "reminder_sent"
    return _send_all(db, user, a, payload, mark)


def _exec_vendor(db, user, a, payload):
    def mark(r):
        for p in db.query(m.VendorPO).filter(m.VendorPO.org_id == user.org_id, m.VendorPO.id.in_(r.get("po_ids", []))).all():
            p.last_nudge_at = _ts()
    return _send_all(db, user, a, payload, mark)


def _exec_flag(db, user, a, payload):
    outcomes = []
    for s in payload.get("skus", []):
        it = db.query(m.InventoryItem).filter(m.InventoryItem.org_id == user.org_id, m.InventoryItem.id == s["id"]).first()
        if not it:
            outcomes.append({"ok": False, "sku": s.get("sku_code"), "error": "not found"})
            continue
        it.flagged_for_clearance = True
        db.flush()
        db.expire(it)
        verified = db.get(m.InventoryItem, s["id"]).flagged_for_clearance  # read-after-write
        audit(db, user.org_id, user, "flag_for_clearance", "inventory_item", it.sku_code, "ok" if verified else "failed")
        outcomes.append({"ok": bool(verified), "sku": it.sku_code, "name": it.name, "status": "flagged" if verified else "not persisted"})
    db.commit()
    return outcomes


def _exec_tasks(db, user, a, payload):
    outcomes = []
    for t in payload.get("tasks", []):
        task = m.Task(org_id=user.org_id, title=t["title"], domain=t.get("domain", a.domain), assignee=t.get("assignee", ""),
                      due_date=date.fromisoformat(t["due_date"]) if t.get("due_date") else None, status="open",
                      source=f"approval:{a.id}", created_by=user.id, created_at=_ts())
        db.add(task)
        db.flush()
        if t.get("maintenance_item_id"):
            mi = db.query(m.MaintenanceItem).filter(m.MaintenanceItem.org_id == user.org_id,
                                                    m.MaintenanceItem.id == t["maintenance_item_id"]).first()
            if mi:
                mi.status = "scheduled"
        verified = db.get(m.Task, task.id) is not None
        audit(db, user.org_id, user, "task_created", "task", task.id, "ok" if verified else "failed", {"title": t["title"]})
        outcomes.append({"ok": verified, "task_id": task.id, "title": t["title"], "assignee": task.assignee,
                         "due_date": t.get("due_date"), "status": "created" if verified else "not persisted"})
    db.commit()
    return outcomes


EXECUTORS = {
    "send_ar_followup": _exec_ar,
    "send_compliance_reminder": _exec_compliance,
    "send_vendor_nudge": _exec_vendor,
    "alert_sales_team": lambda db, u, a, p: _send_all(db, u, a, p),
    "send_fleet_alert": lambda db, u, a, p: _send_all(db, u, a, p),
    "share_report": lambda db, u, a, p: _send_all(db, u, a, p),
    "flag_for_clearance": _exec_flag,
    "create_maintenance_task": _exec_tasks,
    "create_task": _exec_tasks,
}
