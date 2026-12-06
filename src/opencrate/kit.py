"""Load a crate's kit/ folder: crate.yaml, parts.yaml, features.yaml, one file per unit, and the optional extras.

A unit is one month's box. Each crate names it (Skywave says Mission, another crate might say Box, Build or
Upgrade); the name sets the folder (kit/missions/), the number key in each file (mission: 3), the list key in
parts.yaml (missions:) and the id prefix (m03-). Everything else in the format is the same for every crate.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

SPEC = 1

DEFAULT_RULES = {
    "count": 12,                                    # units in a crate
    "who": ["kid", "grown-up", "grown-up helps", "together"],
    "unit_fields": [],                              # top-level fields every unit file must fill, e.g. [color]
    "page_fields": [],                              # fields every unit's page: block must fill
    "feature_kinds": None,                          # if a list, every feature needs one of these kinds
    "feature_paths": None,                          # "always" or "built": when features need path: (a built
                                                    # feature's path must exist either way)
    "quoted_for": ["ok"],                           # price_status values that need a quoted date
    "test_needs_bench": False,                      # a part whose fit is still being tested names its bench test
    "stale_days": 60,
    "no_markup": ["name", "page", "guide"],         # unit fields shown on pages as HTML: plain words only
    "markup_chars": "<>`",                          # plus any HTML entity; crates may add '"'
}


@dataclass
class Unit:
    name: str = "Mission"
    plural: str | None = None
    prefix: str | None = None

    def __post_init__(self):
        self.plural = self.plural or (f"{self.name}es" if self.name.endswith(("s", "x", "ch", "sh")) else f"{self.name}s")
        self.prefix = (self.prefix or self.name[0]).lower()

    @property
    def key(self) -> str:          # number key in each unit file: mission: 3
        return self.name.lower()

    @property
    def list_key(self) -> str:     # list key in parts.yaml, and the folder name: missions
        return self.plural.lower().replace(" ", "-")

    def id(self, n: int) -> str:   # id prefix: m03
        return f"{self.prefix}{n:02d}"


@dataclass
class Kit:
    root: Path
    crate: dict
    unit: Unit
    rules: dict
    parts: dict
    features: list[dict]
    units: list[dict]
    bench: list[dict] = field(default_factory=list)
    ranks: list[dict] = field(default_factory=list)

    @property
    def parts_units(self) -> list[dict]:
        return self.parts.get(self.unit.list_key) or []

    def n(self, d: dict):
        """A unit's number, from a unit file or a parts.yaml entry."""
        return d.get(self.unit.key)

    def unit_file(self, d: dict) -> str:
        return d.get("_file", "?")


def _yaml(path: Path, default=None):
    if not path.exists():
        return default
    return yaml.safe_load(path.read_text()) or default


RESERVED = {"name", "page", "guide", "features", "id", "status", "title", "rank", "color", "rows", "what", "result",
            "kind", "path", "levels", "bench", "steps", "note"}


def load(root: Path | str) -> Kit:
    root = Path(root)
    kit = root / "kit"
    crate = _yaml(kit / "crate.yaml", {}) or {}
    if not isinstance(crate, dict):
        crate = {"_bad": "kit/crate.yaml should be a mapping of fields, like name: My Crate"}
    u = crate.get("unit") or {}
    try:
        unit = Unit(**u) if isinstance(u, dict) else Unit(name=str(u))
        if not (isinstance(unit.name, str) and unit.name.strip() and isinstance(unit.plural, str)):
            raise TypeError
    except (TypeError, AttributeError):
        crate = {**crate, "_bad": "crate.yaml: unit should be {name: Box} (optional plural and prefix)"}
        unit = Unit()
    if unit.key in RESERVED:
        crate = {**crate, "_bad": f"crate.yaml: unit name {unit.name!r} clashes with a field the files already use; pick another"}
        unit = Unit()
    rules = {**DEFAULT_RULES, **(crate.get("rules") if isinstance(crate.get("rules"), dict) else {})}
    if not isinstance(crate.get("rules") or {}, dict):
        rules = dict(DEFAULT_RULES)
    parts = _yaml(kit / "parts.yaml", {}) or {}
    units = []
    for p in sorted((kit / unit.list_key).glob("*.yaml")):
        d = yaml.safe_load(p.read_text()) or {}
        units.append(d | {"_file": p.name} if isinstance(d, dict) else {"_file": p.name, "_bad": True})

    def listed(name, key):
        d = _yaml(kit / name, {}) or {}
        return d.get(key) or [] if isinstance(d, dict) else d
    return Kit(root=root, crate=crate, unit=unit, rules=rules, parts=parts if isinstance(parts, dict) else {"_bad": True},
               features=listed("features.yaml", "features"), units=units,
               bench=listed("bench.yaml", "tests"), ranks=listed("ranks.yaml", "ranks"))
