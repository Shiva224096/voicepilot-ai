"""Export the synthetic demo dataset to CSV files + one Excel workbook.

Usage (from the backend folder):  python scripts/export_dummy_data.py [output_folder]
Default output: ../dummy-data/. The same column layout is what you would map from Tally/ERP exports,
Google Sheets or BigQuery in production."""
from __future__ import annotations

import csv
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if "DATABASE_URL" not in os.environ:  # build a fresh copy for "today" without touching the app DB
    os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(tempfile.mkdtemp()) / "export.db").replace("\\", "/")

from app import models as m  # noqa: E402
from app.db import SessionLocal  # noqa: E402
from app.seed import ensure_seeded  # noqa: E402

TABLES = [
    ("organisations", m.Organisation), ("users", m.User), ("customers", m.Customer), ("ar_ledger", m.ARLedger),
    ("compliance_items", m.ComplianceItem), ("inventory_items", m.InventoryItem), ("vendors", m.Vendor),
    ("vendor_pos", m.VendorPO), ("vendor_bills", m.VendorBill), ("maintenance_items", m.MaintenanceItem),
]


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    db = SessionLocal()
    ensure_seeded(db)
    sheets = {}
    for name, model in TABLES:
        cols = [c.name for c in model.__table__.columns]
        rows = [[getattr(r, c) for c in cols] for r in db.query(model).order_by(*model.__table__.primary_key.columns).all()]
        with open(out / f"{name}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        sheets[name] = (cols, rows)
        print(f"{name:18s} {len(rows):4d} rows")
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
        wb = Workbook()
        wb.remove(wb.active)
        for name, (cols, rows) in sheets.items():
            ws = wb.create_sheet(name[:31])
            ws.append(cols)
            for c in ws[1]:
                c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="283593")
            for r in rows:
                ws.append([v if not isinstance(v, (dict, list)) else str(v) for v in r])
            ws.freeze_panes = "A2"
            for i, col in enumerate(cols, 1):
                ws.column_dimensions[ws.cell(1, i).column_letter].width = min(45, max(12, len(col) + 4))
        wb.save(out / "VoicePilot_Dummy_Data.xlsx")
        print("Excel workbook:", out / "VoicePilot_Dummy_Data.xlsx")
    except ImportError:
        print("openpyxl not installed – CSVs only")
    db.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "dummy-data")
