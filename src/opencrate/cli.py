"""opencrate check | card | scan | new | design"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from . import __version__
from .card import card
from .check import report, run
from .kit import load
from .new import new
from .privacy import scan


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="opencrate", description="The Open Crate format's sync check and tools.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="keep kit/ in step; exits 1 on any error")
    c.add_argument("root", nargs="?", default=".")
    k = sub.add_parser("card", help="write crate.json, what the hub shows about this crate")
    k.add_argument("root", nargs="?", default=".")
    k.add_argument("--out", help="file to write (default: print it)")
    s = sub.add_parser("scan", help="fail if any word from .private-words is in the repo or a built site")
    s.add_argument("root", nargs="?", default=".")
    s.add_argument("--site", action="append", default=[], help="also scan this folder (repeatable)")
    n = sub.add_parser("new", help="start a crate that already passes the check")
    n.add_argument("dest")
    n.add_argument("--name", required=True)
    n.add_argument("--unit", default="Box", help="what each month's box is called: Box, Mission, Build, Upgrade...")
    n.add_argument("--count", type=int, default=12)
    n.add_argument("--owner", default="your-github-name")
    d = sub.add_parser("design", help="the design system: check a theme, or write its CSS, tokens or reference page")
    d.add_argument("action", choices=["check", "css", "tokens", "page"])
    d.add_argument("root", nargs="?", default=".", help="the crate (its theme is design/theme.json; none: the foundation)")
    d.add_argument("--theme", help="a theme file other than <root>/design/theme.json")
    d.add_argument("--out", help="file to write (default: print it)")
    a = p.parse_args(argv)

    if a.cmd == "check":
        errors, warnings, counts = run(Path(a.root))
        print(report(errors, warnings, counts))
        return 1 if errors else 0
    if a.cmd == "card":
        text = json.dumps(card(load(a.root)), indent=2, ensure_ascii=False) + "\n"
        if a.out:
            Path(a.out).parent.mkdir(parents=True, exist_ok=True)
            Path(a.out).write_text(text)
        else:
            sys.stdout.write(text)
        return 0
    if a.cmd == "scan":
        for x in a.site:
            if not Path(x).is_dir():
                p.error(f"--site {x} isn't a folder, so there is nothing to scan; build the site first")
        found = scan(Path(a.root), [Path(x) for x in a.site])
        for f, w in found:
            mask = f"{w[:1]}{'*' * (len(w) - 1)}"
            print(f"ERROR: {re.sub(re.escape(w), mask, f, flags=re.I)} contains a private word ({mask})")
        print(f"{len(found)} private words found." if found else "No private words found.")
        return 1 if found else 0
    if a.cmd == "new":
        if a.count < 1:
            p.error("--count should be 1 or more")
        try:
            dest = new(a.dest, a.name, a.unit, a.count, a.owner)
        except (ValueError, FileExistsError) as x:
            p.error(str(x))
        print(f"Started {a.name} in {dest}. Next: cd {dest} && uv run opencrate check")
        return 0
    if a.cmd == "design":
        return _design(a, p)
    return 2


def _design(a, p) -> int:
    from . import design
    root = Path(a.root)
    if not root.is_dir():
        p.error(f"{a.root} isn't a folder; give the crate's folder (or none, for the foundation)")
    theme_file = Path(a.theme) if a.theme else root / "design" / "theme.json"
    if a.theme and not theme_file.exists():
        p.error(f"--theme {a.theme} doesn't exist")
    kit = load(root) if (root / "kit" / "crate.yaml").exists() else None
    if kit is not None and not theme_file.exists():
        print(f"ERROR: {root} is a crate with no design/theme.json; start one from DESIGN.md (opencrates/format)")
        return 1
    try:
        theme = design.load(theme_file if theme_file.exists() else None)
    except ValueError as x:
        print(f"ERROR: {x}")
        return 1
    problems = design.check(theme, kit)
    if a.action == "check":
        for x in problems:
            print(f"ERROR: {x}")
        try:
            n = f"{len(design.pairs(theme))} contrast checks (each pair in light and dark)"
        except ValueError:
            n = "contrast not checked until the theme's references resolve"
        print(f"{theme.name}: {len(problems)} problems; {n}" + (f", and {len(design.unit_colors(kit))} unit colors" if kit else "") + ".")
        return 1 if problems else 0
    if problems:
        print("the theme has problems; run opencrate design check", file=sys.stderr)
        return 1
    text = {"css": lambda: design.css(theme) + "\n", "tokens": lambda: design.tokens_json(theme),
            "page": lambda: design.page(theme, kit=kit)}[a.action]()
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
