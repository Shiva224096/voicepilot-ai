"""Synthetic demo dataset (Blueprint §10 & §17 step 6): ~100 customers, 500 AR entries, 300 SKUs,
~50 compliance items, vendors/POs/bills, maintenance & licences — for two organisations so that
tenant isolation can be tested. All names, numbers, GSTINs, phones and emails are FICTIONAL.

Dates are generated relative to "today" (Asia/Kolkata) so the demo always looks current.
Statutory due dates follow the real Indian calendar rules (GSTR-1 11th, GSTR-3B 20th, TDS 7th,
PF/ESIC 15th, Advance Tax 15 Jun/Sep/Dec/Mar, AOC-4 30 Oct, MGT-7 29 Nov, ...)."""
from __future__ import annotations

import calendar
import random
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from . import models as m
from .config import now, today
from .db import Base, engine

WAREHOUSES = ["WH-A Bhiwandi", "WH-B Vasai", "WH-C Chakan (Pune)"]
CITIES = ["Mumbai", "Pune", "Nashik", "Ahmedabad", "Surat", "Vadodara", "Indore", "Rajkot", "Aurangabad",
          "Chennai", "Bengaluru", "Hyderabad", "Ludhiana", "Faridabad", "Coimbatore", "Nagpur", "Thane"]
SURNAMES = ["Mehta", "Agarwal", "Shah", "Patel", "Gupta", "Reddy", "Iyer", "Khanna", "Bansal", "Jain", "Desai",
            "Kulkarni", "Singh", "Chopra", "Malhotra", "Rao", "Nair", "Bhatia", "Sethi", "Goyal", "Parekh",
            "Thakkar", "Mittal", "Saxena", "Joshi", "Pillai", "Menon", "Ghosh", "Bose", "Sinha", "Chauhan",
            "Rathod", "Shetty", "Hegde", "Pawar", "Bhosale", "Kadam", "Trivedi", "Pandya", "Vora"]
SUFFIXES = ["& Sons", "Engineering Works", "Industries", "Traders", "Auto Components", "Fabricators",
            "Enterprises", "Hydraulics", "Tools Pvt Ltd", "Machinery", "Pumps & Valves", "Steel Corporation"]
FIRST = ["Rakesh", "Suresh", "Mahesh", "Kiran", "Deepak", "Amit", "Sanjay", "Pooja", "Meena", "Arjun", "Farhan",
         "Imran", "Kavita", "Harish", "Gaurav", "Nitin", "Sneha", "Ritu", "Manoj", "Ashok"]


def _phone(rng: random.Random) -> str:
    return "+9198" + "".join(str(rng.randint(0, 9)) for _ in range(8))


def _slug(name: str) -> str:
    return "".join(ch for ch in name.lower() if ch.isalnum())[:18]


def _round(x: float, step: int = 100) -> float:
    return float(int(round(x / step)) * step)


def _month_add(d: date, months: int) -> date:
    y, mth = d.year + (d.month - 1 + months) // 12, (d.month - 1 + months) % 12 + 1
    return date(y, mth, 1)


# --------------------------------------------------------------------------------------------
def reset_database() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def seed(db: Session) -> None:
    t = today()
    _seed_org1(db, t)
    _seed_org2(db, t)
    db.commit()


# --------------------------------------------------------------------------------------------
def _seed_org1(db: Session, t: date) -> None:
    rng = random.Random(42)
    org = m.Organisation(
        name="Shree Ganesh Precision Components Pvt. Ltd.", gst_number="27AAKCS4821M1Z6",
        industry_type="Precision engineering – manufacturing & trading", city="Bhiwandi, Maharashtra",
        ca_name="CA Rajesh Kulkarni (Kulkarni & Associates)", ca_email="ca.rajesh@kulkarni-associates.example",
        ca_phone="+919800000101", owner_email="anil.sharma@shreeganesh.example",
        sales_team_email="sales@shreeganesh.example", sales_team_phone="+919800000102")
    db.add(org)
    db.flush()
    users = [
        ("Anil Sharma", "owner", "Managing Director", "en"),
        ("Priya Iyer", "finance", "Finance Manager / CFO", "en"),
        ("Rohit Patil", "warehouse", "Warehouse & Inventory Manager", "hi"),
        ("Sunita Deshmukh", "operations", "Operations Manager", "hi"),
        ("Vikram Joshi", "procurement", "Procurement Manager", "en"),
        ("Neha Kapoor", "viewer", "Internal Auditor (read-only)", "en"),
    ]
    for name, role, title, lang in users:
        db.add(m.User(org_id=org.id, name=name, role=role, title=title, preferred_lang=lang,
                      email=f"{name.split()[0].lower()}@shreeganesh.example", phone=_phone(rng)))
    db.flush()

    # ---------------- Customers (100) ----------------
    names: list[str] = ["Mehta & Sons", "Bansal Auto Components", "Reddy Hydraulics", "Agarwal Steel Corporation",
                        "Khanna Engineering Works"]
    while len(names) < 100:
        n = f"{rng.choice(SURNAMES)} {rng.choice(SUFFIXES)}"
        if n not in names:
            names.append(n)
    customers: list[m.Customer] = []
    for i, n in enumerate(names):
        credit_days = rng.choice([30, 30, 45, 45, 60])
        c = m.Customer(
            org_id=org.id, name=n, city=rng.choice(CITIES),
            contact_person=f"{rng.choice(FIRST)} {n.split()[0]}", phone=_phone(rng),
            email=f"accounts@{_slug(n)}.example", credit_limit=_round(rng.choice([3, 5, 8, 10, 15, 20, 25]) * 100000, 1000),
            credit_days=credit_days, last_order_date=t - timedelta(days=rng.randint(2, 120)),
            preferred_channel=rng.choice(["whatsapp", "whatsapp", "whatsapp", "email"]),
            segment=rng.choice(["OEM", "Dealer", "Dealer", "Distributor", "Project"]))
        customers.append(c)
    # curated demo customers
    customers[0].credit_days, customers[0].credit_limit, customers[0].contact_person = 30, 500000, "Rakesh Mehta"
    customers[0].preferred_channel, customers[0].city = "whatsapp", "Mumbai"
    customers[1].credit_days, customers[1].credit_limit = 45, 400000
    customers[2].phone = "+91000"  # invalid number → demonstrates a FAILED delivery being reported honestly
    customers[2].preferred_channel = "whatsapp"
    customers[3].credit_limit = 300000
    customers[4].last_order_date = t - timedelta(days=84)  # dormant customer
    db.add_all(customers)
    db.flush()

    # ---------------- AR ledger (500) ----------------
    entries: list[m.ARLedger] = []
    inv_no = 2400
    # curated rows first
    curated = [
        (0, 280000, 45, 0), (1, 415000, 96, 0), (1, 126500, 71, 0), (2, 188000, 67, 0),
        (3, 236000, 52, 50000), (3, 174000, 18, 0), (4, 98500, 112, 0), (2, 64000, 33, 0),
    ]
    for ci, amt, days_overdue, paid in curated:
        c = customers[ci]
        due = t - timedelta(days=days_overdue)
        inv_no += 1
        entries.append(m.ARLedger(org_id=org.id, customer_id=c.id, invoice_no=f"SGP/26-27/{inv_no}",
                                  invoice_date=due - timedelta(days=c.credit_days), due_date=due, amount=amt,
                                  paid_amount=paid, status="partial" if paid else "open"))
    while len(entries) < 500:
        c = rng.choice(customers[5:]) if rng.random() < 0.97 else rng.choice(customers[:5])
        if c is customers[0]:
            continue  # keep Mehta & Sons' story clean: exactly one big overdue invoice
        inv_date = t - timedelta(days=rng.randint(3, 230))
        due = inv_date + timedelta(days=c.credit_days)
        overdue = (t - due).days
        amt = _round(rng.uniform(18000, 350000))
        p_paid = 0.88 if overdue > 120 else 0.62 if overdue > 60 else 0.5 if overdue > 0 else 0.15
        r = rng.random()
        inv_no += 1
        if r < p_paid:
            status, paid = "paid", amt
        elif r < p_paid + 0.08:
            status, paid = "partial", _round(amt * rng.uniform(0.2, 0.7))
        else:
            status, paid = "open", 0.0
        entries.append(m.ARLedger(org_id=org.id, customer_id=c.id, invoice_no=f"SGP/26-27/{inv_no}",
                                  invoice_date=inv_date, due_date=due, amount=amt, paid_amount=paid, status=status))
    db.add_all(entries)

    # ---------------- Compliance calendar (~50) ----------------
    db.add_all(_compliance_items(org.id, t, rng))

    # ---------------- Inventory (300 SKUs) ----------------
    db.add_all(_inventory(org.id, t, rng, customers))

    # ---------------- Vendors, POs, bills ----------------
    _vendors(db, org.id, t, rng)

    # ---------------- Operations, fleet, licences ----------------
    db.add_all(_maintenance(org.id, t, rng))

    # ---------------- A little history so Activity is not empty ----------------
    ts = now().replace(tzinfo=None)
    db.add_all([
        m.AuditEvent(org_id=org.id, actor_name="system", action="data_sync", entity_type="erp_export",
                     entity_id="tally-daybook", result="ok", details={"source": "Tally CSV export (synthetic)",
                                                                      "rows": 500}, created_at=ts - timedelta(hours=3)),
        m.Task(org_id=org.id, title="Reconcile GSTR-2B ITC mismatch for October", domain="compliance",
               assignee="Priya Iyer", due_date=t + timedelta(days=4), status="in_progress", source="manual",
               created_at=ts - timedelta(days=2)),
        m.Task(org_id=org.id, title="Physical stock count – WH-B Vasai rack 14-22", domain="inventory",
               assignee="Rohit Patil", due_date=t + timedelta(days=2), status="open", source="manual",
               created_at=ts - timedelta(days=1)),
    ])


def _compliance_items(org_id: int, t: date, rng: random.Random) -> list[m.ComplianceItem]:
    items: list[m.ComplianceItem] = []

    def add(type_, title, period, due, assigned, penalty, ref=""):
        if due < t:
            # anything older than 3 weeks is filed; a few recent ones are realistically still pending
            status = "filed" if (t - due).days > 10 or rng.random() < 0.7 else "pending"
        else:
            status = "pending"
        items.append(m.ComplianceItem(org_id=org_id, type=type_, title=title, period=period, due_date=due,
                                      status=status, assigned_to=assigned, penalty_note=penalty, reference=ref))

    start = _month_add(t, -2)
    for k in range(0, 5):  # month-2 .. month+2 → monthly returns
        mo = _month_add(start, k)
        prev = _month_add(mo, -1)
        period = prev.strftime("%b %Y")
        last_day = calendar.monthrange(mo.year, mo.month)[1]
        add("GST", f"GSTR-1 (outward supplies) – {period}", period, mo.replace(day=11), "CA Rajesh Kulkarni",
            "Late fee ₹50/day (₹20 nil return), max ₹10,000")
        add("GST", f"GSTR-3B (summary return & tax payment) – {period}", period, mo.replace(day=20),
            "CA Rajesh Kulkarni", "Late fee ₹50/day + 18% p.a. interest on tax due")
        tds_due = mo.replace(day=30) if mo.month == 4 else mo.replace(day=7)
        add("TDS", f"TDS/TCS payment (Challan 281) – {period}", period, tds_due, "Priya Iyer",
            "Interest 1.5% per month u/s 201(1A)")
        add("PF/ESIC", f"PF ECR & ESIC contribution – {period}", period, mo.replace(day=15), "Priya Iyer",
            "PF damages 5–25% + 12% interest; ESIC 12% interest")
        add("PT", f"Professional Tax (Maharashtra) – {period}", period, mo.replace(day=last_day), "Priya Iyer",
            "Interest 1.25% per month + penalty 10%")
    # quarterly / annual — pick those that fall within window
    window_from, window_to = t - timedelta(days=60), t + timedelta(days=130)
    fixed = []
    for y in (t.year - 1, t.year, t.year + 1):
        fixed += [
            ("ADVANCE_TAX", f"Advance Tax – 3rd instalment (75%) FY{y % 100}-{(y + 1) % 100}", date(y, 12, 15),
             "Interest 1% per month u/s 234C"),
            ("ADVANCE_TAX", f"Advance Tax – 4th instalment (100%) FY{(y - 1) % 100}-{y % 100}", date(y, 3, 15),
             "Interest 1% per month u/s 234C"),
            ("TDS", f"TDS return 24Q/26Q – Q2 FY{y % 100}-{(y + 1) % 100}", date(y, 10, 31), "Fee ₹200/day u/s 234E"),
            ("TDS", f"TDS return 24Q/26Q – Q3 FY{(y - 1) % 100}-{y % 100}", date(y, 1, 31), "Fee ₹200/day u/s 234E"),
            ("ROC", f"ROC AOC-4 (financial statements) FY{(y - 1) % 100}-{y % 100}", date(y, 10, 30),
             "Additional fee ₹100/day"),
            ("ROC", f"ROC MGT-7 (annual return) FY{(y - 1) % 100}-{y % 100}", date(y, 11, 29), "Additional fee ₹100/day"),
            ("GST", f"GSTR-9 annual return FY{(y - 1) % 100}-{y % 100}", date(y, 12, 31), "Late fee ₹200/day (capped)"),
            ("TDS", f"Form 16A issue to deductees – Q2 FY{y % 100}-{(y + 1) % 100}", date(y, 11, 15), "Fee ₹100/day u/s 272A"),
            ("TDS", f"Form 16A issue to deductees – Q3 FY{(y - 1) % 100}-{y % 100}", date(y, 2, 15), "Fee ₹100/day u/s 272A"),
            ("PF/ESIC", f"Labour Welfare Fund (Maharashtra) – Jul–Dec {y}", date(y + 1, 1, 15), "Interest & prosecution risk"),
        ]
    for type_, title, due, pen in fixed:
        if window_from <= due <= window_to:
            add(type_, title, "", due, "CA Rajesh Kulkarni", pen)
    # E-way bills expiring (relative to today so the demo always has live ones)
    for i, d in enumerate([0, 0, 1, 1, 2, 3, -1]):
        ewb = f"EWB {rng.randint(1000, 9999)} {rng.randint(1000, 9999)} {rng.randint(1000, 9999)}"
        dest = rng.choice(CITIES)
        items.append(m.ComplianceItem(
            org_id=org_id, type="EWAY", title=f"E-way bill validity – consignment to {dest}", period="",
            due_date=t + timedelta(days=d), status="pending", assigned_to="Sunita Deshmukh (Dispatch)",
            penalty_note="Goods & vehicle detention; penalty ₹10,000 or tax sought", reference=ewb))
    items += [
        m.ComplianceItem(org_id=org_id, type="INSURANCE", title="Factory fire & burglary policy renewal",
                         due_date=t + timedelta(days=12), status="pending", assigned_to="Priya Iyer",
                         penalty_note="Plant uninsured after expiry", reference="Policy FBP/2025/88231"),
        m.ComplianceItem(org_id=org_id, type="BANK", title="Cash-credit limit renewal & stock statement (₹2.5 Cr CC)",
                         due_date=t + timedelta(days=6), status="pending", assigned_to="Priya Iyer",
                         penalty_note="Penal interest 2% if stock statement not submitted"),
        m.ComplianceItem(org_id=org_id, type="MSME", title="MSME Form-1 half-yearly return (dues > 45 days)",
                         due_date=t + timedelta(days=35), status="pending", assigned_to="CA Rajesh Kulkarni",
                         penalty_note="Penalty up to ₹25,000 + disallowance u/s 43B(h)"),
    ]
    return items


CATALOG = [
    # category, unit, cost range, name generator, has_expiry
    ("Bearings", "pcs", (85, 950), lambda r: f"Deep Groove Ball Bearing 62{r.randint(0, 2)}{r.randint(0, 9)}-2RS", False),
    ("Bearings", "pcs", (450, 4200), lambda r: f"Taper Roller Bearing 3{r.randint(0, 3)}2{r.randint(0, 2)}{r.randint(0, 9)}", False),
    ("Fasteners", "pcs", (4, 65), lambda r: f"Hex Bolt M{r.choice([8, 10, 12, 16, 20, 24])}x{r.choice([40, 50, 60, 80, 100, 150])} Gr 8.8 HDG", False),
    ("Fasteners", "pcs", (2, 30), lambda r: f"Nyloc Nut M{r.choice([6, 8, 10, 12, 16])} SS304", False),
    ("Castings", "pcs", (1200, 8500), lambda r: f"CI Casting – Pump Housing PH-{r.randint(100, 450)}", False),
    ("Raw Material", "kg", (72, 98), lambda r: f"EN8 Bright Bar Ø{r.choice([20, 25, 32, 40, 50, 63, 80])} mm", False),
    ("Raw Material", "kg", (210, 320), lambda r: f"SS316 Round Bar Ø{r.choice([16, 20, 25, 32, 40])} mm", False),
    ("Hydraulics", "pcs", (120, 1600), lambda r: f"Hydraulic Hose Fitting {r.choice(['1/4', '3/8', '1/2', '3/4', '1'])}\" BSP {r.choice(['Straight', '90° Elbow', 'Tee'])}", False),
    ("Hydraulics", "pcs", (2800, 14500), lambda r: f"Gear Pump GP-{r.randint(10, 60)} cc/rev", False),
    ("Lubricants", "can", (3400, 6200), lambda r: f"Industrial Gear Oil EP-{r.choice([90, 140, 220, 320])} (20 L)", True),
    ("Lubricants", "can", (2600, 4800), lambda r: f"Hydraulic Oil HLP-{r.choice([32, 46, 68])} (20 L)", True),
    ("Chemicals", "pcs", (180, 950), lambda r: f"Anaerobic Thread Locker {r.choice(['Medium', 'High'])} Strength 50 ml", True),
    ("Chemicals", "tin", (950, 2400), lambda r: f"Epoxy Primer {r.choice(['Grey', 'Red Oxide', 'Zinc Rich'])} 4 L", True),
    ("Electrical", "pcs", (650, 2900), lambda r: f"Inductive Proximity Sensor M{r.choice([12, 18, 30])} PNP NO", False),
    ("Electrical", "pcs", (1400, 5200), lambda r: f"Power Contactor {r.choice([18, 25, 32, 40, 65])} A 3-pole", False),
    ("Packaging", "pcs", (28, 140), lambda r: f"Corrugated Box 5-ply {r.choice(['400x300x300', '600x400x400', '800x600x500'])}", False),
]


def _inventory(org_id: int, t: date, rng: random.Random, customers) -> list[m.InventoryItem]:
    out: list[m.InventoryItem] = []
    seen: set[tuple[str, str]] = set()
    n = 0
    while len(out) < 300:
        cat, unit, (lo, hi), gen, has_exp = rng.choice(CATALOG)
        name = gen(rng)
        wh = rng.choice(WAREHOUSES)
        if (name, wh) in seen:
            continue
        seen.add((name, wh))
        n += 1
        r = rng.random()
        age = rng.randint(0, 30) if r < 0.55 else rng.randint(31, 60) if r < 0.75 else rng.randint(61, 90) if r < 0.88 else rng.randint(91, 240)
        cost = round(rng.uniform(lo, hi), 2)
        monthly = 0.0 if age > 90 else float(rng.randint(5, 400) if cost < 500 else rng.randint(2, 60))
        reorder = max(5.0, round(monthly * rng.uniform(0.8, 1.5)))
        qty = float(rng.randint(int(reorder * 1.1) + 1, int(reorder * 6) + 10))
        if rng.random() < 0.08 and age < 60:
            qty = float(rng.randint(0, max(1, int(reorder * 0.8))))  # reorder breach
        exp = t + timedelta(days=rng.randint(-10, 300)) if has_exp else None
        cons = rng.random() < 0.04
        out.append(m.InventoryItem(
            org_id=org_id, sku_code=f"SKU-{cat[:3].upper()}-{1000 + n}", name=name, category=cat, warehouse=wh,
            qty=qty, unit=unit, unit_cost=cost, last_movement_date=t - timedelta(days=age), reorder_level=reorder,
            monthly_sales_avg=monthly, expiry_date=exp, batch_no=f"B{rng.randint(2401, 2611)}-{rng.randint(10, 99)}",
            is_consignment=cons, consignment_party=rng.choice(customers).name if cons else ""))
    # curated: consignment stock lying with Mehta & Sons for 75 days
    out[0].is_consignment, out[0].consignment_party = True, "Mehta & Sons"
    out[0].last_movement_date = t - timedelta(days=75)
    return out


VENDOR_NAMES = ["Precision Forgings", "Sai Castings", "Om Sai Bright Steel", "Shakti Hydraulics Supply",
                "Unique Bearings Agency", "Mahalaxmi Fasteners", "Ganpati Packaging", "Kaveri Lubricants Depot",
                "Sharda Electricals", "Vishwakarma Machine Tools", "Navkar Steel Traders", "Jyoti Industrial Paints",
                "Rajhans Transport Co.", "Balaji Tooling", "Deccan Heat Treaters", "Shubham Powder Coating",
                "Arihant Metals", "Global Seals & Gaskets", "Sahyadri Engineering Services", "Tirupati Corrugators",
                "Vardhman Alloys", "Kohinoor Electro Plating", "Ambica Pattern Shop", "Siddhivinayak Logistics",
                "Pragati Calibration Labs", "Laxmi Abrasives", "Hindustan Gauges", "Sterling Pneumatics",
                "Matoshree Labour Services", "Supreme CNC Spares", "Swastik Wire Products", "Kalpataru Chemicals",
                "Nilkanth Foundry", "Yash Bearings & Belts", "Mahadev Machining", "Shiv Shakti Scrap Buyers",
                "Prime Safety Equipments", "Western India Gas Agency", "Royal Crane Services", "Indus Valve Components"]


def _vendors(db: Session, org_id: int, t: date, rng: random.Random) -> None:
    vendors = []
    for i, n in enumerate(VENDOR_NAMES):
        vendors.append(m.Vendor(
            org_id=org_id, name=n, contact_person=f"{rng.choice(FIRST)} {rng.choice(SURNAMES)}", phone=_phone(rng),
            email=f"sales@{_slug(n)}.example", payment_terms_days=rng.choice([30, 30, 45, 60]),
            is_msme=rng.random() < 0.55, quality_rejection_rate=round(rng.uniform(0.2, 4.5) if rng.random() < 0.85 else rng.uniform(5.5, 11.0), 1),
            single_source=rng.random() < 0.12, category=rng.choice(["Raw material", "Bought-out", "Job work", "Consumables", "Services"])))
    vendors[1].quality_rejection_rate, vendors[1].single_source = 8.7, True  # Sai Castings: quality + supply risk
    db.add_all(vendors)
    db.flush()
    po_items = ["EN8 bright bar 40 mm – 2 MT", "CI pump housing castings PH-220", "Deep groove bearings 6205-2RS",
                "Hex bolts M12x60 Gr 8.8", "Hydraulic oil HLP-46 (20 L)", "Corrugated boxes 600x400x400",
                "Heat treatment job work – shafts", "Powder coating job work – covers", "Proximity sensors M18",
                "SS316 round bar 25 mm – 500 kg", "Gear pumps GP-25", "Epoxy primer grey 4 L"]
    pos = []
    for i in range(120):
        v = rng.choice(vendors)
        po_date = t - timedelta(days=rng.randint(3, 120))
        exp = po_date + timedelta(days=rng.randint(10, 45))
        if exp < t:
            r = rng.random()
            status = "delivered" if r < 0.68 else "open" if r < 0.9 else "partial"
        else:
            status = "open"
        rc = t + timedelta(days=rng.randint(-15, 180)) if rng.random() < 0.3 else None
        pos.append(m.VendorPO(org_id=org_id, po_no=f"PO/26-27/{1100 + i}", vendor_id=v.id, item=rng.choice(po_items),
                              qty=float(rng.randint(10, 2000)), value=_round(rng.uniform(15000, 650000)),
                              po_date=po_date, expected_delivery=exp, status=status, contract_expiry=rc))
    pos[0].vendor_id, pos[0].status = vendors[1].id, "open"
    pos[0].item, pos[0].expected_delivery, pos[0].value = "CI pump housing castings PH-220 (critical)", t - timedelta(days=18), 485000.0
    db.add_all(pos)
    bills = []
    for i in range(150):
        v = rng.choice(vendors)
        bdate = t - timedelta(days=rng.randint(2, 120))
        age = (t - bdate).days
        paid = rng.random() < (0.82 if age > v.payment_terms_days else 0.25)
        bills.append(m.VendorBill(org_id=org_id, vendor_id=v.id, bill_no=f"{_slug(v.name)[:4].upper()}/{rng.randint(100, 999)}",
                                  bill_date=bdate, amount=_round(rng.uniform(8000, 420000)), paid=paid))
    db.add_all(bills)


def _maintenance(org_id: int, t: date, rng: random.Random) -> list[m.MaintenanceItem]:
    d = lambda a, b: t + timedelta(days=rng.randint(a, b))  # noqa: E731
    items = []
    machines = ["CNC Turning Centre LT-2", "CNC Turning Centre LT-4", "VMC-850 Machining Centre", "VMC-1050 Machining Centre",
                "Hydraulic Press 100 T", "Power Press 60 T", "Air Compressor 30 HP", "DG Set 250 kVA",
                "Induction Hardening Machine", "Overhead Crane 5 T (Bay 2)", "Cylindrical Grinder G-450",
                "Shot Blasting Machine", "Paint Booth Exhaust System", "Weighbridge 40 T"]
    for i, mc in enumerate(machines):
        nd = t + timedelta(days=[-9, -3, 2, 5][i]) if i < 4 else d(-6, 40)
        items.append(m.MaintenanceItem(org_id=org_id, asset_name=mc, type="machine", category="Preventive maintenance",
                                       next_due=nd, responsible="Maintenance – Ganesh More",
                                       notes=rng.choice(["Spindle bearing check", "Hydraulic oil change", "Belt & filter replacement",
                                                         "Calibration & alignment", "Electrical panel thermography"])))
    vehicles = [("Tempo – dispatch", "MH-04-GT-2231"), ("Pickup – local delivery", "MH-05-DK-7710"),
                ("Truck 14 ft – Pune route", "MH-12-QW-4518"), ("Forklift 3 T", "FL-03"), ("Staff car", "MH-04-KL-9087")]
    for i, (vn, reg) in enumerate(vehicles):
        for cat, rngd in [("PUC certificate", (-4, 60)), ("Fitness certificate", (5, 200)),
                          ("Vehicle insurance", (3, 300)), ("National/State permit", (10, 330))]:
            if vn.startswith("Forklift") and cat != "Vehicle insurance":
                continue
            exp = d(*rngd)
            if i == 0 and cat == "PUC certificate":
                exp = t + timedelta(days=2)
            if i == 2 and cat == "Fitness certificate":
                exp = t - timedelta(days=3)
            items.append(m.MaintenanceItem(org_id=org_id, asset_name=vn, type="vehicle", category=cat, reg_no=reg,
                                           doc_expiry=exp, responsible="Sunita Deshmukh"))
    for name, cat, exp in [
        ("Factory Licence (DISH, Maharashtra)", "Factory licence renewal", t + timedelta(days=21)),
        ("Shop & Establishment / Trade Licence – Bhiwandi", "Trade licence renewal", t + timedelta(days=48)),
        ("MPCB Consent to Operate", "Pollution board consent", t + timedelta(days=74)),
        ("Fire NOC – Plant 1", "Fire NOC renewal", t + timedelta(days=9)),
        ("Boiler / pressure vessel certificate", "Statutory inspection", t + timedelta(days=33)),
    ]:
        items.append(m.MaintenanceItem(org_id=org_id, asset_name=name, type="license", category=cat, doc_expiry=exp,
                                       responsible="Sunita Deshmukh"))
    for name, exp in [("Contract labour – Matoshree Labour Services (42 workers)", t + timedelta(days=13)),
                      ("Security services contract – Prime Guards", t + timedelta(days=58)),
                      ("Housekeeping contract – CleanPro", t - timedelta(days=2))]:
        items.append(m.MaintenanceItem(org_id=org_id, asset_name=name, type="labour_contract",
                                       category="Labour contract renewal", doc_expiry=exp, responsible="HR – Meera Pawar"))
    items += [
        m.MaintenanceItem(org_id=org_id, asset_name="Statutory audit FY26-27 – planning meeting", type="audit",
                          category="Audit schedule", next_due=t + timedelta(days=16), responsible="Priya Iyer"),
        m.MaintenanceItem(org_id=org_id, asset_name="Internal audit – Q3 stores & purchase", type="audit",
                          category="Audit schedule", next_due=t + timedelta(days=7), responsible="Neha Kapoor"),
        m.MaintenanceItem(org_id=org_id, asset_name="MSEDCL electricity bill – Plant 1", type="utility",
                          category="Utility bill spike", next_due=t + timedelta(days=5), responsible="Sunita Deshmukh",
                          notes="Bill ₹4,86,200 vs 3-month avg ₹3,61,000 (+35%) – check power factor / MD penalty"),
    ]
    return items


# --------------------------------------------------------------------------------------------
def _seed_org2(db: Session, t: date) -> None:
    """Second tenant — used to prove organisation-level isolation."""
    rng = random.Random(7)
    org = m.Organisation(name="Coastal Agro Traders LLP", gst_number="32AAQFC7781K1Z2", industry_type="Agri trading",
                         city="Kochi, Kerala", ca_name="CA Thomas Varghese", ca_email="ca.thomas@varghese.example",
                         ca_phone="+919800000201", owner_email="ramesh@coastalagro.example",
                         sales_team_email="sales@coastalagro.example", sales_team_phone="+919800000202")
    db.add(org)
    db.flush()
    db.add(m.User(org_id=org.id, name="Ramesh Nair", role="owner", title="Partner", email="ramesh@coastalagro.example",
                  phone=_phone(rng)))
    custs = [m.Customer(org_id=org.id, name=f"Kerala Spice House {i}", city="Kochi", contact_person="Joseph",
                        phone=_phone(rng), email=f"kh{i}@spice.example", credit_limit=200000, credit_days=30,
                        last_order_date=t - timedelta(days=10)) for i in range(10)]
    db.add_all(custs)
    db.flush()
    for i in range(30):
        c = rng.choice(custs)
        due = t - timedelta(days=rng.randint(-20, 120))
        db.add(m.ARLedger(org_id=org.id, customer_id=c.id, invoice_no=f"CAT/{500 + i}", invoice_date=due - timedelta(days=30),
                          due_date=due, amount=_round(rng.uniform(20000, 150000)), status="open"))
    for i in range(20):
        db.add(m.InventoryItem(org_id=org.id, sku_code=f"CAT-SKU-{i}", name=f"Black pepper grade {i}", category="Spices",
                               warehouse="Kochi Godown", qty=100, unit="kg", unit_cost=520,
                               last_movement_date=t - timedelta(days=rng.randint(0, 150)), reorder_level=20))
    db.add(m.ComplianceItem(org_id=org.id, type="GST", title="GSTR-3B – Coastal Agro", due_date=t + timedelta(days=3),
                            status="pending", assigned_to="CA Thomas Varghese"))


def ensure_seeded(db: Session) -> None:
    Base.metadata.create_all(engine)
    if db.query(m.Organisation).count() == 0:
        seed(db)


def reseed(db: Session) -> None:
    db.close()
    reset_database()
    from .db import SessionLocal
    s = SessionLocal()
    try:
        seed(s)
    finally:
        s.close()
