"""crate.json: what the Open Crates hub (and anyone else) shows about a crate, computed from its kit.

`opencrate card` writes it next to the built site, so https://opencrates.org/<slug>/crate.json is always current.
"""
from __future__ import annotations

from .cost import costs, year_cost
from .kit import SPEC, Kit

STATUS_TEXT = {"idea": "Early idea: parts researched, not built yet"}


def _span(word: str, plural: str, ns: list[int]) -> str:
    """Mission 1 · Missions 2–12 · Boxes 1 and 4 · Boxes 3 and 5–12: runs of three or more collapse to a range."""
    if len(ns) == 1:
        return f"{word} {ns[0]}"
    runs, start = [], ns[0]
    for a, b in zip(ns, ns[1:] + [None]):
        if b != a + 1:
            runs.append(str(start) if a == start else f"{start}–{a}" if a - start >= 2 else f"{start}, {a}")
            start = b
    if len(runs) == 1:
        return f"{plural} {runs[0]}"
    return f"{plural} {', '.join(runs[:-1])} and {runs[-1]}"


def status_line(kit: Kit) -> str:
    """Honest status from the guides: which units are family-tested, which are ready to try, which are under development."""
    if kit.crate.get("status_line"):
        return kit.crate["status_line"]
    if kit.crate.get("status") in STATUS_TEXT:
        return STATUS_TEXT[kit.crate["status"]]
    by = {"ready": [], "draft": [], "not-written": []}
    for m in sorted(kit.units, key=lambda m: kit.n(m) or 0):
        by.setdefault((m.get("guide") or {}).get("status", "not-written"), []).append(kit.n(m))
    U = kit.unit
    out = []
    if by["ready"]:
        out.append(f"{_span(U.name, U.plural, by['ready'])} family-tested")
    if by["draft"]:
        out.append(f"{_span(U.name, U.plural, by['draft'])} ready to try")
    if by["not-written"]:
        out.append(f"{_span(U.name, U.plural, by['not-written']).lower() if out else _span(U.name, U.plural, by['not-written'])} under development")
    return "; ".join(out)


def card(kit: Kit) -> dict:
    c = kit.crate
    per = costs(kit)
    return {
        "spec": SPEC,
        "name": c.get("name"),
        "slug": c.get("slug"),
        "category": c.get("category"),
        "pitch": c.get("pitch"),
        "ages": c.get("ages"),
        "accent": c.get("accent"),
        "status": c.get("status"),
        "status_line": status_line(kit),
        "unit": {"name": kit.unit.name, "plural": kit.unit.plural, "count": kit.rules["count"]},
        "currency": kit.parts.get("currency"),
        "year_cost": round(year_cost(kit), 2),
        "first_cost": round(per.get(1, 0.0), 2),
        "facts": c.get("facts") or [],
        "data": c.get("data"),
        "maintainer": c.get("maintainer"),
        "licenses": c.get("licenses"),
        "site": c.get("site"),
        "repo": f"https://github.com/{c['repo']}" if c.get("repo") else None,
    }
