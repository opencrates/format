"""`opencrate new`: a starter crate that already passes `opencrate check`. The starter files are CC0: they're
yours, under whatever open license you choose for your crate."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

import yaml

from .kit import RESERVED, SPEC, Unit

README = """# {name}

{pitch}

An [Open Crate](https://opencrates.org): {count} monthly {plural_l} that add up to one real thing a kid keeps
using. A grown-up makes the crate (orders each {unit_l}'s parts, prints the guide, packs the box); the kid builds
what's inside.

## Where things live

Every fact lives in one place, in `kit/`:

| What | Where |
|---|---|
| The crate: name, ages, status, licenses, what data leaves the home | `kit/crate.yaml` |
| Every part, its price, store and quote date | `kit/parts.yaml` |
| Everything the crate promises it can do, and its status | `kit/features.yaml` |
| Each {unit_l}: what's in the box, the guide steps | `kit/{dir}/NN-name.yaml` |

`opencrate check` keeps them in step (see https://github.com/opencrates/format). Run it before every commit:

```bash
uv run opencrate check
uv run opencrate scan      # words from your git-ignored .private-words file must never be published
```

## License

Pick an open license for your code (MIT is common) and your content (CC BY 4.0 or CC BY-SA 4.0), add the license
files, and name them in `kit/crate.yaml`. To be listed on opencrates.org, a crate can't use NonCommercial or
NoDerivatives terms.
"""

PYPROJECT = """[project]
name = "{slug}"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = []

[dependency-groups]
dev = [
    "opencrate @ git+https://github.com/opencrates/format@v{version}",
]
"""

GITIGNORE = ".private-words\n.venv/\n__pycache__/\nsite/dist/\n.pytest_cache/\n"


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "my-crate"


def starter_prefix(slug: str) -> str:
    """A design-token prefix from the crate's slug: its first three letters, unless those are taken (DESIGN.md)."""
    from .design import RESERVED_PREFIXES
    p = re.sub(r"[^a-z]", "", slug)[:3]
    p = p if len(p) >= 2 else "my"
    return p + "x" if p in RESERVED_PREFIXES else p


def dump(path: Path, data, header: str = ""):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(header + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=110))


def new(dest: Path | str, name: str, unit: str = "Box", count: int = 12, owner: str = "your-github-name",
        today: date | None = None) -> Path:
    from . import __version__
    dest = Path(dest)
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError(f"{dest} isn't empty")
    today = today or date.today()
    U = Unit(name=unit)
    if U.key in RESERVED or not re.fullmatch(r"[A-Za-z][A-Za-z -]*", unit):
        raise ValueError(f"{unit!r} can't name a unit: pick a word like Box, Build, Kit, Mission or Upgrade")
    if count < 1:
        raise ValueError("a crate needs at least one unit")
    slug = slugify(name)
    dump(dest / "kit/crate.yaml", {
        "spec": SPEC,
        "name": name,
        "slug": slug,
        "repo": f"{owner}/{slug}",
        "category": "Robots",
        "pitch": "One sentence a parent reads first: what the kid ends up with after a year.",
        "ages": "10+",
        "status": "idea",
        "maintainer": owner,
        "accent": "#B5651D",
        "data": "Nothing leaves the home.",
        "safety": "Small parts. A grown-up helps with anything that plugs into the wall.",
        "unit": {"name": U.name, "plural": U.plural},
        "licenses": {"code": "MIT", "content": "CC-BY-SA-4.0"},
        "rules": {"count": count},
    }, "# The crate itself. The Open Crates hub builds its card for this crate from this file and parts.yaml.\n")
    dump(dest / "kit/parts.yaml", {
        "currency": "USD",
        "stores": {"online": {"name": "Any online store", "days": [2, 7], "seen": "est"},
                   "home": {"name": "Already at home", "days": [0, 0], "local": True}},
        U.list_key: [{U.key: n, "name": f"{U.name} {n}", "rows": [] if n > 1 else [{
            "id": f"{U.id(1)}-example", "name": "An example part", "model": "", "job": "What it does in the build",
            "price": 10, "price_status": "est", "kind": "part", "store": "online"}]} for n in range(1, count + 1)],
    }, "# Every part, in the order the parts list shows them.\n"
       "# price_status: ok = checked at the store (needs quoted: date), test = price checked but fit unproven, est = estimate.\n"
       "# kind: part (in the box), optional (an extra), shipping.\n")
    dump(dest / "kit/features.yaml", {"features": []},
         "# Everything the crate promises it can do. status: planned -> built -> bench-tested -> family-tested.\n")
    for n in range(1, count + 1):
        dump(dest / f"kit/{U.list_key}/{n:02d}-{U.key}-{n}.yaml", {
            U.key: n, "name": f"{U.name} {n}",
            "page": {"pitch": "What the kid builds and what it can do afterwards.", "box_items": []},
            "features": [],
            "guide": {"status": "not-written", "steps": []},
        })
    theme = {"$comment": "This crate's colors on the Open Crates design system (DESIGN.md in opencrates/format). "
                         "Check it with: uv run opencrate design check",
             "name": name, "slug": slug, "prefix": starter_prefix(slug),
             "about": f"{name}'s colors on the Open Crates foundation.",
             "modes": {"light": {}, "dark": {}}}
    (dest / "design").mkdir(parents=True, exist_ok=True)
    (dest / "design/theme.json").write_text(json.dumps(theme, indent=2, ensure_ascii=False) + "\n")
    (dest / "README.md").write_text(README.format(name=name, pitch="One sentence a parent reads first.", count=count,
                                                  plural_l=U.plural.lower(), unit_l=U.name.lower(), dir=U.list_key))
    (dest / "pyproject.toml").write_text(PYPROJECT.format(slug=slug, version=__version__))
    (dest / ".gitignore").write_text(GITIGNORE)
    return dest
