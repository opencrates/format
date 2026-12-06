"""Small HTML helpers every crate's site builder uses. Page layout and style stay in each crate."""
from __future__ import annotations

import re
import subprocess
from html import escape
from pathlib import Path
from urllib.parse import urlencode

from .cost import BUY, box_cost, lead_days


def e(v) -> str:
    return escape(str(v), quote=True)


def escaped(v):
    """Every string in kit data, HTML-escaped: shown through innerHTML it reads exactly as written."""
    if isinstance(v, str):
        return e(v)
    if isinstance(v, list):
        return [escaped(x) for x in v]
    if isinstance(v, dict):
        return {k: escaped(x) for k, x in v.items()}
    return v


def money(v: float, cents: bool = True, symbol: str = "$") -> str:
    return f"{symbol}{v:,.2f}" if cents and v != int(v) else f"{symbol}{v:,.0f}"


usd = money


def first_sentence(text: str) -> str:
    return re.split(r"(?<=[.!?])\s", text.strip(), maxsplit=1)[0]


def kit_version(root: Path) -> str:
    try:
        return subprocess.run(["git", "describe", "--tags", "--always", "--dirty"], cwd=root, capture_output=True,
                              text=True).stdout.strip() or "dev"
    except OSError:
        return "dev"


def issue_link(repo: str, step_id: str, title: str, version: str, worked: bool) -> str:
    """A prefilled GitHub issue for a family to say a guide step worked or where they got stuck."""
    label = "worked" if worked else "stuck"
    q = {"title": f"[{step_id}] {'Worked' if worked else 'Stuck'}: {title}", "labels": f"feedback,{label}",
         "body": f"Step: {step_id}\nKit version: {version}\n\nWhat happened:\n\nPhoto (optional, drag it here):\n"}
    return f"https://github.com/{repo}/issues/new?{urlencode(q)}"


def store_orders(rows, stores) -> list[dict]:
    """A unit's parts as one order per store, in the order the stores first come up. Each order has the store, its
    rows, the subtotal and the delivery window [fewest, most] days, or None for a store marked `local: true` in
    parts.yaml (your printer, already at home) or one with nothing to wait for. Crates render it their own way."""
    buy = [r for r in rows if r.get("kind") in BUY]
    out = []
    for key in dict.fromkeys(r["store"] for r in buy):
        st, mine = stores[key], [r for r in buy if r["store"] == key]
        lo = min((r.get("days") or st["days"])[0] for r in mine)
        hi = max(lead_days(r, stores) for r in mine)
        out.append({"key": key, "store": st, "rows": mine, "subtotal": box_cost(mine),
                    "days": None if st.get("local") or hi == 0 else [lo, hi]})
    return out
