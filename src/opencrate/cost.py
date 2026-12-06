"""What each unit's orders cost and how early to place them. Shared by the crate guide and crate.json."""
from __future__ import annotations

from .kit import Kit

BUY = ("part", "shipping")       # rows a family pays for; optional rows are extras


def box_rows(kit: Kit, n: int) -> list[dict]:
    """What unit n's orders hold: its own parts, less any bought with an earlier unit, plus later units' parts
    bought with this one (marked for_box), so each unit's total is what its orders really cost."""
    own = [r for pm in kit.parts_units if kit.n(pm) == n for r in pm.get("rows") or []
           if "id" in r and (r.get("buy_with") or n) == n]
    early = [dict(r, for_box=kit.n(pm)) for pm in kit.parts_units if kit.n(pm) != n
             for r in pm.get("rows") or [] if "id" in r and r.get("buy_with") == n]
    return own + early


def bought_earlier(kit: Kit, n: int) -> list[dict]:
    return [r for pm in kit.parts_units if kit.n(pm) == n for r in pm.get("rows") or []
            if "id" in r and (r.get("buy_with") or n) != n]


def box_cost(rows) -> float:
    return sum(r["price"] for r in rows if r.get("kind") in BUY)


def costs(kit: Kit) -> dict[int, float]:
    return {n: box_cost(box_rows(kit, n)) for n in range(1, kit.rules["count"] + 1)}


def year_cost(kit: Kit) -> float:
    return sum(costs(kit).values())


def lead_days(r: dict, stores: dict) -> int:
    return (r.get("days") or stores[r["store"]]["days"])[1]


def box_lead(rows, stores) -> int:
    return max([lead_days(r, stores) for r in rows if r.get("kind") in BUY] or [0])


def ahead(days: int) -> str:
    if days <= 0:
        return "nothing to order ahead"
    weeks = -(-days // 7)
    return "order a week ahead" if weeks == 1 else f"order {weeks} weeks ahead"


def unquoted_share(kit: Kit) -> float:
    """The share of the year's parts cost not yet checked at a store: estimates, and parts still being tested."""
    rows = [r for pm in kit.parts_units for r in pm.get("rows") or [] if r.get("kind") == "part"]
    total = sum(r["price"] for r in rows) or 1
    return sum(r["price"] for r in rows if r.get("price_status") != "ok") / total
