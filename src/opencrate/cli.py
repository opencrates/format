"""opencrate check | card | scan | new"""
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
    return 2


if __name__ == "__main__":
    sys.exit(main())
