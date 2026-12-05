"""Relational schema (Blueprint §10). Works on SQLite locally and PostgreSQL / Cloud SQL in production.
Every business table carries org_id so every query can be organisation-scoped."""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Organisation(Base):
    __tablename__ = "organisations"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata")
    gst_number: Mapped[str] = mapped_column(String(20))
    industry_type: Mapped[str] = mapped_column(String(100))
    city: Mapped[str] = mapped_column(String(100), default="")
    ca_name: Mapped[str] = mapped_column(String(120), default="")
    ca_email: Mapped[str] = mapped_column(String(200), default="")
    ca_phone: Mapped[str] = mapped_column(String(20), default="")
    owner_email: Mapped[str] = mapped_column(String(200), default="")
    sales_team_email: Mapped[str] = mapped_column(String(200), default="")
    sales_team_phone: Mapped[str] = mapped_column(String(20), default="")


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organisations.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str] = mapped_column(String(20), default="")
    role: Mapped[str] = mapped_column(String(30))  # owner|finance|warehouse|operations|procurement|viewer
    title: Mapped[str] = mapped_column(String(120), default="")
    preferred_lang: Mapped[str] = mapped_column(String(5), default="en")


class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organisations.id"), index=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    city: Mapped[str] = mapped_column(String(100))
    contact_person: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(20))
    email: Mapped[str] = mapped_column(String(200))
    credit_limit: Mapped[float] = mapped_column(Float)
    credit_days: Mapped[int] = mapped_column(Integer)
    last_order_date: Mapped[date] = mapped_column(Date)
    preferred_channel: Mapped[str] = mapped_column(String(20), default="whatsapp")
    segment: Mapped[str] = mapped_column(String(40), default="Dealer")


class ARLedger(Base):
    __tablename__ = "ar_ledger"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organisations.id"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), index=True)
    invoice_no: Mapped[str] = mapped_column(String(40))
    invoice_date: Mapped[date] = mapped_column(Date)
    due_date: Mapped[date] = mapped_column(Date, index=True)
    amount: Mapped[float] = mapped_column(Float)
    paid_amount: Mapped[float] = mapped_column(Float, default=0)
    status: Mapped[str] = mapped_column(String(20), default="open")  # open|partial|paid
    last_reminder_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class ComplianceItem(Base):
    __tablename__ = "compliance_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organisations.id"), index=True)
    type: Mapped[str] = mapped_column(String(30))  # GST|TDS|PF/ESIC|ADVANCE_TAX|ROC|EWAY|INSURANCE|BANK|PT
    title: Mapped[str] = mapped_column(String(200))
    period: Mapped[str] = mapped_column(String(40), default="")
    due_date: Mapped[date] = mapped_column(Date, index=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending|filed|reminder_sent
    assigned_to: Mapped[str] = mapped_column(String(120), default="")
    penalty_note: Mapped[str] = mapped_column(String(300), default="")
    reference: Mapped[str] = mapped_column(String(80), default="")
    reminder_sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class InventoryItem(Base):
    __tablename__ = "inventory_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organisations.id"), index=True)
    sku_code: Mapped[str] = mapped_column(String(40), index=True)
    name: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(60))
    warehouse: Mapped[str] = mapped_column(String(60))
    qty: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(10), default="pcs")
    unit_cost: Mapped[float] = mapped_column(Float)
    last_movement_date: Mapped[date] = mapped_column(Date)
    reorder_level: Mapped[float] = mapped_column(Float)
    monthly_sales_avg: Mapped[float] = mapped_column(Float, default=0)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    batch_no: Mapped[str] = mapped_column(String(40), default="")
    is_consignment: Mapped[bool] = mapped_column(Boolean, default=False)
    consignment_party: Mapped[str] = mapped_column(String(200), default="")
    flagged_for_clearance: Mapped[bool] = mapped_column(Boolean, default=False)


class Vendor(Base):
    __tablename__ = "vendors"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organisations.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    contact_person: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(20))
    email: Mapped[str] = mapped_column(String(200))
    payment_terms_days: Mapped[int] = mapped_column(Integer)
    is_msme: Mapped[bool] = mapped_column(Boolean, default=False)
    quality_rejection_rate: Mapped[float] = mapped_column(Float, default=0)
    single_source: Mapped[bool] = mapped_column(Boolean, default=False)
    category: Mapped[str] = mapped_column(String(60), default="")


class VendorPO(Base):
    __tablename__ = "vendor_pos"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organisations.id"), index=True)
    po_no: Mapped[str] = mapped_column(String(40))
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id"), index=True)
    item: Mapped[str] = mapped_column(String(200))
    qty: Mapped[float] = mapped_column(Float)
    value: Mapped[float] = mapped_column(Float)
    po_date: Mapped[date] = mapped_column(Date)
    expected_delivery: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20))  # open|partial|delivered
    contract_expiry: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_nudge_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class VendorBill(Base):
    __tablename__ = "vendor_bills"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organisations.id"), index=True)
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id"), index=True)
    bill_no: Mapped[str] = mapped_column(String(40))
    bill_date: Mapped[date] = mapped_column(Date)
    amount: Mapped[float] = mapped_column(Float)
    paid: Mapped[bool] = mapped_column(Boolean, default=False)


class MaintenanceItem(Base):
    __tablename__ = "maintenance_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organisations.id"), index=True)
    asset_name: Mapped[str] = mapped_column(String(200))
    type: Mapped[str] = mapped_column(String(30))  # machine|vehicle|license|labour_contract|audit|utility
    category: Mapped[str] = mapped_column(String(80))  # Preventive maintenance, PUC, Fitness, ...
    reg_no: Mapped[str] = mapped_column(String(40), default="")
    next_due: Mapped[date | None] = mapped_column(Date, nullable=True)
    doc_expiry: Mapped[date | None] = mapped_column(Date, nullable=True)
    responsible: Mapped[str] = mapped_column(String(120), default="")
    notes: Mapped[str] = mapped_column(String(300), default="")
    status: Mapped[str] = mapped_column(String(20), default="open")  # open|scheduled|done


class Approval(Base):
    __tablename__ = "approvals"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organisations.id"), index=True)
    requested_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    domain: Mapped[str] = mapped_column(String(20))  # compliance|ar|inventory|vendor|ops|reports
    action_type: Mapped[str] = mapped_column(String(50))
    title: Mapped[str] = mapped_column(String(300))
    payload: Mapped[dict] = mapped_column(JSON)
    dedupe_key: Mapped[str] = mapped_column(String(200), index=True, default="")
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending|executed|partial|failed|rejected
    approved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organisations.id"), index=True)
    approval_id: Mapped[int | None] = mapped_column(ForeignKey("approvals.id"), nullable=True)
    recipient_name: Mapped[str] = mapped_column(String(200))
    recipient: Mapped[str] = mapped_column(String(200))
    channel: Mapped[str] = mapped_column(String(20))  # whatsapp|email|in_app
    subject: Mapped[str] = mapped_column(String(300), default="")
    message: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20))  # queued|sent|failed|unknown
    provider: Mapped[str] = mapped_column(String(40))
    provider_id: Mapped[str] = mapped_column(String(120), default="")
    error: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organisations.id"), index=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    actor_name: Mapped[str] = mapped_column(String(120), default="system")
    action: Mapped[str] = mapped_column(String(80))
    entity_type: Mapped[str] = mapped_column(String(50), default="")
    entity_id: Mapped[str] = mapped_column(String(80), default="")
    result: Mapped[str] = mapped_column(String(30), default="ok")
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, index=True)


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"
    key: Mapped[str] = mapped_column(String(120), primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organisations.id"))
    operation: Mapped[str] = mapped_column(String(80))
    response_reference: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime)


class Task(Base):
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organisations.id"), index=True)
    title: Mapped[str] = mapped_column(String(300))
    domain: Mapped[str] = mapped_column(String(20), default="general")
    assignee: Mapped[str] = mapped_column(String(120), default="")
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="open")  # open|in_progress|done
    source: Mapped[str] = mapped_column(String(60), default="manual")
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime)


class Report(Base):
    __tablename__ = "reports"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organisations.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    report_date: Mapped[date] = mapped_column(Date)
    content: Mapped[dict] = mapped_column(JSON)
    storage_path: Mapped[str] = mapped_column(String(400), default="")
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime)
