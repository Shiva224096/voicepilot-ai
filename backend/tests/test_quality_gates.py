"""Blueprint §14 quality gates + §6 acceptance criteria, run against the synthetic dataset."""
import uuid
from datetime import date

from sqlalchemy import func

from app import models as m
from app.config import today
from app.db import SessionLocal
from tests.conftest import login


def chat(client, h, text, lang="en"):
    r = client.post("/api/chat", json={"message": text, "lang": lang}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def key():
    return "test-" + uuid.uuid4().hex


# ---------------------------------------------------------------- dataset volumes (§10)
def test_synthetic_dataset_volumes():
    db = SessionLocal()
    org = db.query(m.Organisation).filter(m.Organisation.name.like("Shree Ganesh%")).one()
    assert db.query(m.Customer).filter_by(org_id=org.id).count() == 100
    assert db.query(m.ARLedger).filter_by(org_id=org.id).count() == 500
    assert db.query(m.InventoryItem).filter_by(org_id=org.id).count() == 300
    assert 40 <= db.query(m.ComplianceItem).filter_by(org_id=org.id).count() <= 60
    db.close()


# ---------------------------------------------------------------- WF1 briefing grounded
def test_morning_briefing_counts_match_database(client, owner):
    out = chat(client, owner, "VoicePilot, give me today's operations briefing.")
    card = next(c for c in out["cards"] if c["kind"] == "briefing")
    sec = card["data"]["sections"]
    db = SessionLocal()
    t = today()
    expected = db.query(m.ComplianceItem).join(m.Organisation).filter(
        m.Organisation.name.like("Shree Ganesh%"), m.ComplianceItem.status != "filed",
        m.ComplianceItem.due_date <= date.fromordinal(t.toordinal() + 7)).count()
    db.close()
    assert sec["compliance"]["due_7_days"] == expected
    assert card["data"]["as_of"] == t.isoformat() and card["data"]["timezone"] == "Asia/Kolkata"
    assert "(IST)" in out["reply"]


# ---------------------------------------------------------------- GST deadlines grounded
def test_gst_deadlines_come_from_calendar(client, owner):
    res = client.get("/api/compliance/gst?days=60", headers=owner).json()
    for it in res["items"]:
        day = date.fromisoformat(it["due_date"]).day
        if "GSTR-3B" in it["title"]:
            assert day == 20
        if "GSTR-1 " in it["title"]:
            assert day == 11


# ---------------------------------------------------------------- AR > 60 grounded
def test_ar_over_60_matches_ledger(client, owner):
    api = client.get("/api/ar/overdue?min_days=60", headers=owner).json()
    db = SessionLocal()
    t = today()
    rows = db.query(m.ARLedger).join(m.Organisation).filter(m.Organisation.name.like("Shree Ganesh%"),
                                                            m.ARLedger.status != "paid").all()
    expected = sum(r.amount - r.paid_amount for r in rows if (t - r.due_date).days > 60)
    db.close()
    assert abs(api["total_overdue"] - expected) < 1
    mehta = client.get("/api/ar/overdue?min_days=30&customer=Mehta %26 Sons", headers=owner).json()
    assert mehta["items"][0]["overdue_amount"] == 280000 and mehta["items"][0]["max_days_overdue"] == 45


# ---------------------------------------------------------------- prepare + approval gate
def test_prepare_reminder_shows_correct_recipient_and_amount(client, owner):
    out = chat(client, owner, "Send payment reminder to Mehta & Sons")
    assert out["approvals"], out
    a = out["approvals"][0]
    r = a["payload"]["recipients"][0]
    assert r["name"] == "Mehta & Sons" and r["amount"] == 280000 and r["days_overdue"] == 45
    assert a["status"] == "pending"
    assert "NOT" in out["reply"] or "Nothing has been sent" in out["reply"]
    # nothing was sent
    assert not [n for n in client.get("/api/notifications", headers=owner).json() if n["approval_id"] == a["id"]]


def test_send_without_approval_is_blocked(client, owner):
    # there is no send endpoint; executing requires an idempotency key + approver role
    out = chat(client, owner, "Find customers overdue beyond 60 days and prepare follow-up reminders.")
    aid = out["approvals"][0]["id"]
    viewer = login(client, "Neha Kapoor")
    r = client.post(f"/api/approvals/{aid}/approve", json={"idempotency_key": key()}, headers=viewer)
    assert r.status_code == 403
    r = client.post(f"/api/approvals/{aid}/approve", json={"idempotency_key": ""}, headers=owner)
    assert r.status_code == 422


def test_approved_followup_records_delivery_and_failure_honestly(client, owner):
    out = chat(client, owner, "Find customers overdue beyond 60 days and prepare follow-up reminders.")
    aid = out["approvals"][0]["id"]
    res = client.post(f"/api/approvals/{aid}/approve", json={"idempotency_key": key()}, headers=owner).json()
    assert res["status"] in ("executed", "partial")
    reddy = [o for o in res["outcomes"] if o["recipient"] == "Reddy Hydraulics"]
    assert reddy and reddy[0]["ok"] is False and reddy[0]["status"] == "failed"   # invalid number → not success
    assert res["failed"] >= 1 and res["status"] == "partial"
    audit = client.get("/api/audit", headers=owner).json()
    assert any(e["action"] == "executed:send_ar_followup" and e["entity_id"] == str(aid) for e in audit)


def test_duplicate_command_does_not_double_send(client, owner):
    out = chat(client, owner, "GST 3B is due in 3 days — send reminder to our CA.")
    aid = out["approvals"][0]["id"]
    again = chat(client, owner, "GST 3B is due in 3 days — send reminder to our CA.")
    assert again["approvals"][0]["id"] == aid                     # same pending approval reused
    k = key()
    r1 = client.post(f"/api/approvals/{aid}/approve", json={"idempotency_key": k}, headers=owner).json()
    r2 = client.post(f"/api/approvals/{aid}/approve", json={"idempotency_key": k}, headers=owner).json()
    assert r2.get("idempotent_replay") is True and r2["outcomes"] == r1["outcomes"]
    r3 = client.post(f"/api/approvals/{aid}/approve", json={"idempotency_key": key()}, headers=owner)
    assert r3.status_code == 409
    sent = [n for n in client.get("/api/notifications", headers=owner).json() if n["approval_id"] == aid]
    assert len(sent) == 1


def test_gst_deadline_is_grounded_not_users_claim(client, owner):
    out = chat(client, owner, "GSTR-1 is due in 2 days, send reminder to our CA")
    a = out["approvals"][0]
    assert date.fromisoformat(a["payload"]["item"]["due_date"]).day == 11


# ---------------------------------------------------------------- inventory
def test_aging_inventory_values_grounded_in_cost(client, owner):
    res = client.get("/api/inventory/aging?min_days=60", headers=owner).json()
    db = SessionLocal()
    for it in res["items"][:10]:
        row = db.get(m.InventoryItem, it["id"])
        assert abs(it["value"] - row.qty * row.unit_cost) < 0.01
        assert (today() - row.last_movement_date).days > 60
    db.close()


def test_flag_for_clearance_read_after_write(client, owner):
    out = chat(client, owner, "Flag stock older than 120 days for clearance sale")
    aid = out["approvals"][0]["id"]
    res = client.post(f"/api/approvals/{aid}/approve", json={"idempotency_key": key()}, headers=owner).json()
    assert res["status"] == "executed"
    db = SessionLocal()
    for o in res["outcomes"]:
        assert db.query(m.InventoryItem).filter_by(sku_code=o["sku"]).first().flagged_for_clearance
    db.close()


# ---------------------------------------------------------------- unknown customer / errors / RBAC / tenancy
def test_unknown_customer_asks_for_clarification(client, owner):
    out = chat(client, owner, "Send payment reminder to Zebra Plastics")
    assert not out["approvals"]
    assert "couldn't find" in out["reply"]


def test_unauthorised_query_is_denied(client):
    wh = login(client, "Rohit Patil")  # warehouse manager
    assert client.get("/api/ar/overdue", headers=wh).status_code == 403
    out = chat(client, wh, "customers overdue beyond 60 days")
    assert out["error"] == "access_denied" and not out["cards"]


def test_tenant_isolation(client):
    other = login(client, "Ramesh Nair")
    res = client.get("/api/ar/overdue?min_days=0", headers=other).json()
    names = {r["customer"] for r in res["items"]}
    assert names and all(n.startswith("Kerala Spice House") for n in names)
    assert client.get("/api/ar/overdue?min_days=0&customer=Mehta", headers=other).json().get("error") == "customer_not_found"
    # cannot touch org-1 approvals
    db = SessionLocal()
    a = db.query(m.Approval).join(m.Organisation).filter(m.Organisation.name.like("Shree%")).first()
    db.close()
    r = client.post(f"/api/approvals/{a.id}/approve", json={"idempotency_key": key()}, headers=other)
    assert r.status_code == 404


def test_hindi_command(client, owner):
    out = chat(client, owner, "60 दिन से ज़्यादा बकाया ग्राहक दिखाओ", lang="hi")
    assert any(c["tool"] == "get_overdue_ar" for c in out["cards"])
    assert "ग्राहक" in out["reply"]


# ---------------------------------------------------------------- WF5 report
def test_end_of_day_report_is_retrievable(client, owner):
    out = chat(client, owner, "Generate today's end-of-day FinOps report.")
    rep = next(c for c in out["cards"] if c["kind"] == "report")["data"]
    got = client.get(f"/api/reports/{rep['report_id']}", headers=owner).json()
    assert got["content"]["summary"]["approvals_decided"] >= 1
    assert got["content"]["period"]["timezone"] == "Asia/Kolkata"
