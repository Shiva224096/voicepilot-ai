"""Indian number formatting helpers (₹ with lakh/crore grouping)."""
from __future__ import annotations

from datetime import date


def inr(x: float) -> str:
    neg = x < 0
    s = str(int(round(abs(x))))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-" if neg else "") + "₹" + s


def inr_short(x: float) -> str:
    """₹2.8 lakh / ₹1.25 crore — good for speech."""
    if abs(x) >= 1e7:
        return f"₹{x / 1e7:.2f} crore".replace(".00 ", " ")
    if abs(x) >= 1e5:
        v = f"{x / 1e5:.2f}".rstrip("0").rstrip(".")
        return f"₹{v} lakh"
    return inr(x)


def d(dt: date | None) -> str:
    return dt.strftime("%d %b %Y") if dt else "—"


def dow(dt: date) -> str:
    return dt.strftime("%a %d %b")
