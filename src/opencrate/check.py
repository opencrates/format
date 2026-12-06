"""The sync check: keeps a crate's parts, features, units, guide steps and bench tests in step.

    opencrate check            # from the crate's folder

Errors fail the check; warnings print and pass. Crate-only rules live in the crate: list their files in
kit/crate.yaml `checks:`; each defines check(kit, err, warn) and may return extra counts.
"""
from __future__ import annotations

import ast
import importlib.util
import math
import re
from datetime import date
from pathlib import Path

from . import disclaimer
from .kit import DEFAULT_RULES, SPEC, Kit, load

STATUS = ("planned", "built", "bench-tested", "family-tested")
PRICE_STATUS = ("ok", "test", "est")
ROW_KINDS = ("part", "optional", "shipping")
GUIDE_STATUS = ("not-written", "draft", "ready")
BENCH_STATUS = ("open", "passed", "failed")
CRATE_STATUS = ("idea", "in-design", "live")
OPEN_CONTENT = ("CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0")


def whole(n) -> bool:
    return isinstance(n, int) and not isinstance(n, bool)


def a_list(v) -> bool:
    return isinstance(v, list)


def one_of(options) -> str:
    options = list(options)
    return options[0] if len(options) == 1 else f"{', '.join(options[:-1])} or {options[-1]}"


LINK_KEYS = ("link", "url", "manual", "video")


def links(v, path=""):
    """(field, value) for every link-like field anywhere in v. A value is one link; a list of them is a mistake
    (the crates' page builders show a link as one string), so callers report it with link_is_list."""
    if isinstance(v, dict):
        for k, x in v.items():
            if k in LINK_KEYS:
                if x is not None:
                    yield f"{path}{k}", x
            else:
                yield from links(x, f"{path}{k}.")
    elif isinstance(v, list):
        for x in v:
            yield from links(x, path)


def link_is_list(url) -> bool:
    return isinstance(url, (list, tuple, dict))


def strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from strings(x)


# ---------- bench tests written as pytest functions in bench/ ----------

def _marks(decorators) -> list[str]:
    """Names of pytest marks that always apply: @pytest.mark.skip / @mark.skip -> "skip"; skipif(True) counts too."""
    out = []
    for d in decorators:
        node = d.func if isinstance(d, ast.Call) else d
        if not isinstance(node, ast.Attribute):
            continue
        base = node.value
        if (isinstance(base, ast.Attribute) and base.attr == "mark") or (isinstance(base, ast.Name) and base.id == "mark"):
            name = node.attr
            if name == "skipif" and isinstance(d, ast.Call) and d.args and isinstance(d.args[0], ast.Constant) and d.args[0].value:
                name = "skip"
            out.append(name)
    return out


def _always_skipped(fn) -> bool:
    if "skip" in _marks(fn.decorator_list):
        return True
    return any(isinstance(st, ast.Expr) and isinstance(st.value, ast.Call)        # top level: always runs
               and ast.unparse(st.value.func) in ("pytest.skip", "skip") for st in fn.body)


def _file_skipped(tree) -> bool:
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "pytestmark" for t in node.targets):
            marks = node.value.elts if isinstance(node.value, (ast.List, ast.Tuple)) else [node.value]
            if "skip" in _marks(marks):
                return True
    return False


TEST_FN = (ast.FunctionDef, ast.AsyncFunctionDef)


def pytest_bench(root: Path) -> set[str]:
    """Test names pytest really collects and runs from bench/: module-level test_ functions and Test-class methods."""
    names: set[str] = set()
    for f in sorted((root / "bench").glob("test_*.py")):
        tree = ast.parse(f.read_text())
        if _file_skipped(tree):
            continue
        for node in tree.body:
            if isinstance(node, TEST_FN) and node.name.startswith("test_") and not _always_skipped(node):
                names.add(node.name)
            elif isinstance(node, ast.ClassDef) and node.name.startswith("Test") and "skip" not in _marks(node.decorator_list) and not _file_skipped(node):
                if any(isinstance(n, TEST_FN) and n.name == "__init__" for n in node.body):
                    continue                            # pytest won't collect a test class with __init__
                names |= {n.name for n in node.body
                          if isinstance(n, TEST_FN) and n.name.startswith("test_") and not _always_skipped(n)}
    return names


# ---------- shape: the YAML has the right kinds of things before any rule reads it ----------

def shape(kit: Kit, err) -> None:
    """Wrong types (a string where a list belongs, a list where a mapping belongs) are reported here, so every rule
    after this can trust the shape instead of crashing."""
    U, c = kit.unit, kit.crate
    if c.get("_bad"):
        err(c["_bad"])
    if not isinstance(c.get("rules", {}) or {}, dict):
        err("crate.yaml: rules should be a mapping of options")
    rules = c.get("rules") if isinstance(c.get("rules"), dict) else {}
    for k, minimum in (("count", 1), ("stale_days", 0)):
        v = rules.get(k, DEFAULT_RULES[k])
        if not whole(v) or v < minimum:
            err(f"crate.yaml: rules.{k} should be a whole number, {minimum} or more")
    if not isinstance(rules.get("test_needs_bench", False), bool):
        err("crate.yaml: rules.test_needs_bench should be true or false")
    try:
        for msg in disclaimer.problems(disclaimer.read(kit.root)) if (kit.root / "kit" / "disclaimer.yaml").exists() else []:
            err(msg)
    except ValueError as x:
        err(str(x))
    if not isinstance(c.get("licenses", {}) or {}, dict):
        err("crate.yaml: licenses should be {code: MIT, content: CC-BY-SA-4.0}")
    R = kit.rules
    if not isinstance(R["markup_chars"], str) or not R["markup_chars"]:
        err("crate.yaml: rules.markup_chars should be a string of characters, like '<>`'")
    for k in ("who", "unit_fields", "page_fields", "quoted_for", "no_markup"):
        if not a_list(R[k]):
            err(f"crate.yaml: rules.{k} should be a list")
    if R["feature_kinds"] is not None and not a_list(R["feature_kinds"]):
        err("crate.yaml: rules.feature_kinds should be a list")
    if R["feature_paths"] not in (None, False, "always", "built"):
        err("crate.yaml: rules.feature_paths should be always or built")
    if not a_list(c.get("checks", []) or []):
        err("crate.yaml: checks should be a list of files")
    P = kit.parts
    if P.get("_bad"):
        err("parts.yaml: should be a mapping with currency, stores and " + U.list_key)
    if not isinstance(P.get("stores") or {}, dict) or not all(isinstance(v, dict) for v in (P.get("stores") or {}).values()):
        err("parts.yaml: stores should map each store's key to {name, days}")
    pu = P.get(U.list_key) or []
    if not a_list(pu) or not all(isinstance(x, dict) for x in pu):
        err(f"parts.yaml: {U.list_key} should be a list of {{{U.key}: N, name, rows}}")
    else:
        for x in pu:
            if "rows" not in x:
                err(f"parts.yaml: {U.key} {x.get(U.key)!r} needs rows (a list of parts; [] if none)")
            rows = x.get("rows") or []
            if not a_list(rows) or not all(isinstance(r, dict) for r in rows):
                err(f"parts.yaml: {U.key} {x.get(U.key)!r} rows should be a list of parts")
    for who, items in (("parts.yaml", kit.parts_units), ("kit/" + U.list_key, kit.units), ("features.yaml", kit.features),
                       ("bench.yaml", kit.bench)):
        for x in items if a_list(items) else []:
            if isinstance(x, dict) and isinstance(x.get(U.key), (list, dict)):
                err(f"{who}: {U.key} should be a whole number, not a list or mapping")
    for pm in kit.parts_units if a_list(kit.parts_units) else []:
        for r in (pm.get("rows") or []) if isinstance(pm, dict) and a_list(pm.get("rows") or []) else []:
            if isinstance(r, dict) and ("id" in r and not isinstance(r["id"], str) or isinstance(r.get("store"), (list, dict))):
                err(f"parts.yaml: part {r.get('id')!r} should have an id and a store that are plain text")
    for name, items in (("features.yaml", kit.features), ("bench.yaml", kit.bench), ("ranks.yaml", kit.ranks)):
        if not a_list(items) or not all(isinstance(x, dict) for x in items):
            err(f"{name}: should be a list of entries, each a mapping")
    for m in kit.units:
        if m.get("_bad"):
            err(f"{m['_file']}: should be a mapping of fields, like name: ...")
            continue
        g = m.get("guide", {}) or {}
        if not isinstance(g, dict):
            err(f"{m['_file']}: guide should be a mapping with status and steps")
        elif not a_list(g.get("steps") or []) or not all(isinstance(st, dict) for st in g.get("steps") or []):
            err(f"{m['_file']}: guide steps should be a list of steps")
        if not isinstance(m.get("page", {}) or {}, dict):
            err(f"{m['_file']}: page should be a mapping")
        if not a_list(m.get("features", []) or []):
            err(f"{m['_file']}: features should be a list")


# ---------- the check ----------

def crate_checks(kit: Kit, err) -> list:
    """The check(kit, err, warn) functions named in kit/crate.yaml `checks:` (files relative to the crate's root)."""
    out = []
    for rel in kit.crate.get("checks") or []:
        path = kit.root / rel
        if not path.exists():
            err(f"crate.yaml: checks lists {rel}, which isn't in the repo")
            continue
        spec = importlib.util.spec_from_file_location(f"crate_check_{path.stem}", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        out.append(mod.check)
    return out


def run(root: Path | str = ".", today: date | None = None, checks: list | None = None) -> tuple[list[str], list[str], dict]:
    """All the shared rules, then the crate's own: `checks` if given (functions), else those crate.yaml names."""
    kit = root if isinstance(root, Kit) else load(root)
    errors: list[str] = []
    warnings: list[str] = []
    err, warn = errors.append, warnings.append
    today = today or date.today()
    shape(kit, err)
    if errors:                    # the rules below trust the shape; fix it first
        return errors, warnings, {}
    R, U = kit.rules, kit.unit
    word, key = U.name.lower(), U.key
    if not (kit.root / "kit" / "features.yaml").exists():
        err("kit/features.yaml is missing; every crate lists what it promises, even if that's an empty list")
    count = R["count"]
    n_of = kit.n

    # crate.yaml: what the hub and every page say about the crate
    c = kit.crate
    if not c:
        err("kit/crate.yaml is missing; it names the crate, its unit, ages, status and licenses")
    else:
        if c.get("spec") != SPEC:
            err(f"crate.yaml: spec is {c.get('spec')!r}; this opencrate understands spec {SPEC}")
        for k in ("name", "slug", "repo", "pitch", "ages", "status", "maintainer", "accent", "data"):
            if not c.get(k):
                err(f"crate.yaml: needs {k}")
        if c.get("status") and c["status"] not in CRATE_STATUS:
            err(f"crate.yaml: status should be {one_of(CRATE_STATUS)}")
        if c.get("accent") and not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(c["accent"])):
            err("crate.yaml: accent should be a hex color like #B83E0C")
        if c.get("slug") and not re.fullmatch(r"[a-z0-9-]+", str(c["slug"])):
            err("crate.yaml: slug should be lowercase letters, digits and dashes")
        lic = c.get("licenses") or {}
        if not lic.get("code") or not lic.get("content"):
            err("crate.yaml: licenses needs code and content")
        elif lic["content"] not in OPEN_CONTENT:
            err(f"crate.yaml: content license {lic['content']} isn't one of {', '.join(OPEN_CONTENT)} "
                "(no NonCommercial or NoDerivatives: anyone can use, change and share a crate)")
        for k in ("site", "url"):
            if c.get(k) is not None and not str(c[k]).startswith("https://"):
                err(f"crate.yaml: {k} should start with https://")
        if not whole(count) or count < 1:
            err("crate.yaml: rules.count should be a whole number of units")
            count = 12

    # bench tests: pytest functions in bench/, and checks on a real build in kit/bench.yaml
    tests = pytest_bench(kit.root)
    bench: dict[str, dict] = {}
    for b in kit.bench:
        bid = b.get("id", "?")
        if bid in bench or bid in tests:
            err(f"bench.yaml: test {bid} is listed twice")
        bench[bid] = b
        if not whole(b.get(key)):
            err(f"bench.yaml: {bid} needs the {word} it belongs to")
        if b.get("status") not in BENCH_STATUS:
            err(f"bench.yaml: {bid} status should be {one_of(BENCH_STATUS)}")
        elif b["status"] != "open" and not b.get("result"):
            err(f"bench.yaml: {bid} is {b['status']}; say what was found in result")
        if not b.get("title") or not b.get("what"):
            err(f"bench.yaml: {bid} needs a title and what to test")

    def bench_ok(name: str, where: str, ready: bool | None):
        """A named bench test exists; a guide step also needs it passed (an error once the guide is ready)."""
        if name in tests:
            return
        if name not in bench:
            err(f"{where}: names bench test {name}, which neither bench/ (pytest) nor kit/bench.yaml has")
        elif ready is not None and bench[name].get("status") != "passed":
            (err if ready else warn)(f"{where}: relies on bench test {name}, which hasn't passed yet")

    # parts: unique ids, real prices, fresh quotes, known stores
    stores = kit.parts.get("stores") or {}
    if not kit.parts.get("currency"):
        err("parts.yaml: needs a currency, like USD")
    part_unit: dict[str, int] = {}
    part_bench: dict[str, list] = {}
    feature_rows: list[tuple[str, int]] = []
    for pm in kit.parts_units:
        n = n_of(pm)
        for row in pm.get("rows") or []:
            if "feature" in row:
                if "id" in row:
                    err(f"parts.yaml: a row that names a feature can't also be a part ({row['id']})")
                for k, url in links(row):
                    if link_is_list(url):
                        err(f"parts.yaml: feature row {row['feature']} {k} should be one https:// link, not a list")
                    elif not str(url).startswith("https://"):
                        err(f"parts.yaml: feature row {row['feature']} {k} should start with https://")
                feature_rows.append((row["feature"], n))
                continue
            pid = row.get("id", "?")
            if pid in part_unit:
                err(f"parts.yaml: part id {pid} is used twice")
            if whole(n) and not str(pid).startswith(f"{U.id(n)}-"):
                err(f"parts.yaml: {pid} is listed under {word} {n}; ids start with {U.id(n)}-")
            part_unit[pid] = n               # a part arrives with its own unit's box; buy_with only changes the order
            if row.get("kind") not in ROW_KINDS:
                err(f"parts.yaml: {pid} kind should be {one_of(ROW_KINDS)}; without it the part counts nowhere")
            for k in ("name", "model"):
                if not isinstance(row.get(k), str) or (k == "name" and not row[k]):
                    err(f"parts.yaml: {pid} needs a {k}" + (" ('' if there's none)" if k == "model" else ""))
            for k, url in links(row):
                if link_is_list(url):
                    err(f"parts.yaml: {pid} {k} should be one https:// link, not a list")
                elif not str(url).startswith("https://"):
                    err(f"parts.yaml: {pid} {k} should start with https://")
            bw = row.get("buy_with")
            if bw is not None and not (whole(bw) and whole(n) and 1 <= bw < n):
                err(f"parts.yaml: {pid} is bought with {word} {bw!r}; that has to be an earlier {word}")
            if row.get("store") not in stores:             # shape() made sure it's text
                err(f"parts.yaml: {pid} comes from store {row.get('store')!r}, which the stores list doesn't have")
            price = row.get("price")
            if not isinstance(price, (int, float)) or isinstance(price, bool) or not math.isfinite(price) or price < 0:
                err(f"parts.yaml: {pid} has no price")
            ps = row.get("price_status")
            if ps not in PRICE_STATUS:
                err(f"parts.yaml: {pid} price_status should be {one_of(PRICE_STATUS)}")
            q = row.get("quoted")
            if ps in R["quoted_for"] and not q:
                err(f"parts.yaml: {pid} is marked {ps} but has no quoted date")
            if q:
                try:
                    when = date.fromisoformat(str(q))
                except ValueError:
                    err(f"parts.yaml: {pid} quoted date {q!r} should look like 2026-11-24")
                else:
                    if (today - when).days > R["stale_days"]:
                        warn(f"parts.yaml: {pid} price was quoted {q}, more than {R['stale_days']} days ago")
            if not a_list(row.get("bench", [])) or not all(isinstance(b, str) for b in row.get("bench", [])):
                err(f"parts.yaml: {pid} bench should be a list of test names, like [camera]")
            else:
                if ps == "test" and R["test_needs_bench"] and not row.get("bench"):
                    err(f"parts.yaml: {pid}'s fit is still being tested; name the bench test that will prove it")
                for b in row.get("bench", []):
                    bench_ok(b, f"parts.yaml: {pid}", None)
                part_bench[pid] = list(row.get("bench") or [])
            days = row.get("days")
            if days is not None and not (a_list(days) and len(days) == 2 and all(whole(d) for d in days) and 0 <= days[0] <= days[1]):
                err(f"parts.yaml: {pid} days should be [fewest, most]")

    for skey, st in stores.items():
        if not st or not st.get("name"):
            err(f"parts.yaml: store {skey} needs a name")
            continue
        if st.get("url") is not None and not str(st["url"]).startswith("https://"):
            err(f"parts.yaml: store {skey} url should start with https://")
        days = st.get("days")
        if not (a_list(days) and len(days) == 2 and all(whole(d) for d in days) and 0 <= days[0] <= days[1]):
            err(f"parts.yaml: store {skey} needs days as [fewest, most]")

    # features: unique ids, known status; parts rows point at real features of the same unit
    fmap: dict[str, dict] = {}
    for f in kit.features:
        fid = f.get("id", "?")
        if not isinstance(f.get("id"), str) or not f["id"]:
            err(f"features.yaml: a feature needs an id (box {f.get(key)!r})")
        if fid in fmap:
            err(f"features.yaml: {fid} is listed twice")
        if f.get("status") not in STATUS:
            err(f"features.yaml: {fid} has unknown status {f.get('status')}")
        if R["feature_kinds"] is not None and f.get("kind") not in R["feature_kinds"]:
            err(f"features.yaml: {fid} kind should be {one_of(R['feature_kinds'])}")
        fp = R["feature_paths"]
        if not f.get("path") and (fp == "always" or (fp == "built" and f.get("status") not in (None, "planned"))):
            err(f"features.yaml: {fid} needs a path, where its file " + ("will live" if fp == "always" else "lives"))
        if f.get("path"):
            target = (kit.root / str(f["path"])).resolve()
            if not target.is_relative_to(kit.root.resolve()):
                err(f"features.yaml: {fid} path {f['path']} is outside the repo")
            elif f.get("status") != "planned" and not target.exists():
                err(f"features.yaml: {fid} is marked {f.get('status')} but {f['path']} isn't in the repo")
        fmap[fid] = f
        for k, url in links({k: x for k, x in f.items() if not k.startswith("_")}):
            if link_is_list(url):
                err(f"features.yaml: {fid} {k} should be one https:// link, not a list")
            elif not str(url).startswith("https://"):
                err(f"features.yaml: {fid} {k} should start with https://")
    for fid, n in feature_rows:
        if fid not in fmap:
            err(f"parts.yaml: row points at feature {fid}, which features.yaml doesn't have")
        elif n_of(fmap[fid]) != n:
            err(f"parts.yaml: {word} {n} lists feature {fid}, which features.yaml puts in {word} {n_of(fmap[fid])}")

    # every unit has one parts-list entry and one file, named the same way in both
    names = {n_of(m): m.get("name") for m in kit.units}
    for pm in kit.parts_units:
        if n_of(pm) in names and pm.get("name") != names[n_of(pm)]:
            err(f"parts.yaml: {word} {n_of(pm)} is called {pm.get('name')!r}, but its {word} file calls it {names[n_of(pm)]!r}")
    def counted(v):
        return v if whole(v) else None                   # True == 1 in Python; a boolean is never a unit number
    listed = [counted(n_of(pm)) for pm in kit.parts_units]
    numbers = [counted(n_of(m)) for m in kit.units]
    for n in range(1, count + 1):
        if listed.count(n) != 1:
            err(f"parts.yaml: {word} {n} should be listed once, not {listed.count(n)} times")
        if numbers.count(n) == 0:
            err(f"kit/{U.list_key}: no file for {word} {n}")
        elif numbers.count(n) > 1:
            err(f"kit/{U.list_key}: {word} {n} has {numbers.count(n)} files")
    bad = []
    for n in [n_of(f) for f in kit.features] + [n_of(x) for x in kit.parts_units + kit.units + kit.bench]:
        if (not whole(n) or not 1 <= n <= count) and repr(n) not in bad:
            bad.append(repr(n))
            err(f"{word} {n!r} isn't a whole number from 1 to {count}")

    # ranks (optional): each unit's rank is the one whose range holds it
    if kit.ranks:
        rank_of: dict[int, str] = {}
        for r in kit.ranks:
            first, last = r.get("first"), r.get("last")
            if not (r.get("name") and whole(first) and whole(last) and 1 <= first <= last <= count):
                err(f"ranks.yaml: {r.get('name')!r} needs a name and first <= last within 1-{count}")
                continue
            if r.get("color") is not None and not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(r["color"])):
                err(f"ranks.yaml: {r['name']!r} color should be a hex color like #1F6F8B")
            for n in range(first, last + 1):
                if n in rank_of:
                    err(f"ranks.yaml: {word} {n} is in both {rank_of[n]!r} and {r['name']!r}")
                rank_of[n] = r["name"]
        for n in range(1, count + 1):
            if n not in rank_of:
                err(f"ranks.yaml: no rank holds {word} {n}")
        for m in kit.units:
            if "rank" in m and m["rank"] != rank_of.get(n_of(m)):
                err(f"{m['_file']}: rank is {m['rank']!r}, but kit/ranks.yaml puts {word} {n_of(m)} in {rank_of.get(n_of(m))!r}")

    # units and their guide steps
    seen_steps: set[str] = set()
    for m in kit.units:
        n, where = n_of(m), m["_file"]
        if not whole(n):
            continue
        for k in R["unit_fields"]:
            if not m.get(k):
                err(f"{where}: needs {k}")
        if m.get("color") is not None and not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(m["color"])):
            err(f"{where}: color should be a hex color like #6B4FA0")
        page = m.get("page") or {}
        for k in R["page_fields"]:
            if not page.get(k):
                err(f"{where}: page needs {k} (the pages show it)")
        for fid in m.get("features") or []:
            if fid not in fmap:
                err(f"{where}: lists feature {fid}, which features.yaml doesn't have")
            elif n_of(fmap[fid]) != n:
                err(f"{where}: lists {fid}, which features.yaml puts in {word} {n_of(fmap[fid])}")
        for fid in sorted({fid for fid, f in fmap.items() if n_of(f) == n} - set(m.get("features") or [])):
            err(f"{where}: features.yaml gives this {word} {fid}, but the {word} file doesn't list it")
        guide = m.get("guide") or {}
        status = guide.get("status")
        ready = status == "ready"
        if status not in GUIDE_STATUS:
            err(f"{where}: guide status should be {one_of(GUIDE_STATUS)}")
        steps = guide.get("steps") or []
        if status in ("draft", "ready") and not steps:
            err(f"{where}: guide is marked {status} but has no steps")
        used: set[str] = set()
        for st in steps:
            sid = str(st.get("id", "?"))
            if sid in seen_steps:
                err(f"{where}: step id {sid} is used twice")
            seen_steps.add(sid)
            if not sid.startswith(f"{U.id(n)}-s"):
                err(f"{where}: step id {sid} should start with {U.id(n)}-s")
            for k in ("title", "who", "minutes", "text", "check"):
                if not st.get(k):
                    err(f"{where} {sid}: missing {k}")
            if st.get("minutes") and not (whole(st["minutes"]) and st["minutes"] > 0):
                err(f"{where} {sid}: minutes should be a whole number")
            if st.get("who") and st["who"] not in R["who"]:
                err(f"{where} {sid}: who should be {one_of(R['who'])}")
            lists = {}
            for k in ("parts", "features", "bench"):
                v = st.get(k, [])
                if not a_list(v):
                    err(f"{where} {sid}: {k} should be a list")
                    v = []
                if not all(isinstance(x, str) for x in v):
                    err(f"{where} {sid}: {k} should be a list of names (text)")
                    v = [x for x in v if isinstance(x, str)]
                lists[k] = v
            for pid in lists["parts"]:
                if pid not in part_unit:
                    err(f"{where} {sid}: uses part {pid}, which parts.yaml doesn't have")
                elif whole(part_unit[pid]) and part_unit[pid] > n:
                    err(f"{where} {sid}: uses {pid}, which doesn't arrive until {word} {part_unit[pid]}")
                for t in part_bench.get(pid, []):
                    if t not in tests and t in bench and bench[t].get("status") != "passed":
                        (err if ready else warn)(f"{where} {sid}: uses {pid}, whose bench test {t} hasn't passed yet")
                used.add(pid)
            for fid in lists["features"]:
                if fid not in fmap:
                    err(f"{where} {sid}: mentions feature {fid}, which features.yaml doesn't have")
                elif whole(n_of(fmap[fid])) and n_of(fmap[fid]) > n:
                    err(f"{where} {sid}: mentions {fid}, which doesn't arrive until {word} {n_of(fmap[fid])}")
                elif fmap[fid].get("status") == "planned":
                    (err if ready else warn)(f"{where} {sid}: the guide relies on {fid}, which is still planned")
            for t in lists["bench"]:
                bench_ok(t, f"{where} {sid}", ready)
            if st.get("verify"):
                (err if ready else warn)(f"{where} {sid}: still to verify: {st['verify']}")
        if steps:
            box = {r["id"] for pm in kit.parts_units if n_of(pm) == n for r in pm.get("rows") or []
                   if "id" in r and r.get("kind") == "part"}
            for pid in sorted(box - used):
                err(f"{where}: part {pid} is in the box but no guide step uses it")

        for k, url in links({k: x for k, x in m.items() if not k.startswith("_")}):
            if link_is_list(url):
                err(f"{where}: {k} should be one https:// link, not a list")
            elif not str(url).startswith("https://"):
                err(f"{where}: {k} should be an https:// link")

        # kit text is shown on pages as HTML: plain words only, never markup
        bad = "[" + re.escape(R["markup_chars"]) + r"]|&\w+;|&#"
        for text in strings({k: m.get(k) for k in R["no_markup"]}):
            if re.search(bad, text):
                err(f"{where}: page text has markup ({text[:40]!r}); the pages show kit text as HTML, so use plain words")

    counts = {"parts": len(part_unit), "features": len(fmap), "built": sum(f.get("status") != "planned" for f in fmap.values()),
              "steps": len(seen_steps), "bench": len(tests) + len(bench)}

    # the crate's own rules
    for fn in (crate_checks(kit, err) if checks is None else checks):
        extra = fn(kit, err, warn)
        if isinstance(extra, dict):
            counts.update(extra)
    return errors, warnings, counts


def report(errors, warnings, counts) -> str:
    lines = [f"warning: {w}" for w in warnings] + [f"ERROR: {e}" for e in errors]
    summary = ", ".join(f"{v} {k}" for k, v in counts.items())
    lines.append(f"\n{len(errors)} errors, {len(warnings)} warnings. {summary}.")
    return "\n".join(lines)
