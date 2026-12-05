"""FastAPI gateway: auth, validation, RBAC, organisation-scoped endpoints, and the built React PWA."""
from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import timedelta

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from . import agent
from . import approvals as ap
from . import public as pub
from . import models as m
from . import tools as tl
from .config import settings, today
from .db import SessionLocal, get_db
from .security import ROLE_APPROVE, ROLE_READ, AccessDenied, current_user, make_token, require_read
from .seed import ensure_seeded, reseed


@asynccontextmanager
async def lifespan(app: FastAPI):
    db = SessionLocal()
    try:
        if settings.auto_seed:
            ensure_seeded(db)
        else:
            from .db import Base, engine
            Base.metadata.create_all(engine)
    finally:
        db.close()
    pub.start_reset_scheduler()
    yield


app = FastAPI(title="VoicePilot AI", version="1.1.0", lifespan=lifespan,
              description="Voice-first AI operations manager for Indian manufacturing & trading SMEs")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"])
app.middleware("http")(pub.rate_limit_middleware)


@app.exception_handler(AccessDenied)
async def _denied(_: Request, exc: AccessDenied):
    return JSONResponse(status_code=403, content={"detail": str(exc), "code": "access_denied"})


@app.exception_handler(ap.ApprovalError)
async def _appr_err(_: Request, exc: ap.ApprovalError):
    return JSONResponse(status_code=exc.http, content={"detail": str(exc), "code": exc.code})


def ctx_of(db: Session, user: m.User, lang: str = "en") -> tl.Ctx:
    return tl.Ctx(db=db, user=user, lang=lang)


# ------------------------------------------------------------------------------------------ meta & auth
@app.get("/api/health")
def health():
    return {"ok": True, "engine": f"gemini:{settings.gemini_model}" if settings.gemini_api_key else "rules (offline demo mode)",
            "delivery_mode": settings.delivery_mode, "today": today().isoformat(), "timezone": settings.timezone,
            **pub.info(), **({"gemini": pub.gemini_usage()} if settings.public_demo else {})}


@app.get("/api/auth/users")
def demo_users(db: Session = Depends(get_db)):
    """Demo persona picker (prototype only — replace with Firebase Authentication)."""
    out = []
    for u, o in db.query(m.User, m.Organisation).join(m.Organisation, m.Organisation.id == m.User.org_id).order_by(m.User.id).all():
        out.append({"id": u.id, "name": u.name, "title": u.title, "role": u.role, "org": o.name})
    return out


class LoginIn(BaseModel):
    user_id: int


@app.post("/api/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.get(m.User, body.user_id)
    if not u:
        raise HTTPException(404, "Unknown user")
    ap.audit(db, u.org_id, u, "login", "user", u.id)
    db.commit()
    return {"token": make_token(u.id)}


@app.get("/api/me")
def me(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    org = db.get(m.Organisation, user.org_id)
    return {"id": user.id, "name": user.name, "title": user.title, "role": user.role, "preferred_lang": user.preferred_lang,
            "org": {"id": org.id, "name": org.name, "gst_number": org.gst_number, "city": org.city, "timezone": org.timezone},
            "can_read": sorted(ROLE_READ.get(user.role, [])), "can_approve": sorted(ROLE_APPROVE.get(user.role, [])),
            "engine": "gemini" if settings.gemini_api_key else "rules", "delivery_mode": settings.delivery_mode,
            "today": today().isoformat(), **pub.info()}


# ------------------------------------------------------------------------------------------ assistant
class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    lang: str = "auto"
    session_id: str = "default"


@app.post("/api/chat")
def chat(body: ChatIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return agent.answer(db, user, body.message, body.lang, body.session_id[:64])


@app.post("/api/voice/transcribe")
async def transcribe(audio: UploadFile = File(...), lang: str = Form("en"), user: m.User = Depends(current_user)):
    if not settings.gemini_api_key:
        raise HTTPException(503, "Server transcription needs GEMINI_API_KEY. Use your browser's voice input or type instead.")
    if not pub.gemini_allowed():
        raise HTTPException(503, "Today's free voice-transcription budget is used up. Please type your question instead.")
    data = await audio.read()
    if len(data) > 8_000_000:
        raise HTTPException(413, "Audio too long")
    try:
        return {"text": agent.transcribe_audio(data, audio.content_type or "audio/webm", lang)}
    except Exception as e:
        raise HTTPException(502, f"Transcription failed: {e.__class__.__name__}")


@app.get("/api/tools")
def list_tools(user: m.User = Depends(current_user)):
    return [{"name": s.name, "agent": tl.AGENTS[s.agent], "domain": s.domain, "kind": s.kind, "description": s.description}
            for s in tl.TOOLS.values()]


# ------------------------------------------------------------------------------------------ dashboard
@app.get("/api/dashboard")
def dashboard(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    ctx = ctx_of(db, user)
    brief = tl.get_morning_briefing(ctx)
    out: dict = {"briefing": brief, "kpis": [], "ar_aging": None, "inventory_heatmap": None, "calendar": []}
    from .security import can_read
    s = brief["sections"]
    if "receivables" in s:
        aging = tl.get_ar_aging_summary(ctx)
        out["ar_aging"] = [{"bucket": k, "amount": v} for k, v in aging["buckets"].items()]
        out["kpis"] += [
            {"key": "ar_total", "label": "Receivables outstanding", "value": aging["total_outstanding"], "format": "inr", "domain": "ar"},
            {"key": "ar_60", "label": "Overdue > 60 days", "value": s["receivables"]["over_60"]["amount"], "format": "inr",
             "sub": f"{s['receivables']['over_60']['customers']} customers", "domain": "ar", "tone": "bad"},
        ]
    if "compliance" in s:
        out["kpis"].append({"key": "comp_7", "label": "Compliance due in 7 days", "value": s["compliance"]["due_7_days"],
                            "sub": f"{s['compliance']['overdue']} overdue", "domain": "compliance",
                            "tone": "bad" if s["compliance"]["overdue"] else "warn"})
        out["calendar"] = tl.get_compliance_deadlines(ctx, days=30)["items"]
    if "inventory" in s:
        out["kpis"] += [
            {"key": "inv_60", "label": "Stock idle > 60 days", "value": s["inventory"]["aging_60_value"], "format": "inr",
             "sub": f"{s['inventory']['aging_60_skus']} SKUs", "domain": "inventory", "tone": "warn"},
            {"key": "reorder", "label": "Reorder breaches", "value": s["inventory"]["reorder_breaches"], "domain": "inventory"},
        ]
        out["inventory_heatmap"] = _heatmap(ctx)
    if "vendor" in s:
        out["kpis"].append({"key": "po_late", "label": "Delayed POs", "value": s["vendor"]["delayed_pos"],
                            "sub": f"{s['vendor']['msme_breaches']} MSME >45d bills", "domain": "vendor", "tone": "warn"})
    if "operations" in s:
        out["kpis"].append({"key": "ops", "label": "Maintenance due (7d)", "value": s["operations"]["maintenance_due_7"],
                            "sub": f"{s['operations']['vehicle_docs_15']} vehicle docs ≤15d", "domain": "ops"})
    out["pending_approvals"] = brief["pending_approvals"]
    out["can_read_audit"] = can_read(user, "audit")
    return out


def _heatmap(ctx: tl.Ctx):
    t = today()
    buckets = [("0-30", 0, 30), ("31-60", 31, 60), ("61-90", 61, 90), ("91-180", 91, 180), ("180+", 181, 100000)]
    grid: dict[str, dict[str, float]] = {}
    for i in ctx.db.query(m.InventoryItem).filter(m.InventoryItem.org_id == ctx.org_id).all():
        age = (t - i.last_movement_date).days
        b = next(name for name, lo, hi in buckets if lo <= age <= hi)
        grid.setdefault(i.warehouse, {n: 0.0 for n, _, _ in buckets})[b] += i.qty * i.unit_cost
    return {"buckets": [b[0] for b in buckets], "rows": [{"warehouse": k, "values": v} for k, v in sorted(grid.items())]}


# ------------------------------------------------------------------------------------------ domain data
def _read(user, db, name, args):
    res = tl.run_tool(ctx_of(db, user), name, args)
    if isinstance(res, dict) and res.get("error") == "access_denied":
        raise HTTPException(403, res["message"])
    return res


@app.get("/api/compliance")
def compliance(days: int = 30, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_compliance_deadlines", {"days": days})


@app.get("/api/compliance/gst")
def gst(days: int = 60, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_gst_calendar", {"days": days})


@app.get("/api/ar/overdue")
def ar_overdue(min_days: int = 30, customer: str | None = None, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_overdue_ar", {"min_days": min_days, "customer": customer} if customer else {"min_days": min_days})


@app.get("/api/ar/aging")
def ar_aging(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_ar_aging_summary", {})


@app.get("/api/ar/credit")
def ar_credit(min_pct: int = 80, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_credit_utilisation", {"min_pct": min_pct})


@app.get("/api/ar/customer")
def ar_customer(name: str, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_customer_aging", {"customer": name})


@app.get("/api/inventory/aging")
def inv_aging(min_days: int = 60, warehouse: str | None = None, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_aging_inventory", {"min_days": min_days, **({"warehouse": warehouse} if warehouse else {})})


@app.get("/api/inventory/reorder")
def inv_reorder(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_reorder_alerts", {})


@app.get("/api/inventory/expiry")
def inv_expiry(days: int = 30, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_expiry_items", {"days": days})


@app.get("/api/inventory/consignment")
def inv_consign(min_days: int = 45, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_consignment_aging", {"min_days": min_days})


@app.get("/api/vendors/open-pos")
def ven_pos(overdue_only: bool = True, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_open_pos", {"overdue_only": overdue_only})


@app.get("/api/vendors/payment-breach")
def ven_breach(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_vendor_payment_breach", {})


@app.get("/api/vendors/contracts")
def ven_contracts(days: int = 60, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_contract_expiry", {"days": days})


@app.get("/api/ops/maintenance")
def ops_maint(days: int = 30, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_maintenance_due", {"days": days})


@app.get("/api/ops/vehicles")
def ops_veh(days: int = 60, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_vehicle_docs_expiry", {"days": days})


@app.get("/api/ops/licenses")
def ops_lic(days: int = 90, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return _read(user, db, "get_license_renewals", {"days": days})


@app.get("/api/sop")
def sop(q: str = "", user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    if not q.strip():
        return {"query": "", "count": len(tl.SOPS), "items": tl.SOPS}
    return tl.search_sop(ctx_of(db, user), q)


# ------------------------------------------------------------------------------------------ actions (prepare)
class PrepareIn(BaseModel):
    tool: str
    args: dict = {}
    lang: str = "en"


@app.post("/api/actions/prepare")
def prepare(body: PrepareIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    """Button-driven equivalent of a voice command: only prepare_* tools are allowed here."""
    spec = tl.TOOLS.get(body.tool)
    if not spec or spec.kind != "prepare":
        raise HTTPException(400, "Only prepare_* tools can be called from this endpoint")
    res = tl.run_tool(ctx_of(db, user, body.lang), body.tool, body.args)
    if res.get("error") == "access_denied":
        raise HTTPException(403, res["message"])
    return res


# ------------------------------------------------------------------------------------------ approvals
@app.get("/api/approvals")
def list_approvals(status: str = "pending", user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    q = db.query(m.Approval).filter(m.Approval.org_id == user.org_id)
    if status != "all":
        q = q.filter(m.Approval.status == status) if status != "decided" else q.filter(m.Approval.status != "pending")
    items = [ap.serialize(a, db) for a in q.order_by(m.Approval.id.desc()).limit(100).all()]
    from .security import can_approve
    for i in items:
        i["can_approve"] = can_approve(user, i["domain"])
    return items


class ApproveIn(BaseModel):
    idempotency_key: str = Field(min_length=8, max_length=120)
    edits: dict[str, str] = {}
    exclude: list[int] = []


@app.post("/api/approvals/{approval_id}/approve")
def approve(approval_id: int, body: ApproveIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return ap.approve_and_execute(db, user, approval_id, body.idempotency_key, body.edits, body.exclude)


class RejectIn(BaseModel):
    reason: str = ""


@app.post("/api/approvals/{approval_id}/reject")
def reject(approval_id: int, body: RejectIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return ap.serialize(ap.reject(db, user, approval_id, body.reason), db)


# ------------------------------------------------------------------------------------------ history, tasks, reports
@app.get("/api/audit")
def audit_events(limit: int = 100, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    require_read(user, "audit")
    ev = db.query(m.AuditEvent).filter(m.AuditEvent.org_id == user.org_id).order_by(m.AuditEvent.id.desc()).limit(min(limit, 500)).all()
    return [{"id": e.id, "created_at": e.created_at.isoformat(), "actor": e.actor_name, "action": e.action,
             "entity_type": e.entity_type, "entity_id": e.entity_id, "result": e.result, "details": e.details} for e in ev]


@app.get("/api/notifications")
def notifications(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    ns = db.query(m.Notification).filter(m.Notification.org_id == user.org_id).order_by(m.Notification.id.desc()).limit(100).all()
    return [{"id": n.id, "approval_id": n.approval_id, "recipient_name": n.recipient_name, "recipient": n.recipient,
             "channel": n.channel, "subject": n.subject, "message": n.message, "status": n.status, "provider": n.provider,
             "provider_id": n.provider_id, "error": n.error, "created_at": n.created_at.isoformat()} for n in ns]


@app.get("/api/tasks")
def tasks(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    ts = db.query(m.Task).filter(m.Task.org_id == user.org_id).order_by(m.Task.status, m.Task.due_date).all()
    return [{"id": t.id, "title": t.title, "domain": t.domain, "assignee": t.assignee, "status": t.status, "source": t.source,
             "due_date": t.due_date.isoformat() if t.due_date else None} for t in ts]


class TaskStatusIn(BaseModel):
    status: str = Field(pattern="^(open|in_progress|done)$")


@app.patch("/api/tasks/{task_id}")
def update_task(task_id: int, body: TaskStatusIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role == "viewer":
        raise HTTPException(403, "Read-only role")
    t = db.query(m.Task).filter(m.Task.id == task_id, m.Task.org_id == user.org_id).first()
    if not t:
        raise HTTPException(404, "Task not found")
    t.status = body.status
    ap.audit(db, user.org_id, user, "update_task_status", "task", t.id, "ok", {"status": body.status})
    db.commit()
    db.refresh(t)
    return {"id": t.id, "status": t.status}


@app.post("/api/reports/eod")
def make_report(email_to_owner: bool = False, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return tl.run_tool(ctx_of(db, user), "generate_eod_report", {"email_to_owner": email_to_owner})


@app.get("/api/reports")
def list_reports(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    rs = db.query(m.Report).filter(m.Report.org_id == user.org_id).order_by(m.Report.id.desc()).limit(30).all()
    return [{"id": r.id, "title": r.title, "report_date": r.report_date.isoformat(), "created_at": r.created_at.isoformat(),
             "headline": r.content.get("headline"), "storage_path": r.storage_path} for r in rs]


@app.get("/api/reports/{report_id}")
def get_report(report_id: int, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    r = db.query(m.Report).filter(m.Report.id == report_id, m.Report.org_id == user.org_id).first()
    if not r:
        raise HTTPException(404, "Report not found")
    return {"id": r.id, "title": r.title, "content": r.content, "storage_path": r.storage_path, "created_at": r.created_at.isoformat()}


@app.post("/api/admin/reset-demo")
def reset_demo(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "owner":
        raise HTTPException(403, "Only the owner can reset demo data")
    reseed(db)
    agent.clear_sessions()
    return {"ok": True, "message": "Synthetic demo data regenerated for today's date."}


# ------------------------------------------------------------------------------------------ frontend (PWA)
dist = settings.frontend_dist
if dist.exists():
    if (dist / "assets").exists():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404)
        f = (dist / path).resolve()
        if path and f.is_file() and dist.resolve() in f.parents:
            headers = {"Cache-Control": "no-cache"} if path in ("sw.js", "manifest.webmanifest") else None
            return FileResponse(f, headers=headers)
        return FileResponse(dist / "index.html", headers={"Cache-Control": "no-cache"})
