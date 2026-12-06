"""crate.json, costs, the private-words scan, the starter and the HTML helpers."""
import json
import subprocess

import pytest

from conftest import TODAY, edit
from opencrate import load
from opencrate.card import card, status_line
from opencrate.cost import ahead, box_lead, box_rows, costs, unquoted_share, year_cost
from opencrate.html import e, escaped, first_sentence, issue_link, money, store_orders
from opencrate.new import new
from opencrate.privacy import scan


def add_rows(c):
    def f(d):
        d["stores"]["far"] = {"name": "Far Away", "days": [10, 20]}
        d["boxes"][0]["rows"] += [
            {"id": "b01-ship", "name": "Shipping", "model": "", "price": 5, "price_status": "est", "kind": "shipping", "store": "online"},
            {"id": "b01-extra", "name": "Extra", "model": "", "price": 99, "price_status": "est", "kind": "optional", "store": "online"},
            {"id": "b01-early", "name": "Early", "model": "", "price": 7, "price_status": "ok", "quoted": "2026-12-01",
             "kind": "part", "store": "far", "buy_with": None}]
        d["boxes"][0]["rows"][-1].pop("buy_with")
        d["boxes"][2]["rows"].append({"id": "b03-soon", "name": "Soon", "model": "", "price": 20, "price_status": "est",
                                      "kind": "part", "store": "far", "buy_with": 1})
    edit(c / "kit/parts.yaml", f)


def test_costs_count_parts_and_shipping_not_optional(crate):
    add_rows(crate)
    kit = load(crate)
    per = costs(kit)
    assert per[1] == 10 + 5 + 7 + 20          # its own parts and shipping, plus box 3's part bought with it
    assert per[3] == 0                         # already bought with box 1
    assert year_cost(kit) == 42
    assert [r["id"] for r in box_rows(kit, 1)][-1] == "b03-soon" and box_rows(kit, 1)[-1]["for_box"] == 3
    assert box_lead(box_rows(kit, 1), kit.parts["stores"]) == 20
    assert unquoted_share(kit) == pytest.approx(30 / 37)


@pytest.mark.parametrize("days,text", [(0, "nothing to order ahead"), (5, "order a week ahead"), (8, "order 2 weeks ahead")])
def test_ahead(days, text):
    assert ahead(days) == text


def test_store_orders_group_by_store(crate):
    add_rows(crate)
    kit = load(crate)
    orders = store_orders(box_rows(kit, 1), kit.parts["stores"])
    assert [o["key"] for o in orders] == ["online", "far"]
    assert orders[0]["subtotal"] == 15 and orders[0]["days"] == [2, 7]
    assert orders[1]["days"] == [10, 20]
    edit(crate / "kit/parts.yaml", lambda d: d["stores"]["far"].update(local=True))
    assert store_orders(box_rows(load(crate), 1), load(crate).parts["stores"])[1]["days"] is None


def test_card(crate):
    add_rows(crate)
    c = card(load(crate))
    assert c["name"] == "Test Crate" and c["year_cost"] == 42 and c["first_cost"] == 42 and c["currency"] == "USD"
    assert c["unit"] == {"name": "Box", "plural": "Boxes", "count": 12}
    assert c["repo"] == "https://github.com/someone/test-crate"
    assert c["status_line"] == "Early idea: parts researched, not built yet"
    json.dumps(c)


def test_status_line_from_guides(crate):
    edit(crate / "kit/crate.yaml", lambda d: d.update(status="live"))
    assert status_line(load(crate)) == "Boxes 1–12 under development"
    edit(crate / "kit/boxes/01-box-1.yaml", lambda d: d["guide"].update(status="draft"))
    edit(crate / "kit/boxes/02-box-2.yaml", lambda d: d["guide"].update(status="ready"))
    edit(crate / "kit/boxes/04-box-4.yaml", lambda d: d["guide"].update(status="draft"))
    assert status_line(load(crate)) == "Box 2 family-tested; Boxes 1 and 4 ready to try; boxes 3 and 5–12 under development"
    edit(crate / "kit/boxes/03-box-3.yaml", lambda d: d["guide"].update(status="ready"))
    edit(crate / "kit/boxes/06-box-6.yaml", lambda d: d["guide"].update(status="ready"))
    assert status_line(load(crate)).startswith("Boxes 2, 3 and 6 family-tested;")
    edit(crate / "kit/crate.yaml", lambda d: d.update(status_line="Say it my way"))
    assert status_line(load(crate)) == "Say it my way"


def git(c):
    subprocess.run(["git", "init", "-q"], cwd=c, check=True)


def test_scan_finds_private_words_in_repo_and_site(crate, tmp_path):
    git(crate)
    (crate / ".private-words").write_text("# a comment\nSecretville\n\n")
    assert scan(crate) == []
    (crate / "notes.md").write_text("We live in secretville.")
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text("<p>SECRETVILLE</p>")
    found = scan(crate, [site])
    assert ("notes.md", "secretville") in found and len(found) == 2
    (crate / ".gitignore").write_text((crate / ".gitignore").read_text() + "notes.md\n")
    assert len(scan(crate, [site])) == 1         # ignored files never get published


def test_scan_cli_masks_the_word(crate):
    git(crate)
    (crate / ".private-words").write_text("Secretville\n")
    (crate / "notes.md").write_text("secretville")
    r = subprocess.run(["opencrate", "scan", str(crate)], capture_output=True, text=True)
    assert r.returncode == 1 and "notes.md" in r.stdout and "ecretville" not in r.stdout


def test_no_private_words_file_means_nothing_to_find(crate):
    git(crate)
    assert scan(crate) == []


def test_new_refuses_a_folder_with_files(crate):
    with pytest.raises(FileExistsError):
        new(crate, "Again")


def test_new_cli_then_card_cli(tmp_path):
    dest = tmp_path / "rover"
    r = subprocess.run(["opencrate", "new", str(dest), "--name", "Rover Club", "--unit", "Build", "--count", "6"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert len(list((dest / "kit/builds").glob("*.yaml"))) == 6
    assert subprocess.run(["opencrate", "check", str(dest)], capture_output=True).returncode == 0
    out = tmp_path / "dist/crate.json"
    assert subprocess.run(["opencrate", "card", str(dest), "--out", str(out)]).returncode == 0
    assert json.loads(out.read_text())["slug"] == "rover-club"


def test_html_helpers():
    assert e('<a href="x">') == "&lt;a href=&quot;x&quot;&gt;"
    assert escaped({"a": ["<b>", 1]}) == {"a": ["&lt;b&gt;", 1]}
    assert money(1652.29) == "$1,652.29" and money(300.0) == "$300" and money(9.5, cents=False) == "$10"
    assert first_sentence("One. Two.") == "One."
    link = issue_link("o/r", "b01-s01", "Open", "v1", worked=False)
    assert link.startswith("https://github.com/o/r/issues/new?") and "feedback%2Cstuck" in link


def test_buy_with_null_still_counts(crate):
    edit(crate / "kit/parts.yaml", lambda d: d["boxes"][0]["rows"][0].update(buy_with=None))
    assert year_cost(load(crate)) == 10


@pytest.mark.parametrize("unit,count", [("Guide", 12), ("Name", 12), ("Box", 0), ("<b>", 12)])
def test_new_refuses_bad_units(tmp_path, unit, count):
    with pytest.raises(ValueError):
        new(tmp_path / "x", "X", unit=unit, count=count)
    r = subprocess.run(["opencrate", "new", str(tmp_path / "y"), "--name", "X", "--unit", unit, "--count", str(count)],
                       capture_output=True, text=True)
    assert r.returncode == 2


def test_scan_skips_symlinks_and_checks_file_names(crate, tmp_path):
    git(crate)
    outside = tmp_path / "outside.txt"
    outside.write_text("secretville")
    (crate / "link.txt").symlink_to(outside)
    (crate / ".private-words").write_text("secretville\n")
    assert scan(crate) == []
    (crate / "secretville-notes.md").write_text("nothing")
    assert scan(crate) == [("secretville-notes.md", "secretville")]


def test_scan_outside_git_says_so(crate):
    with pytest.raises(SystemExit, match="isn't a git repository"):
        scan(crate, words=["x"])


# ---- found by the Codex review of the format ----

def test_scan_reads_what_is_staged_not_only_the_working_copy(crate):
    git(crate)
    (crate / ".private-words").write_text("secretville\n")
    (crate / "notes.md").write_text("secretville")
    subprocess.run(["git", "add", "notes.md"], cwd=crate, check=True)
    (crate / "notes.md").write_text("clean now")
    assert scan(crate) == [("notes.md", "secretville")]


def test_scan_flags_a_private_words_file_git_would_publish(crate, tmp_path):
    git(crate)
    (crate / ".gitignore").write_text("")                    # no longer ignored
    (crate / ".private-words").write_text("secretville\n")
    assert scan(crate) == [(".private-words", "secretville")]
    site = tmp_path / "site"
    site.mkdir()
    (site / ".private-words").write_text("secretville")
    assert len(scan(crate, [site])) == 2


def test_scan_sees_utf16_files_and_link_targets(crate):
    git(crate)
    (crate / ".private-words").write_text("secretville\n")
    (crate / "notes.txt").write_bytes("Secretville".encode("utf-16"))
    (crate / "link").symlink_to("/home/secretville/doc")
    found = {f for f, _ in scan(crate)}
    assert found == {"notes.txt", "link"}


def test_scan_cli_masks_the_word_in_file_names_too(crate):
    git(crate)
    (crate / ".private-words").write_text("Secretville\n")
    (crate / "Secretville.md").write_text("x")
    r = subprocess.run(["opencrate", "scan", str(crate)], capture_output=True, text=True)
    assert r.returncode == 1 and "s**********.md" in r.stdout and "ecretville" not in r.stdout


def test_scan_cli_refuses_a_site_folder_that_isnt_there(crate):
    git(crate)
    (crate / ".private-words").write_text("secretville\n")
    r = subprocess.run(["opencrate", "scan", str(crate), "--site", str(crate / "site/dsit")], capture_output=True, text=True)
    assert r.returncode == 2 and "isn't a folder" in r.stderr
