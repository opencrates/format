"""Every rule in SPEC.md: break a fresh starter crate in exactly that way and check the error (or warning) appears."""
import re
import subprocess

import pytest

from conftest import TODAY, edit
from opencrate.check import run

STEP = {"id": "b01-s01", "title": "Open the box", "who": "together", "minutes": 5,
        "parts": ["b01-example"], "text": "Lay it all out.", "check": "Everything is there."}


def errors(c):
    return run(c, today=TODAY)[0]


def warnings(c):
    return run(c, today=TODAY)[1]


def has(msgs, pattern):
    assert any(re.search(pattern, m) for m in msgs), f"expected /{pattern}/ in {msgs}"


def box1(c):
    return c / "kit/boxes/01-box-1.yaml"


def parts(c):
    return c / "kit/parts.yaml"


def row(d, n=1):
    return d["boxes"][n - 1]["rows"][0]


def with_step(c, **over):
    edit(box1(c), lambda d: d["guide"].update(status="draft", steps=[{**STEP, **over}]))


def test_starter_passes(crate):
    e, w, counts = run(crate, today=TODAY)
    assert e == [] and w == []
    assert counts["parts"] == 1


# ---------- crate.yaml ----------

@pytest.mark.parametrize("key", ["name", "slug", "repo", "pitch", "ages", "status", "maintainer", "accent", "data"])
def test_crate_needs(crate, key):
    edit(crate / "kit/crate.yaml", lambda d: d.pop(key))
    has(errors(crate), f"crate.yaml: needs {key}")


@pytest.mark.parametrize("key,value,pattern", [
    ("spec", 2, "understands spec 1"),
    ("status", "shipping", "status should be idea, in-design or live"),
    ("accent", "red", "accent should be a hex color"),
    ("slug", "Test Crate", "slug should be lowercase"),
    ("site", "http://example.org", "site should start with https://"),
    ("licenses", {"code": "MIT", "content": "CC-BY-NC-4.0"}, "NonCommercial"),
    ("licenses", {"code": "MIT"}, "licenses needs code and content"),
])
def test_crate_fields(crate, key, value, pattern):
    edit(crate / "kit/crate.yaml", lambda d: d.update({key: value}))
    has(errors(crate), pattern)


def test_missing_crate_yaml(crate):
    (crate / "kit/crate.yaml").unlink()
    has(errors(crate), "kit/crate.yaml is missing")


def test_unit_count_rule(crate):
    edit(crate / "kit/crate.yaml", lambda d: d["rules"].update(count=0))
    has(errors(crate), "rules.count should be a whole number")


# ---------- parts ----------

@pytest.mark.parametrize("key,value,pattern", [
    ("id", "b02-example", "listed under box 1; ids start with b01-"),
    ("kind", "box", "kind should be part, optional or shipping; without it the part counts nowhere"),
    ("kind", None, "counts nowhere"),
    ("name", "", "needs a name"),
    ("model", None, "needs a model"),
    ("link", "javascript:alert(1)", "link should start with https://"),
    ("buy_with", 3, "bought with box 3; that has to be an earlier box"),
    ("store", "moon", "store 'moon', which the stores list doesn't have"),
    ("price", None, "has no price"),
    ("price", -1, "has no price"),
    ("price", True, "has no price"),
    ("price_status", "confirmed", "price_status should be ok, test or est"),
    ("bench", "camera", "bench should be a list"),
    ("bench", ["ghost"], "names bench test ghost, which neither"),
    ("days", [5, 2], "days should be \\[fewest, most\\]"),
    ("quoted", "last tuesday", "quoted date 'last tuesday' should look like"),
])
def test_part_rows(crate, key, value, pattern):
    edit(parts(crate), lambda d: row(d).update({key: value}))
    has(errors(crate), pattern)


def test_part_ids_unique(crate):
    edit(parts(crate), lambda d: d["boxes"][0]["rows"].append(dict(row(d))))
    has(errors(crate), "part id b01-example is used twice")


def test_ok_price_needs_quoted_date(crate):
    edit(parts(crate), lambda d: row(d).update(price_status="ok"))
    has(errors(crate), "marked ok but has no quoted date")


def test_quoted_for_is_configurable(crate):
    edit(crate / "kit/crate.yaml", lambda d: d["rules"].update(quoted_for=["ok", "test"]))
    edit(parts(crate), lambda d: row(d).update(price_status="test"))
    has(errors(crate), "marked test but has no quoted date")


def test_stale_quote_warns(crate):
    edit(parts(crate), lambda d: row(d).update(price_status="ok", quoted="2026-09-01"))
    assert errors(crate) == []
    has(warnings(crate), "quoted 2026-09-01, more than 60 days ago")


def test_stale_quote_warns_for_every_status_with_a_date(crate):
    for status in ("test", "est"):
        edit(parts(crate), lambda d: row(d).update(price_status=status, quoted="2026-09-01"))
        has(warnings(crate), "quoted 2026-09-01, more than 60 days ago")


def test_test_part_needs_bench_when_asked(crate):
    edit(crate / "kit/crate.yaml", lambda d: d["rules"].update(test_needs_bench=True))
    edit(parts(crate), lambda d: row(d).update(price_status="test"))
    has(errors(crate), "fit is still being tested; name the bench test")


def test_currency_required(crate):
    edit(parts(crate), lambda d: d.pop("currency"))
    has(errors(crate), "needs a currency")


@pytest.mark.parametrize("store,pattern", [
    ({"days": [1, 2]}, "store online needs a name"),
    ({"name": "X", "days": [3, 1]}, "store online needs days"),
    ({"name": "X", "days": [1]}, "store online needs days"),
    ({"name": "X", "days": [1, 2], "url": "http://x"}, "store online url should start with https://"),
])
def test_stores(crate, store, pattern):
    edit(parts(crate), lambda d: d["stores"].update(online=store))
    has(errors(crate), pattern)


@pytest.mark.parametrize("change,pattern", [
    (lambda d: d["boxes"].pop(4), "box 5 should be listed once, not 0 times"),
    (lambda d: d["boxes"].append({"box": 5, "name": "Box 5", "rows": []}), "box 5 should be listed once, not 2 times"),
    (lambda d: d["boxes"][0].update(name="Other"), "box 1 is called 'Other', but its box file calls it 'Box 1'"),
    (lambda d: d["boxes"].append({"box": 13, "name": "Box 13", "rows": []}), "box 13 isn't a whole number from 1 to 12"),
])
def test_parts_list_covers_every_unit(crate, change, pattern):
    edit(parts(crate), change)
    has(errors(crate), pattern)


# ---------- unit files ----------

def test_unit_file_missing(crate):
    box1(crate).unlink()
    has(errors(crate), "kit/boxes: no file for box 1")


def test_unit_file_twice(crate):
    (crate / "kit/boxes/01-again.yaml").write_text(box1(crate).read_text())
    has(errors(crate), "box 1 has 2 files")


@pytest.mark.parametrize("rule,value,change,pattern", [
    ("unit_fields", ["color"], lambda d: None, "01-box-1.yaml: needs color"),
    ("page_fields", ["tile"], lambda d: None, "page needs tile"),
    ("no_markup", ["page"], lambda d: d["page"].update(pitch="<b>hi</b>"), "page text has markup"),
    ("no_markup", ["page"], lambda d: d["page"].update(pitch="fish &amp; chips"), "page text has markup"),
    ("markup_chars", '<>"`', lambda d: d["page"].update(pitch='say "hi"'), "page text has markup"),
])
def test_unit_rules(crate, rule, value, change, pattern):
    edit(crate / "kit/crate.yaml", lambda d: d["rules"].update({rule: value}))
    edit(box1(crate), change)
    has(errors(crate), pattern)


def test_quotes_allowed_by_default(crate):
    edit(box1(crate), lambda d: d["page"].update(pitch='say "hi"'))
    assert errors(crate) == []


@pytest.mark.parametrize("change,pattern", [
    (lambda d: d.update(color="blue"), "color should be a hex color"),
    (lambda d: d["guide"].update(manual="http://example.org"), "guide.manual should be an https:// link"),
    (lambda d: d["page"].update(video="ftp://x"), "page.video should be an https:// link"),
    (lambda d: d["guide"].update(status="done"), "guide status should be not-written, draft or ready"),
    (lambda d: d["guide"].update(status="draft"), "guide is marked draft but has no steps"),
])
def test_unit_file(crate, change, pattern):
    edit(box1(crate), change)
    has(errors(crate), pattern)


# ---------- guide steps ----------

def test_a_good_step_passes(crate):
    with_step(crate)
    assert errors(crate) == []


@pytest.mark.parametrize("over,pattern", [
    ({"id": "b02-s01"}, "step id b02-s01 should start with b01-s"),
    ({"title": ""}, "b01-s01: missing title"),
    ({"check": None}, "b01-s01: missing check"),
    ({"minutes": 2.5}, "minutes should be a whole number"),
    ({"who": "dog"}, "who should be kid, grown-up, grown-up helps or together"),
    ({"parts": "b01-example"}, "parts should be a list"),
    ({"parts": ["b01-example", "b01-ghost"]}, "uses part b01-ghost, which parts.yaml doesn't have"),
    ({"parts": []}, "part b01-example is in the box but no guide step uses it"),
    ({"features": ["teleporter"]}, "mentions feature teleporter"),
    ({"bench": ["ghost"]}, "names bench test ghost"),
])
def test_step_rules(crate, over, pattern):
    with_step(crate, **over)
    has(errors(crate), pattern)


def test_step_ids_unique(crate):
    edit(box1(crate), lambda d: d["guide"].update(status="draft", steps=[STEP, STEP]))
    has(errors(crate), "step id b01-s01 is used twice")


def test_part_from_a_later_unit(crate):
    edit(parts(crate), lambda d: d["boxes"][1]["rows"].append({**row(d), "id": "b02-later"}))
    with_step(crate, parts=["b01-example", "b02-later"])
    has(errors(crate), "uses b02-later, which doesn't arrive until box 2")


def test_verify_warns_in_draft_and_fails_when_ready(crate):
    with_step(crate, verify="Not tried on a real build")
    assert errors(crate) == []
    has(warnings(crate), "still to verify: Not tried")
    edit(box1(crate), lambda d: d["guide"].update(status="ready"))
    has(errors(crate), "still to verify")


# ---------- features ----------

def add_feature(c, **f):
    edit(c / "kit/features.yaml", lambda d: d["features"].append({"id": "glow", "box": 1, "title": "It glows",
                                                                 "status": "planned", **f}))
    edit(box1(c), lambda d: d["features"].append("glow"))


def test_feature_passes(crate):
    add_feature(crate)
    assert errors(crate) == []


@pytest.mark.parametrize("f,pattern", [
    ({"status": "done"}, "glow has unknown status done"),
    ({"status": "built", "path": "glow.py"}, "glow is marked built but glow.py isn't in the repo"),
    ({"box": 2}, "lists glow, which features.yaml puts in box 2"),
])
def test_feature_rules(crate, f, pattern):
    add_feature(crate, **f)
    has(errors(crate), pattern)


def test_feature_kinds_and_paths(crate):
    edit(crate / "kit/crate.yaml", lambda d: d["rules"].update(feature_kinds=["firmware"], feature_paths="always"))
    add_feature(crate)
    has(errors(crate), "glow kind should be firmware")
    has(errors(crate), "glow needs a path, where its file will live")


def test_feature_paths_when_built(crate):
    edit(crate / "kit/crate.yaml", lambda d: d["rules"].update(feature_paths="built"))
    add_feature(crate)
    assert errors(crate) == []
    edit(crate / "kit/features.yaml", lambda d: d["features"][0].update(status="built"))
    has(errors(crate), "glow needs a path, where its file lives")
    (crate / "glow.py").write_text("")
    edit(crate / "kit/features.yaml", lambda d: d["features"][0].update(path="glow.py"))
    assert errors(crate) == []


def test_feature_listed_twice(crate):
    add_feature(crate)
    edit(crate / "kit/features.yaml", lambda d: d["features"].append(dict(d["features"][0])))
    has(errors(crate), "glow is listed twice")


def test_unit_file_missing_its_feature(crate):
    add_feature(crate)
    edit(box1(crate), lambda d: d["features"].clear())
    has(errors(crate), "features.yaml gives this box glow, but the box file doesn't list it")


def test_parts_feature_row(crate):
    add_feature(crate)
    edit(parts(crate), lambda d: d["boxes"][1]["rows"].append({"feature": "glow"}))
    has(errors(crate), "box 2 lists feature glow, which features.yaml puts in box 1")
    edit(parts(crate), lambda d: d["boxes"][1]["rows"].__setitem__(0, {"feature": "ghost"}))
    has(errors(crate), "row points at feature ghost")


def test_step_relies_on_planned_or_later_feature(crate):
    add_feature(crate)
    with_step(crate, features=["glow"])
    has(warnings(crate), "relies on glow, which is still planned")
    edit(box1(crate), lambda d: d["guide"].update(status="ready"))
    has(errors(crate), "relies on glow, which is still planned")
    edit(crate / "kit/features.yaml", lambda d: d["features"][0].update(box=2))
    has(errors(crate), "mentions glow, which doesn't arrive until box 2")


# ---------- bench tests ----------

def bench_yaml(c, **b):
    (c / "kit/bench.yaml").write_text("")
    edit(c / "kit/bench.yaml", lambda d: None)
    import yaml
    (c / "kit/bench.yaml").write_text(yaml.safe_dump({"tests": [{"id": "fits", "box": 1, "title": "It fits",
                                                                 "what": "Put it in the case", "status": "open", **b}]}))


def test_bench_yaml_names_resolve(crate):
    bench_yaml(crate)
    with_step(crate, bench=["fits"])
    assert errors(crate) == []
    has(warnings(crate), "relies on bench test fits, which hasn't passed yet")
    edit(box1(crate), lambda d: d["guide"].update(status="ready"))
    has(errors(crate), "relies on bench test fits, which hasn't passed yet")


@pytest.mark.parametrize("b,pattern", [
    ({"status": "maybe"}, "fits status should be open, passed or failed"),
    ({"status": "passed"}, "fits is passed; say what was found in result"),
    ({"box": None}, "fits needs the box it belongs to"),
    ({"what": ""}, "fits needs a title and what to test"),
])
def test_bench_yaml_rules(crate, b, pattern):
    bench_yaml(crate, **b)
    has(errors(crate), pattern)


def test_pytest_bench_names_resolve(crate):
    (crate / "bench").mkdir()
    (crate / "bench/test_fit.py").write_text(
        "import pytest\n\ndef test_fits():\n    pass\n\n@pytest.mark.skip\ndef test_skipped():\n    pass\n\n"
        "class TestCase:\n    def test_in_class(self):\n        pass\n\nclass Helper:\n    def test_hidden(self):\n        pass\n")
    with_step(crate, bench=["test_fits", "test_in_class"])
    assert errors(crate) == []
    for name in ("test_skipped", "test_hidden"):
        with_step(crate, bench=[name])
        has(errors(crate), f"names bench test {name}")


def test_skipped_bench_file(crate):
    (crate / "bench").mkdir()
    (crate / "bench/test_off.py").write_text("import pytest\npytestmark = pytest.mark.skip\n\ndef test_off():\n    pass\n")
    with_step(crate, bench=["test_off"])
    has(errors(crate), "names bench test test_off")


# ---------- ranks ----------

def ranks(c, rs):
    import yaml
    (c / "kit/ranks.yaml").write_text(yaml.safe_dump({"ranks": rs}))


def test_ranks(crate):
    ranks(crate, [{"name": "Rookie", "first": 1, "last": 6}, {"name": "Pro", "first": 7, "last": 12, "color": "#123456"}])
    edit(box1(crate), lambda d: d.update(rank="Rookie"))
    assert errors(crate) == []
    edit(box1(crate), lambda d: d.update(rank="Pro"))
    has(errors(crate), "rank is 'Pro', but kit/ranks.yaml puts box 1 in 'Rookie'")


@pytest.mark.parametrize("rs,pattern", [
    ([{"name": "A", "first": 1, "last": 11}], "no rank holds box 12"),
    ([{"name": "A", "first": 1, "last": 12}, {"name": "B", "first": 12, "last": 12}], "box 12 is in both"),
    ([{"name": "A", "first": 6, "last": 1}], "'A' needs a name and first <= last"),
    ([{"name": "A", "first": 1, "last": 12, "color": "teal"}], "'A' color should be a hex color"),
])
def test_rank_rules(crate, rs, pattern):
    ranks(crate, rs)
    has(errors(crate), pattern)


# ---------- the crate's own rules ----------

def test_crate_checks_run_and_add_counts(crate):
    (crate / "tools").mkdir()
    (crate / "tools/mine.py").write_text("def check(kit, err, warn):\n    err('mine: nope')\n    warn('mine: hmm')\n"
                                         "    return {'widgets': 3}\n")
    edit(crate / "kit/crate.yaml", lambda d: d.update(checks=["tools/mine.py"]))
    e, w, counts = run(crate, today=TODAY)
    assert "mine: nope" in e and "mine: hmm" in w and counts["widgets"] == 3


def test_crate_checks_missing_file(crate):
    edit(crate / "kit/crate.yaml", lambda d: d.update(checks=["tools/gone.py"]))
    has(errors(crate), "checks lists tools/gone.py, which isn't in the repo")


def test_checks_argument_replaces_crate_yaml(crate):
    edit(crate / "kit/crate.yaml", lambda d: d.update(checks=["tools/gone.py"]))
    e, _, _ = run(crate, today=TODAY, checks=[lambda kit, err, warn: err("given")])
    assert e == ["given"]


# ---------- unit names ----------

def test_unit_name_sets_folder_keys_and_prefix(tmp_path):
    from opencrate.new import new
    c = new(tmp_path / "u", "Upgrader", unit="Upgrade", count=3, today=TODAY)
    assert (c / "kit/upgrades/01-upgrade-1.yaml").exists()
    e, _, counts = run(c, today=TODAY)
    assert e == [] and counts["parts"] == 1
    edit(c / "kit/parts.yaml", lambda d: d["upgrades"][0]["rows"][0].update(id="b01-x"))
    has(errors(c), "listed under upgrade 1; ids start with u01-")


def test_cli_check_exit_codes(crate):
    ok = subprocess.run(["opencrate", "check", str(crate)], capture_output=True, text=True)
    assert ok.returncode == 0 and "0 errors" in ok.stdout
    edit(parts(crate), lambda d: row(d).update(price=None))
    bad = subprocess.run(["opencrate", "check", str(crate)], capture_output=True, text=True)
    assert bad.returncode == 1 and "ERROR: parts.yaml: b01-example has no price" in bad.stdout


# ---------- wrong shapes are errors, never crashes ----------

@pytest.mark.parametrize("file,content,pattern", [
    ("kit/crate.yaml", "- a list\n", "should be a mapping of fields"),
    ("kit/crate.yaml", None, "unit should be \\{name: Box\\}"),
    ("kit/parts.yaml", "boxes: x\n", "boxes should be a list"),
    ("kit/parts.yaml", "- x\n", "parts.yaml: should be a mapping"),
    ("kit/features.yaml", "features: [x]\n", "features.yaml: should be a list of entries"),
    ("kit/bench.yaml", "tests: [x]\n", "bench.yaml: should be a list of entries"),
    ("kit/boxes/01-box-1.yaml", "- x\n", "01-box-1.yaml: should be a mapping"),
    ("kit/boxes/01-box-1.yaml", "box: 1\nname: Box 1\nguide: todo\n", "guide should be a mapping"),
    ("kit/boxes/01-box-1.yaml", "box: 1\nname: Box 1\nguide: {status: draft, steps: [x]}\n", "guide steps should be a list"),
])
def test_wrong_shapes(crate, file, content, pattern):
    if content is None:
        edit(crate / "kit/crate.yaml", lambda d: d.update(unit={"name": "Box", "colour": "x"}))
    else:
        (crate / file).write_text(content)
    has(errors(crate), pattern)


@pytest.mark.parametrize("change,pattern", [
    (lambda d: d.update(licenses="MIT"), "licenses should be"),
    (lambda d: d["rules"].update(markup_chars=""), "markup_chars should be a string"),
    (lambda d: d["rules"].update(feature_paths="sometimes"), "feature_paths should be always or built"),
    (lambda d: d.update(unit={"name": "Guide"}), "clashes with a field"),
    (lambda d: d.update(unit={"name": None}), "unit should be"),
])
def test_wrong_crate_options(crate, change, pattern):
    edit(crate / "kit/crate.yaml", change)
    has(errors(crate), pattern)


def test_rows_and_stores_shapes(crate):
    edit(parts(crate), lambda d: d["boxes"][0]["rows"].append("oops"))
    has(errors(crate), "box 1 rows should be a list of parts")
    edit(parts(crate), lambda d: (d["boxes"][0]["rows"].pop(), d["stores"].update(online="x")))
    has(errors(crate), "stores should map")


def test_nan_price(crate):
    edit(parts(crate), lambda d: row(d).update(price=float("nan")))
    has(errors(crate), "has no price")


def test_links_everywhere(crate):
    edit(parts(crate), lambda d: row(d).update(manual="http://x"))
    has(errors(crate), "b01-example manual should start with https://")
    edit(parts(crate), lambda d: row(d).pop("manual"))
    edit(box1(crate), lambda d: d["page"].update(video=["https://ok", "http://bad"]))
    has(errors(crate), "page.video should be one https:// link, not a list")
    edit(box1(crate), lambda d: d["page"].pop("video"))
    edit(parts(crate), lambda d: row(d).update(link=["https://ok"]))
    has(errors(crate), "b01-example link should be one https:// link, not a list")
    edit(parts(crate), lambda d: row(d).pop("link"))
    add_feature(crate, manual=["https://ok"])
    has(errors(crate), "glow manual should be one https:// link, not a list")


def test_feature_path_outside_repo(crate):
    add_feature(crate, status="built", path="../../../etc/passwd")
    has(errors(crate), "path ../../../etc/passwd is outside the repo")


def test_part_bought_early_does_not_arrive_early(crate):
    """buy_with only changes which order a part is bought in; the part still arrives with its own unit's box."""
    edit(parts(crate), lambda d: d["boxes"][2]["rows"].append({**row(d), "id": "b03-z", "buy_with": 1}))
    with_step(crate, parts=["b01-example", "b03-z"])
    has(errors(crate), "b03-z, which doesn't arrive until box 3")


# ---- found by the Codex review of the format ----

def test_boolean_unit_number_is_not_box_one(crate):
    edit(box1(crate), lambda d: d.update({"box": True}))
    has(errors(crate), "box True isn't a whole number")


def test_list_unit_number_is_reported_not_a_crash(crate):
    edit(box1(crate), lambda d: d.update({"box": [1]}))
    has(errors(crate), "box should be a whole number")


def test_a_part_that_is_also_a_feature_row_is_an_error_not_a_crash(crate):
    edit(parts(crate), lambda d: row(d).update({"feature": "clock", "price": "ten"}))
    has(errors(crate), "can't also be a part")


@pytest.mark.parametrize("field,value", [("store", ["online"]), ("id", ["b01-x"])])
def test_unhashable_part_fields_are_reported(crate, field, value):
    edit(parts(crate), lambda d: row(d).update({field: value}))
    has(errors(crate), "plain text")


@pytest.mark.parametrize("rule,value", [("stale_days", "60"), ("count", "12"), ("count", True), ("test_needs_bench", "yes")])
def test_rule_options_have_to_be_the_right_type(crate, rule, value):
    edit(crate / "kit/crate.yaml", lambda d: d.setdefault("rules", {}).update({rule: value}))
    has(errors(crate), f"rules.{rule} should be")


def test_missing_features_file_is_an_error(crate):
    (crate / "kit/features.yaml").unlink()
    has(errors(crate), "kit/features.yaml is missing")


def test_feature_links_have_to_be_https(crate):
    edit(crate / "kit/features.yaml", lambda d: (d["features"] or d.setdefault("features", [])).append(
        {"id": "f1", "box": 1, "status": "planned", "manual": "http://example.org"}))
    has(errors(crate), "f1 manual should start with https://")


def write_bench(c, body):
    (c / "bench").mkdir(exist_ok=True)
    (c / "bench/test_fit.py").write_text(body)
    with_step(c, bench=["test_fit"])


def test_skip_after_a_docstring_still_skips(crate):
    write_bench(crate, 'import pytest\n\ndef test_fit():\n    """doc"""\n    pytest.skip("no fixture")\n')
    has(errors(crate), "names bench test test_fit")


def test_a_skipped_test_class_is_skipped(crate):
    write_bench(crate, "import pytest\n\nclass TestFit:\n    pytestmark = pytest.mark.skip(reason='x')\n\n    def test_fit(self):\n        pass\n")
    has(errors(crate), "names bench test test_fit")


def test_a_unit_in_parts_yaml_needs_rows(crate):
    edit(parts(crate), lambda d: d["boxes"][0].pop("rows"))
    has(errors(crate), "needs rows")


def test_a_feature_needs_an_id(crate):
    edit(crate / "kit/features.yaml", lambda d: d["features"].append({"box": 1, "status": "planned"}))
    has(errors(crate), "a feature needs an id")


def test_ready_guide_cant_use_a_part_whose_bench_test_hasnt_passed(crate):
    bench_yaml(crate)
    edit(parts(crate), lambda d: row(d).update(bench=["fits"]))
    with_step(crate)
    has(warnings(crate), "b01-s01: uses b01-example, whose bench test fits hasn't passed yet")
    edit(box1(crate), lambda d: d["guide"].update(status="ready"))
    has(errors(crate), "uses b01-example, whose bench test fits hasn't passed yet")
    bench_yaml(crate, status="passed", result="It fits")
    assert errors(crate) == []


def test_nested_bench_names_are_reported_not_a_crash(crate):
    edit(parts(crate), lambda d: row(d).update(bench=[["fits"]]))
    has(errors(crate), "bench should be a list of test names")
    edit(parts(crate), lambda d: row(d).pop("bench"))
    with_step(crate, parts=[["b01-example"]], bench=[["x"]], features=[{"a": 1}])
    has(errors(crate), "parts should be a list of names")
    has(errors(crate), "bench should be a list of names")


def test_a_feature_row_has_to_keep_its_links_https_and_single(crate):
    add_feature(crate)
    edit(parts(crate), lambda d: d["boxes"][0]["rows"].append({"feature": "glow", "link": ["https://example.org"]}))
    has(errors(crate), "feature row glow link should be one https:// link, not a list")
    edit(parts(crate), lambda d: d["boxes"][0]["rows"][-1].update(link="http://example.org"))
    has(errors(crate), "feature row glow link should start with https://")
