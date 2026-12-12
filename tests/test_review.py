"""Review mode and the disclaimer: what the crates' own tests asserted before this moved here."""
import json
import re

import pytest

from opencrate.check import run
from opencrate.disclaimer import disclaimer_html, disclaimer_text, problems
from opencrate.html import e
from opencrate.review import REVIEW_JS, review_ids, review_repo, review_source, with_review_loader

from conftest import TODAY, edit

PAGE = "<html><head></head><body>x</body></html>"


def tag_of(text):
    tag = text[text.index('<script>(function(){try{var q=new URLSearchParams'):]
    return tag[:tag.index("</script>")]


def test_loader_stays_off_for_visitors_and_names_the_repo_and_a_kit_file(crate):
    text = with_review_loader("crate.html", PAGE, crate)
    assert text.count('k="oc-review"') == 1
    tag = tag_of(text)
    assert 'if(localStorage.getItem(k)!=="1")return;' in tag                  # visitors stop here
    assert tag.index("return;") < tag.index("createElement")
    cfg = json.loads(re.search(r"var c=(\{.*?\}),s=", tag)[1])
    assert cfg["src"] == REVIEW_JS == "https://opencrates.org/review.js"
    assert cfg["repo"] == review_repo(crate) == "someone/test-crate"
    assert cfg["kit"] == "kit/parts.yaml; page words in site/templates/crate.html"
    for pattern, hint in json.loads(cfg["ids"]):
        re.compile(pattern)
        assert hint.startswith("kit/")


def test_loader_goes_before_the_end_of_any_page(crate):
    assert with_review_loader("crate.html", "<html><body>x</body></html>", crate).endswith("</script></body></html>")
    assert with_review_loader("index.html", "<html>x</html>", crate).endswith("</script></html>")
    assert with_review_loader("index.html", "x", crate).endswith("</script>")


def test_loader_config_cant_close_the_script_tag(crate):
    edit(crate / "kit/crate.yaml", lambda d: d.update(repo="a/</script><b"))
    assert "</script><b" not in with_review_loader("index.html", PAGE, crate)


def test_review_source_points_at_the_kit_file(crate):
    assert review_source("guide/b01-book.html", crate).endswith("kit/boxes/01-box-1.yaml, levels (its parts list: kit/parts.yaml)")
    assert review_source("guide/b01.html", crate) == "kit/boxes/01-box-1.yaml, guide"
    assert review_source("guide/b99.html", crate) == "kit/boxes/, guide"
    assert review_source("other.html", crate) == "kit/"
    assert review_source("index.html", crate).startswith("kit/boxes/ and kit/features.yaml")


def test_review_ids_follow_the_crates_unit(crate):
    from opencrate.kit import Unit
    mission = review_ids(Unit(name="Mission"))
    assert mission == [["^box-(\\d+)$", "kit/parts.yaml, box $1 (its mission words: kit/missions/$01-*.yaml)"],
                       ["^m(\\d+)-s(\\d+)$", "kit/missions/$1-*.yaml, guide step $2"]]


def test_loader_needs_a_repo(crate):
    edit(crate / "kit/crate.yaml", lambda d: d.pop("repo"))
    with pytest.raises(ValueError, match="repo: owner/name"):
        with_review_loader("index.html", PAGE, crate)


# ---------- the fine print ----------

DISCLAIMER = {"age": "10 and up", "text": "Fine print: recommendations only. Suggested age: {age}, with a grown-up."}


def write_disclaimer(crate, **over):
    import yaml
    (crate / "kit/disclaimer.yaml").write_text(yaml.safe_dump({**DISCLAIMER, **over}))


def test_disclaimer_fills_in_the_age_and_escapes(crate):
    write_disclaimer(crate, text="Suggested age: {age} & up.")
    assert disclaimer_text(crate) == "Suggested age: 10 and up & up."
    assert disclaimer_html(crate) == f'<p class="oc-fine">{e("Suggested age: 10 and up & up.")}</p>'


def test_no_disclaimer_file_shows_nothing_and_is_fine(crate):
    assert disclaimer_html(crate) == "" and disclaimer_text(crate) is None
    assert run(crate, today=TODAY)[0] == []


def test_a_good_disclaimer_passes_the_check(crate):
    write_disclaimer(crate)
    assert run(crate, today=TODAY)[0] == []


@pytest.mark.parametrize("over,msg", [
    ({"age": ""}, "needs age"),
    ({"text": None}, "needs text"),
    ({"text": "Suggested {ages}"}, r"text can only use \{age\}"),
    ({"text": "Suggested {0}"}, r"text can only use \{age\}"),
    ({"text": "<b>Fine print</b> {age}"}, "plain words"),
    ({"text": "Age {age.missing}"}, "text can only use"),
    ({"text": "Age {age[0]}"}, "text can only use"),
    ({"text": "Age {age:>5}"}, "text can only use"),
    ({"text": "Age {age!r}"}, "text can only use"),
    ({"text": 12}, "needs text"),
    ({"text": "oops {"}, "stray brace"),
    ({"age": ["10"]}, "needs age"),
])
def test_disclaimer_shape_rules(crate, over, msg):
    import re as _re
    write_disclaimer(crate, **over)
    assert any(_re.search(msg, m) for m in run(crate, today=TODAY)[0])


def test_unreadable_disclaimer_yaml_is_an_error_not_a_crash(crate):
    (crate / "kit/disclaimer.yaml").write_text("age: [\n")
    assert any("can't be read as YAML" in m for m in run(crate, today=TODAY)[0])


def test_disclaimer_must_be_a_mapping(crate):
    (crate / "kit/disclaimer.yaml").write_text("- just\n- a list\n")
    assert problems(["x"]) == ["kit/disclaimer.yaml: should be a mapping with age and text"]
    assert any("should be a mapping with age and text" in m for m in run(crate, today=TODAY)[0])


# ---------- byte-identical to the code the crates used to carry ----------

LEGACY_LOADER = ('<script>(function(){try{var q=new URLSearchParams(location.search),k="oc-review";'
                 'if(q.has("edit")){if(/^(off|0|false|no)$/i.test(q.get("edit")))localStorage.removeItem(k);'
                 'else localStorage.setItem(k,"1")}'
                 'if(localStorage.getItem(k)!=="1")return;var c=CONFIG,s=document.createElement("script");'
                 's.src=c.src;s.dataset.ocReview="";s.dataset.repo=c.repo;s.dataset.kit=c.kit;s.dataset.kitIds=c.ids;'
                 'document.head.appendChild(s)}catch(e){}})()</script>')
LEGACY_IDS = [["^box-(\\d+)$", "kit/parts.yaml, box $1 (its mission words: kit/missions/$01-*.yaml)"],
              ["^m(\\d+)-s(\\d+)$", "kit/missions/$1-*.yaml, guide step $2"]]


def legacy(rel, page, root, repo):
    """The crates' old with_review_loader/review_source, as they were in tools/build_site.py."""
    m = re.fullmatch(r"guide/m(\d\d)(-book)?\.html", rel)
    if m:
        found = sorted((root / "kit").glob(f"missions/{m[1]}-*.yaml"))
        kit = (found[0].relative_to(root).as_posix() if found else "kit/missions/") + (
            ", levels (its parts list: kit/parts.yaml)" if m[2] else ", guide")
    else:
        kit = {"index.html": "kit/missions/ and kit/features.yaml; page words in site/templates/kid.html",
               "crate.html": "kit/parts.yaml; page words in site/templates/crate.html",
               "guide/index.html": "kit/missions/; page words in tools/build_site.py"}.get(rel, "kit/")
    cfg = json.dumps({"src": "https://opencrates.org/review.js", "repo": repo, "kit": kit, "ids": json.dumps(LEGACY_IDS)})
    tag = LEGACY_LOADER.replace("CONFIG", cfg.replace("<", "\\u003c"))
    for end in ("</body>", "</html>"):
        head, sep, tail = page.rpartition(end)
        if sep:
            return head + tag + sep + tail
    return page + tag


def test_a_mission_crate_gets_exactly_the_bytes_the_crates_used_to_write(tmp_path):
    from opencrate.new import new
    root = new(tmp_path / "m", "Mission Crate", unit="Mission", count=12, owner="someone", today=TODAY)
    for rel in ("index.html", "crate.html", "guide/index.html", "guide/m01.html", "guide/m01-book.html", "guide/m99.html", "x.html"):
        for page in (PAGE, "<html>x</html>", "plain"):
            assert with_review_loader(rel, page, root) == legacy(rel, page, root, "someone/mission-crate"), (rel, page)


def test_a_hundred_unit_crate_finds_its_three_digit_unit_files(tmp_path):
    from opencrate.kit import Unit
    (tmp_path / "kit/boxes").mkdir(parents=True)
    (tmp_path / "kit/boxes/100-last.yaml").write_text("box: 100\n")
    assert review_source("guide/b100.html", tmp_path, Unit(name="Box")) == "kit/boxes/100-last.yaml, guide"
