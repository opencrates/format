"""The design system: tokens, themes, contrast, the CSS it writes and the reference page."""
import json
import re
from pathlib import Path

import pytest
import yaml

from opencrate import design
from opencrate.cli import main
from opencrate.kit import load as load_kit

HERE = Path(design.__file__).parent
CSS_FILES = [HERE / "base.css", HERE / "components.css", *design.PATTERNS.values()]
THEME = {"name": "Test Crate", "slug": "test", "prefix": "tc", "about": "A test theme.",
         "palette": {"teal-600": "#1F6F8B"},
         "modes": {"light": {"accent": "{teal-600}", "accent-ink": "{teal-600}", "focus": "{teal-600}"},
                   "dark": {"accent": "#6FD3E8", "accent-ink": "#6FD3E8", "focus": "#6FD3E8"}},
         "own": {"static": {"screen": "#06101E"}, "light": {"sky": "#BFDDFF"}, "dark": {"sky": "#0A1B36"}},
         "notes": {"sky": "The sky behind the hero."}}


def page(body="<!--THEME-->"):
    return f"<html><head><title>t</title></head><body>{body}</body></html>"


# ---- contrast: published WCAG answers, not our own output ----

@pytest.mark.parametrize("a,b,ratio", [("#FFFFFF", "#000000", 21.0), ("#777777", "#777777", 1.0),
                                       ("#767676", "#FFFFFF", 4.54), ("#949494", "#FFFFFF", 3.03), ("#0000FF", "#FFFFFF", 8.59)])
def test_contrast_matches_published_ratios(a, b, ratio):
    assert design.contrast(a, b) == pytest.approx(ratio, abs=0.01)
    assert design.contrast(b, a) == pytest.approx(ratio, abs=0.01)


def test_contrast_needs_six_digit_hex():
    for bad in ("#FFF", "white", "rgba(0,0,0,.5)", "#GGGGGG"):
        with pytest.raises(ValueError):
            design.contrast(bad, "#000000")


# ---- the foundation ----

def test_the_foundation_passes_its_own_check():
    assert design.check(design.load()) == []


def test_every_semantic_token_has_a_light_and_a_dark_value_and_a_note():
    f = json.loads(design.FOUNDATION.read_text())
    assert set(f["modes"]["light"]) == set(f["modes"]["dark"])
    noted = {k for g in f["groups"] for k in g["tokens"]}
    assert noted == set(f["modes"]["light"])


def test_contrast_pairs_cover_text_on_every_surface_in_both_modes():
    rows = design.pairs(design.load())
    for mode in design.MODES:
        seen = {(r["fg"], r["bg"]) for r in rows if r["mode"] == mode}
        for bg in ("bg", "surface", "sunken"):
            assert ("ink", bg) in seen and ("ink-muted", bg) in seen
        assert ("on-action", "action") in seen and ("focus", "bg") in seen


def test_css_uses_only_tokens_that_exist():
    defined = set(re.findall(r"--([a-z0-9-]+):", design.tokens_css(design.load())))
    for f in CSS_FILES:
        used = set(re.findall(r"var\(--([a-z0-9-]+)", f.read_text()))
        missing = {u for u in used if u not in defined and u not in {"c", "s", "d", "mission", "oc-grid-min"}}
        assert not missing, f"{f.name} uses undefined tokens: {sorted(missing)}"


def test_css_files_hold_no_raw_colors():
    for f in CSS_FILES:
        text = re.sub(r"/\*.*?\*/", "", f.read_text(), flags=re.S)
        assert not re.findall(r"#[0-9A-Fa-f]{3,8}\b", text), f.name
        assert "rgb(" not in text and "rgba(" not in text, f.name


def test_tokens_css_has_light_on_root_and_dark_for_the_device_and_for_a_pick():
    css = design.tokens_css(design.load())
    assert re.search(r":root\{color-scheme:light;[^}]*--oc-bg:#F4F1EA", css)
    dev = re.search(r"@media \(prefers-color-scheme:dark\)\{:root:where\(:not\(\[data-theme=light\]\)\)\{([^}]*)\}\}", css).group(1)
    pick = re.search(r":root:where\(\[data-theme=dark\]\)\{([^}]*)\}", css).group(1)
    assert dev == pick and "--oc-bg:#14161D" in dev and "color-scheme:dark" in dev
    assert re.search(r"prefers-reduced-motion:reduce\)\{:root\{--oc-duration-instant:0ms;", css)
    assert "--oc-unit-text:#FFFFFF" in css


def test_minified_css_keeps_values_with_spaces():
    css = design.css(design.load())
    assert "border:var(--oc-border-thick) solid var(--oc-action);" in css and ".oc-more>summary{" in css
    assert "/*" not in css and "\n" not in css


# ---- themes ----

def test_a_theme_recolors_and_adds_its_own_tokens():
    t = design.load(THEME)
    assert design.check(t) == []
    css = design.tokens_css(t)
    assert "--oc-accent:#1F6F8B" in css and "--tc-screen:#06101E" in css and "--tc-sky:#BFDDFF" in css
    dark = re.search(r":root:where\(\[data-theme=dark\]\)\{([^}]*)\}", css).group(1)
    assert "--tc-sky:#0A1B36" in dark and "--oc-accent:#6FD3E8" in dark and "--tc-screen" not in dark
    assert design.resolved(t, "light")["ink"] == "#1B2233"        # untouched tokens keep the foundation's


def test_a_theme_can_read_a_file(tmp_path):
    f = tmp_path / "theme.json"
    f.write_text(json.dumps(THEME))
    assert design.load(f).name == "Test Crate" and design.load(str(f)).source == str(f)


@pytest.mark.parametrize("change,needle", [
    (lambda t: t.update(colour="x"), "unknown field 'colour'"),
    (lambda t: t["modes"]["light"].update(sky="#fff"), "isn't a foundation token"),
    (lambda t: t.update(scales={"space": {"4": "18px"}}), "scales.space.4 is the foundation's"),
    (lambda t: t.update(prefix="oc"), "prefix should be"),
    (lambda t: t.update(prefix="Sky Wave"), "prefix should be"),
    (lambda t: t["own"]["dark"].pop("sky"), "need a light and a dark value"),
    (lambda t: t["own"]["static"].update(Bad_Name="#000000"), "lowercase words"),
    (lambda t: t["modes"]["light"].update(accent="{nope}"), "doesn't name a palette color"),
    (lambda t: t["palette"].update({"a": "{b}", "b": "{a}"}), "goes round in a circle"),
    (lambda t: t["modes"]["dark"].update(accent="#14161D"), "accent #14161D on bg #14161D is 1.00:1"),
    (lambda t: t.update(contrast=[{"fg": "tc-sky", "bg": "scrim", "min": 3, "for": "x"}]), "isn't two #RRGGBB colors"),
])
def test_a_bad_theme_is_reported(change, needle):
    t = json.loads(json.dumps(THEME))
    change(t)
    problems = design.check(design.load(t))
    assert any(needle in p for p in problems), problems


def test_a_theme_may_add_a_scale_key():
    t = design.load({**THEME, "scales": {"space": {"11": "96px"}, "kiosk": {"bar": "40px"}}})
    assert design.check(t) == [] and t.scales["space"]["11"] == "96px" and t.scales["kiosk"] == {"bar": "40px"}


def test_unit_colors_need_three_to_one_against_the_badge_number(crate):
    def colors(n, c):
        f = next((crate / "kit" / "boxes").glob(f"{n:02d}-*.yaml"))
        d = yaml.safe_load(f.read_text())
        d["color"] = c
        f.write_text(yaml.safe_dump(d, sort_keys=False))
    colors(1, "#3B6FD9")      # 4.71:1 with white
    colors(2, "#D9A21B")      # 2.30:1: a yellow badge can't carry a white number
    colors(3, "orange")
    problems = design.check(design.load(THEME), load_kit(crate))
    assert any("Box 2" in p and "2.30:1" in p for p in problems)
    assert any("Box 3" in p and "isn't a #RRGGBB" in p for p in problems)
    assert not any("Box 1" in p for p in problems)


# ---- pages ----

def test_with_design_puts_fonts_tokens_and_script_before_the_title_and_the_toggle_at_the_mark():
    out = design.with_design(page(), design.load())
    head = out[:out.index("<title")]
    assert design.FONTS in head and "--oc-bg:" in head and 'localStorage.getItem(k)' in head
    assert out.count('class="oc-theme"') == 1 and "<!--THEME-->" not in out
    assert ".ocp-guide" not in out


def test_a_page_asks_for_a_pattern():
    out = design.with_design(page("<!--THEME--><!--oc:pattern:crate-guide--><!--oc:pattern:crate-guide-->"), design.load())
    assert out.count(".ocp-guide{overflow-x:clip}") == 1 and "<!--oc:pattern" not in out
    with pytest.raises(ValueError, match="no pattern named"):
        design.with_design(page("<!--THEME--><!--oc:pattern:nope-->"), design.load())


@pytest.mark.parametrize("bad", ["<title>t</title>no mark", "<title>t</title><!--THEME--><!--THEME-->", "<!--THEME--> but no title"])
def test_with_design_needs_one_mark_and_a_title(bad):
    with pytest.raises(ValueError):
        design.with_design(bad, design.load())


def test_icons_are_decorative_unless_labelled():
    assert 'aria-hidden="true"' in design.icon("cart")
    labelled = design.icon("alert", 'Careful "now"')
    assert 'role="img" aria-label="Careful &quot;now&quot;"' in labelled and "aria-hidden" not in labelled
    for name, paths in design.icons.PATHS.items():
        assert 'stroke-width="2"' in design.icon(name) and "fill=" not in paths.replace('fill="none"', ""), name
    with pytest.raises(KeyError):
        design.icon("nope")


def test_the_reference_page_shows_every_token_pair_and_unit(crate):
    t = design.load(THEME)
    html = design.page(t, kit=load_kit(crate))
    assert html.count('class="oc-theme"') == 1 and html.count('value="light"') == 1
    for k in t.modes["light"]:
        assert f"--oc-{k}<" in html, k
    assert "--tc-sky<" in html and "The sky behind the hero." in html
    assert html.count('class="ref-pass"') == len(design.pairs(t)) + len(design.unit_colors(load_kit(crate)))
    assert "Every check passes" in html and 'href="tokens.json"' in html
    assert ".ocp-guide .year{" in html


def test_the_reference_page_says_when_checks_fail():
    t = json.loads(json.dumps(THEME))
    t["modes"]["light"]["ink"] = "#DDDDDD"
    html = design.page(design.load(t))
    assert "checks fail" in html and "ref-fail" in html


def test_tokens_export_in_the_design_tokens_format():
    d = json.loads(design.tokens_json(design.load(THEME)))
    bg = d["color"]["bg"]
    assert bg["$type"] == "color" and bg["$value"]["colorSpace"] == "srgb" and bg["$value"]["hex"] == "#F4F1EA"
    assert bg["$value"]["components"] == [round(0xF4 / 255, 4), round(0xF1 / 255, 4), round(0xEA / 255, 4)]
    assert bg["$extensions"]["org.opencrates.mode"] == {"light": "#F4F1EA", "dark": "#14161D"}
    assert d["space"]["4"] == {"$type": "dimension", "$value": {"value": 16, "unit": "px"}}
    assert d["duration"]["fast"] == {"$type": "duration", "$value": {"value": 120, "unit": "ms"}}
    assert d["ease"]["out"] == {"$type": "cubicBezier", "$value": [0.2, 0.7, 0.2, 1.0]}
    assert d["font"]["display"]["$value"][0] == "Chakra Petch" and d["weight"]["bold"] == {"$type": "fontWeight", "$value": 700}
    assert d["text"]["h1"] == {"$extensions": {"org.opencrates.css": "clamp(34px, 6vw, 56px)"}}      # a CSS expression: no DTCG type
    assert d["color"]["scrim"]["$value"]["alpha"] == 0.72
    assert d["tc"]["screen"]["$value"]["hex"] == "#06101E" and d["tc"]["sky"]["$extensions"]["org.opencrates.mode"]["dark"] == "#0A1B36"
    assert d["tc"]["teal-600"]["$value"]["hex"] == "#1F6F8B" and "teal-600" not in d["palette"]


# ---- command line ----

def test_the_starter_crate_has_a_theme_that_passes(crate):
    theme = json.loads((crate / "design" / "theme.json").read_text())
    assert theme["name"] == "Test Crate" and theme["prefix"] == "tes"
    assert design.check(design.load(crate / "design" / "theme.json"), load_kit(crate)) == []


def test_cli_design_check_passes_and_fails(crate, capsys, tmp_path):
    assert main(["design", "check", str(crate)]) == 0
    assert "0 problems" in capsys.readouterr().out
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({**THEME, "modes": {"light": {"ink": "#EEEEEE"}, "dark": {}}}))
    assert main(["design", "check", str(crate), "--theme", str(bad)]) == 1
    assert "ERROR: contrast (light): ink #EEEEEE" in capsys.readouterr().out
    assert main(["design", "css", str(crate), "--theme", str(bad)]) == 1


def test_cli_design_writes_css_tokens_and_page(crate, tmp_path, capsys):
    (crate / "design" / "theme.json").write_text(json.dumps(THEME))
    for action, needle in (("css", "--tc-sky:"), ("tokens", '"$value"'), ("page", "Test Crate design system")):
        out = tmp_path / action / "f"
        assert main(["design", action, str(crate), "--out", str(out)]) == 0
        assert needle in out.read_text()
    assert main(["design", "css", str(crate)]) == 0
    assert "--tc-sky:" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        main(["design", "check", str(crate), "--theme", str(tmp_path / "missing.json")])


def test_undefined_tokens_finds_a_typo_but_not_a_unit_color():
    t = design.load(THEME)
    ok = design.with_design(page('<!--THEME--><p style="--c:#123456;color:var(--c)">x</p><i style="color:var(--tc-sky)"></i>'), t)
    assert design.undefined_tokens(ok) == set()
    assert design.undefined_tokens(ok + '<b style="color:var(--oc-inc)"></b>') == {"oc-inc"}
    assert design.undefined_tokens(design.page(t)) == set()


# ---- what the independent review found ----

@pytest.mark.parametrize("change,needle", [
    (lambda t: t["own"]["static"].update(caption='"</style><script>x()</script>"'), "a token value can't hold"),
    (lambda t: t["own"]["static"].update(label="{ink}"), "the same in both modes, but it refers to a token that isn't"),
    (lambda t: t["palette"].update(ink="#000000"), "needs a name of its own"),
    (lambda t: t.update(prefix="oc-font"), "prefix should be"),
    (lambda t: t.update(prefix="color"), "prefix should be"),
    (lambda t: t.update(prefix="space"), "prefix should be"),
    (lambda t: t["modes"].update(dakr={"ink": "#000000"}), "modes.dakr isn't a mode"),
    (lambda t: t["own"].update(drak={"sky": "#000000"}), "own.drak isn't a scope"),
])
def test_a_theme_that_could_break_its_pages_is_reported(change, needle):
    t = json.loads(json.dumps(THEME))
    change(t)
    assert any(needle in p for p in design.check(design.load(t))), design.check(design.load(t))


def test_a_page_s_own_token_wins_in_dark_mode_too():
    css = design.tokens_css(design.load())
    # the dark blocks are as specific as :root (0,1,0), so a later `:root { --oc-link: … }` on a page wins in both modes
    assert ":root:where([data-theme=dark]){" in css and ":root:where(:not([data-theme=light])){" in css
    assert ":root[data-theme=dark]" not in css


def test_minify_keeps_quoted_strings_and_drops_comments():
    out = design._minify('/* a comment\'s apostrophe */ .x { content: "A, B ; }" ; font-family: "My Font, Two" , serif ; }')
    assert out == '.x{content:"A, B ; }";font-family:"My Font, Two",serif}'


def test_the_reference_page_escapes_what_a_theme_writes():
    t = json.loads(json.dumps(THEME))
    t["notes"]["sky"] = "<b>bold</b>"
    page = design.page(design.load(t))
    assert "<b>bold</b>" not in page and "&lt;b&gt;bold&lt;/b&gt;" in page


def test_icon_class_is_escaped():
    assert 'class="a&quot; title=&quot;x"' in design.icon("cart", cls='a" title="x')


def test_undefined_tokens_allows_space_inside_var():
    assert design.undefined_tokens("<style>p { color: var( --oc-typo) }</style>") == {"oc-typo"}


def test_a_small_badge_still_carries_large_text():
    css = (HERE / "components.css").read_text()
    assert re.search(r"\.oc-badge--sm \{[^}]*font-size: 19px", css)
    assert "var(--c, var(--oc-night))" in css            # with no unit color, white on night passes in both modes


def test_the_starter_prefix_is_never_a_taken_one():
    from opencrate.new import starter_prefix
    assert starter_prefix("oc") == "ocx" and starter_prefix("orbit-lab") == "orb" and starter_prefix("x") == "my"
    for p in ("ocx", "orb", "my"):
        assert design.PREFIX.fullmatch(p) and p not in design.RESERVED_PREFIXES


def test_cli_design_reports_bad_input_without_a_traceback(crate, tmp_path, capsys):
    with pytest.raises(SystemExit):
        main(["design", "check", str(tmp_path / "no-such-crate")])
    for text, needle in (("{", "not valid JSON"), ("[]", "a theme is a JSON object"),
                         (json.dumps({**THEME, "palette": {"a": "{b}", "b": "{a}"}}), "goes round in a circle")):
        f = tmp_path / "t.json"
        f.write_text(text)
        assert main(["design", "check", str(crate), "--theme", str(f)]) == 1
        assert needle in capsys.readouterr().out
    (crate / "design" / "theme.json").unlink()
    assert main(["design", "check", str(crate)]) == 1
    assert "a crate with no design/theme.json" in capsys.readouterr().out


def test_the_focus_ring_shows_on_night_and_accent_bands():
    css = (HERE / "components.css").read_text()
    assert ".oc-night :focus-visible, .oc-band--night :focus-visible { outline-color: var(--oc-glow); }" in css
    assert ".oc-band--accent :focus-visible { outline-color: var(--oc-bg); }" in css
    seen = {(p["fg"], p["bg"]) for p in design.pairs(design.load())}
    assert {("glow", "night"), ("glow", "night-raised"), ("bg", "accent-ink"), ("focus", "bg"), ("focus", "surface")} <= seen


def test_a_small_button_keeps_the_44px_target():
    css = (HERE / "components.css").read_text()
    assert "min-height: var(--oc-target-min)" in re.search(r"\.oc-btn \{[^}]*\}", css)[0]
    assert "min-height" not in re.search(r"\.oc-btn--sm \{[^}]*\}", css)[0]


def test_paper_stays_paper_inside_the_mission_book():
    css = design.PATTERNS["mission-book"].read_text()
    block = re.search(r"\.ocp-book \.page \{ --oc-ink:[^}]*\}", css)[0]
    for token in ("ink", "ink-muted", "line", "sunken", "accent-ink", "link", "bg", "surface"):
        assert f"--oc-{token}: var(--oc-print-" in block, token
    t = design.tokens_css(design.load(THEME))
    root = re.search(r":root\{([^}]*)\}", t)[1]
    assert "--oc-print-ink:#1B2233;" in root and "--oc-print-accent:#1F6F8B;" in root and "--oc-print-paper:#FFFFFF;" in root


def test_printing_a_build_guide_in_dark_mode_keeps_step_numbers_readable():
    css = design.PATTERNS["build-guide"].read_text()
    printed = css[css.index("@media print"):]
    assert "--oc-accent-ink: var(--oc-black)" in printed and "--oc-on-accent-ink: var(--oc-white)" in printed


# ---- mutation testing: what the first run showed no test noticed ----

def test_loading_never_changes_what_it_was_given_or_the_foundation():
    given = json.loads(json.dumps({**THEME, "scales": {"space": {"11": "96px"}, "kiosk": {"bar": "40px"}, "pad": {"x": "1px"}}}))
    before = json.dumps(given, sort_keys=True)
    t = design.load(given)
    t.own["static"]["screen"] = "#000000"
    t.modes["light"]["ink"] = "#000000"
    assert json.dumps(given, sort_keys=True) == before
    assert t.scales["kiosk"] == {"bar": "40px"} and t.scales["pad"] == {"x": "1px"}      # every new group, not just the first
    f = design.load()
    assert "11" not in f.scales["space"] and "kiosk" not in f.scales and f.modes["light"]["ink"] == "{navy-900}"


def test_the_foundation_and_a_theme_carry_their_names():
    f = design.load()
    assert (f.name, f.slug, f.prefix, f.source) == ("Open Crates", "opencrates", "oc", "")
    assert f.about.startswith("The shared foundation")
    t = design.load({"prefix": "tc"})
    assert (t.name, t.slug, t.about, t.prefix) == ("Open Crates", "opencrates", f.about, "tc")
    assert design.load({"prefix": ""}).prefix == "x"            # a bad prefix still loads, so check() can report it


def test_every_allowed_field_loads_without_a_problem():
    t = {**THEME, "$comment": "hi", "units": {"text": "#000000"}, "scales": {"space": {"11": "96px"}},
         "contrast": [{"fg": "ink", "bg": "bg", "min": 4.5, "for": "x"}]}
    loaded = design.load(t)
    assert design.check(loaded) == []
    assert loaded.units == {"text": "#000000", "min": 3.0, "for": loaded.units["for"]} and loaded.units["for"].startswith("the white number")


def test_a_bad_scale_value_is_reported():
    t = design.load({**THEME, "scales": {"kiosk": {"bar": "1px}body{display:none"}}})
    assert any("scales.kiosk.bar" in p for p in design.check(t))


def test_problem_messages_name_what_to_fix():
    t = json.loads(json.dumps(THEME))
    t["palette"].update({"a": "{b}", "b": "{a}"})
    msg = " ".join(design.check(design.load(t)))
    assert "a -> b -> a" in msg or "b -> a -> b" in msg
    t2 = json.loads(json.dumps(THEME))
    t2["modes"]["dark"]["ink"] = "#14161E"
    assert "contrast (dark): ink #14161E on bg #14161D is 1.00:1; body text needs 4.5:1" in design.check(design.load(t2))
    t3 = design.load(THEME)
    del t3.modes["dark"]["ink"]
    assert "theme: dark lacks ink" in design.check(t3)
    assert "theme: prefix should be a short lowercase word of its own (2 to 8 letters), like sw; oc and the names of token groups are taken" \
        in design.check(design.load({**THEME, "prefix": "oc"}))
    assert any(p.endswith("not a semantic token's") for p in design.check(design.load({**THEME, "palette": {"ink": "#000000"}})))
    with pytest.raises(ValueError, match="no pattern named nope, nada"):
        design.css(design.load(), ("nope", "nada"))
    with pytest.raises(ValueError, match="this one has 2"):
        design.with_design(page("<!--THEME--><!--THEME-->"), design.load())
    with pytest.raises(ValueError, match="a page needs a <title>"):
        design.with_design("<!--THEME-->", design.load())
    with pytest.raises(ValueError, match="'#FFF' isn't a #RRGGBB color"):
        design.contrast("#FFF", "#000000")


def test_contrast_at_the_threshold_and_in_the_linear_segment():
    # #777777 on white is 4.48:1 (fails 4.5); #767676 is 4.54:1 (passes): the published AA edge
    assert design.contrast("#777777", "#FFFFFF") == pytest.approx(4.48, abs=0.01)
    # a dark grey whose channels sit in the sRGB linear segment (<= 0.04045): #0A0A0A on black is 1.06:1
    assert design.contrast("#0A0A0A", "#000000") == pytest.approx(1.0607, abs=0.001)
    assert design.contrast("#0B0B0B", "#000000") == pytest.approx(1.0667, abs=0.001)
    t = json.loads(json.dumps(THEME))
    t["contrast"] = [{"fg": "tc-a", "bg": "tc-b", "min": 4.5, "for": "edge"}]
    t["own"]["static"].update({"a": "#767676", "b": "#FFFFFF"})
    assert design.check(design.load(t)) == []
    t["own"]["static"]["a"] = "#777777"
    assert any("tc-a #777777 on tc-b #FFFFFF is 4.48:1" in p for p in design.check(design.load(t)))
    rows = [r for r in design.pairs(design.load(t)) if r["fg"] == "tc-a"]
    assert rows and all(r["ok"] is False and r["mode"] in design.MODES for r in rows)


def test_unit_colors_cover_units_and_ranks_and_the_three_to_one_edge(crate):
    class K:
        unit = load_kit(crate).unit
        units = [{"box": 1, "color": "#949494", "_file": "01-a.yaml"}, {"box": 2, "_file": "02-b.yaml"}, "not a dict"]
        ranks = [{"name": "Rookie", "color": "#959595"}, {"name": "Pro"}, "x"]
        def n(self, d):
            return d.get("box")
    got = design.unit_colors(K())
    assert got == [("Box 1 (01-a.yaml)", "#949494"), ("rank Rookie (ranks.yaml)", "#959595")]
    problems = design.check(design.load(THEME), K())
    assert any("rank Rookie" in p and "2.99:1" in p for p in problems)        # 2.995: just under 3:1, and never shown as 3.00
    assert not any("Box 1" in p for p in problems)                             # #949494 is 3.03:1: passes


def test_tokens_css_writes_each_scope_once_and_nothing_else():
    css = design.tokens_css(design.load(THEME))
    root = re.search(r":root\{([^}]*)\}", css)[1]
    assert root.count("--tc-screen:#06101E;") == 1 and root.count("--tc-sky:#BFDDFF;") == 1 and root.count("--tc-teal-600:") == 1
    assert root.count("--oc-wood-500:") == 1 and "--oc-teal-600" not in root
    assert not re.search(r";[^-]", root.replace("color-scheme:light;", ""))     # declarations only, nothing between them


def test_minify_handles_important_and_strings_at_the_start():
    assert design._minify('.x { content: "a"  !important; }') == '.x{content:"a"!important}'
    assert design._minify("a { b: c ;\n}") == "a{b:c}"


def test_a_pattern_mark_leaves_nothing_behind():
    out = design.with_design(page("<!--THEME--><!--oc:pattern:build-guide-->X"), design.load())
    assert "<!--oc:pattern" not in out and "</span>X</body>" in out and out.count('class="oc-theme"') == 1


def test_undefined_tokens_is_case_sensitive():
    assert design.undefined_tokens("<style>:root{--Ab:1}p{color:var(--Ab)}</style>") == set()
    assert design.undefined_tokens("<style>:root{--ab:1}p{color:var(--Ab)}</style>") == {"Ab"}


@pytest.mark.parametrize("group,value,expected", [
    ("space", "0", ("dimension", {"value": 0, "unit": "px"})),
    ("space", "16px", ("dimension", {"value": 16, "unit": "px"})),
    ("text", "1.5rem", ("dimension", {"value": 1.5, "unit": "rem"})),
    ("border", "0.5px", ("dimension", {"value": 0.5, "unit": "px"})),
    ("duration", "120ms", ("duration", {"value": 120, "unit": "ms"})),
    ("duration", "1.5s", ("duration", {"value": 1.5, "unit": "s"})),
    ("duration", "2s", ("duration", {"value": 2, "unit": "s"})),
    ("leading", "1.55", ("number", 1.55)),
    ("weight", "800", ("fontWeight", 800)),
    ("font", '"Chakra Petch", "Arial Narrow", sans-serif', ("fontFamily", ["Chakra Petch", "Arial Narrow", "sans-serif"])),
    ("ease", "cubic-bezier(.2, .7, .2, 1)", ("cubicBezier", [0.2, 0.7, 0.2, 1.0])),
    ("layout", "max(16px, 4vw)", (None, "max(16px, 4vw)")),
    ("ease", "linear", (None, "linear")),
    ("other", "0", ("number", 0.0)),
])
def test_dtcg_values_by_type(group, value, expected):
    assert design._dtcg_value(group, value) == expected


@pytest.mark.parametrize("value,expected", [
    ("#1f6f8b", {"colorSpace": "srgb", "components": [0.1216, 0.4353, 0.5451], "alpha": 1, "hex": "#1F6F8B"}),
    ("rgba(14, 16, 22, .72)", {"colorSpace": "srgb", "components": [0.0549, 0.0627, 0.0863], "alpha": 0.72, "hex": "#0E1016"}),
    ("rgba(255,0,128,1)", {"colorSpace": "srgb", "components": [1.0, 0.0, 0.502], "alpha": 1.0, "hex": "#FF0080"}),
    ("transparent", None), ("#FFF", None),
])
def test_dtcg_colors(value, expected):
    assert design._dtcg_color(value) == expected


def test_dtcg_file_shape():
    d = design.dtcg(design.load(THEME))
    assert d["$description"] == "A test theme."
    assert d["color"]["shadow-1"] == {"$extensions": {"org.opencrates.css": "0 1px 2px rgba(27,34,51,.08)",
                                                      "org.opencrates.mode": {"light": "0 1px 2px rgba(27,34,51,.08)", "dark": "0 1px 2px rgba(0,0,0,.4)"}}}
    assert d["tc"]["screen"] == {"$type": "color", "$value": design._dtcg_color("#06101E")}
    assert d["tc"]["sky"]["$value"]["hex"] == "#BFDDFF"
    assert d["palette"]["wood-500"] == {"$type": "color", "$value": design._dtcg_color("#B5651D")}
    assert "tc" not in design.dtcg(design.load())


def test_a_theme_keeps_its_own_slug_and_labels_fall_back(crate):
    assert design.load(THEME).slug == "test"

    class K:
        unit = load_kit(crate).unit
        units = [{"box": 3, "color": "#123456"}]
        ranks = [{"color": "#654321"}]
        def n(self, d):
            return d.get("box")
    assert design.unit_colors(K()) == [("Box 3 (?)", "#123456"), ("rank ? (ranks.yaml)", "#654321")]


def test_exactly_at_the_minimum_passes():
    t = json.loads(json.dumps(THEME))
    t["own"]["static"].update({"a": "#336699"})
    t["contrast"] = [{"fg": "tc-a", "bg": "tc-a", "min": 1, "for": "same"}, {"fg": "tc-a", "bg": "scrim", "min": 1, "for": "x"}]
    rows = [r for r in design.pairs(design.load(t)) if r["fg"] == "tc-a"]
    assert [r["ok"] for r in rows if r["bg"] == "tc-a"] == [True, True]
    assert [(r["ok"], r["ratio"]) for r in rows if r["bg"] == "scrim"] == [(False, None), (False, None)]
    t2 = json.loads(json.dumps(THEME))
    t2["units"] = {"text": "#FFFFFF", "min": 1}
    class K:
        unit = None
        units, ranks = [], [{"name": "Same", "color": "#FFFFFF"}]
    assert design.check(design.load(t2), K()) == []


def test_a_theme_missing_two_tokens_lists_both():
    t = design.load(THEME)
    del t.modes["dark"]["ink"], t.modes["dark"]["line"]
    assert "theme: dark lacks ink, line" in design.check(t)


def test_the_head_goes_before_the_first_title_only():
    out = design.with_design(page('<!--THEME--><svg><title>An icon</title></svg>'), design.load())
    assert out.count("<style>") == 1 and out.index("<style>") < out.index("<title>t</title>") < out.index("<title>An icon")


# ---- site chrome ----

SITE = design.Site(name="Test Crate", url="https://opencrates.org/test/", description='A "test" & more.',
                   links=[("For kids", "index.html"), ("Crate guide", "crate.html"), ("Build guide", "guide/")])


def chrome_page(body="<!--THEME-->", head=""):
    return f"<html><head>{head}<title>Run it &amp; see</title></head><body><a class=\"oc-skip\" href=\"#m\">Skip</a>{body}</body></html>"


def test_the_site_bar_links_the_hub_the_crate_and_its_pages_from_any_depth():
    t = design.load({**THEME, "mark": '<path d="M4 12h16"/>'})
    top = design.with_design(chrome_page(), t, site=SITE, rel="crate.html")
    bar = re.search(r'<nav class="oc-sitebar".*?</nav>', top, re.S)[0]
    assert top.index("Skip</a>") < top.index('<nav class="oc-sitebar"')          # the skip link stays first
    assert 'href="https://opencrates.org/"' in bar and 'href="index.html">' in bar.replace('href="index.html" aria', "")
    assert '<a href="crate.html" aria-current="page">Crate guide</a>' in bar and 'href="guide/">Build guide' in bar
    assert '<path d="M4 12h16" />' in bar
    deep = design.with_design(chrome_page(), t, site=SITE, rel="guide/m01.html")
    assert 'href="../crate.html">Crate guide' in deep and 'href="../guide/">Build guide' in deep
    index = design.with_design(chrome_page(), t, site=SITE, rel="guide/index.html")
    assert '<a href="../guide/" aria-current="page">Build guide</a>' in index
    home = design.with_design(chrome_page(), t, site=SITE, rel="index.html")
    assert 'class="oc-sitebar__crate" href="./"' in home and '<a href="index.html" aria-current="page">For kids</a>' in home


def test_chrome_adds_only_the_head_tags_a_page_lacks():
    t = design.load(THEME)
    out = design.with_design(chrome_page(), t, site=SITE, rel="guide/m01.html")
    head = out[:out.index("<style>")]
    assert '<meta name="description" content="A &quot;test&quot; &amp; more.">' in head
    assert '<link rel="canonical" href="https://opencrates.org/test/guide/m01.html">' in head
    assert '<meta property="og:title" content="Run it &amp; see">' in head and 'og:url" content="https://opencrates.org/test/guide/m01.html"' in head
    assert 'rel="icon" href="data:image/svg+xml,' in head and "%231F6F8B" in head        # the theme's accent-ink
    index = design.with_design(chrome_page(), t, site=SITE, rel="index.html")
    assert '<link rel="canonical" href="https://opencrates.org/test/">' in index
    guide = design.with_design(chrome_page(), t, site=SITE, rel="guide/index.html")
    assert 'canonical" href="https://opencrates.org/test/guide/">' in guide
    has = design.with_design(chrome_page(head='<meta name="description" content="mine"><link rel="icon" href="x.svg">'
                                              '<meta property="og:title" content="t"><link rel="canonical" href="c">'), t, site=SITE)
    assert has.count('name="description"') == 1 and has.count('rel="icon"') == 1 and has.count("og:title") == 1 and has.count('rel="canonical"') == 1
    own = design.with_design(chrome_page(), t, site=design.Site(name="Hub", url="https://opencrates.org/", bar=False, favicon="/favicon.svg"))
    assert 'rel="icon" href="/favicon.svg"' in own and "oc-sitebar" not in own.split("</style>")[-1]
    assert "oc-sitebar" not in design.with_design(chrome_page(), t).split("</style>")[-1]     # no site: no chrome


def test_a_page_with_a_site_bar_needs_a_body():
    with pytest.raises(ValueError, match="needs a <body>"):
        design.with_design("<title>t</title><!--THEME-->", design.load(THEME), site=SITE)


@pytest.mark.parametrize("mark,ok", [
    ('<path d="M4 12h16"/><circle cx="12" cy="3" r="1.2" fill="currentColor"/>', True),
    ('<g><rect x="5" y="8" width="14" height="11" rx="3"/></g>', True),
    ('<script>alert(1)</script>', False), ('<path d="M1 1" onload="x()"/>', False), ('<image href="x.png"/>', False),
    ("", False), (12, False), ('text outside a tag', False),
])
def test_a_mark_may_only_hold_svg_shapes(mark, ok):
    problems = design.check(design.load({**THEME, "mark": mark}))
    assert (not any("mark" in p for p in problems)) == ok, problems


def test_a_theme_without_a_good_mark_gets_the_crate():
    assert design.load(THEME).mark == design.icons.PATHS["crate"]
    assert design.load({**THEME, "mark": "<script>x</script>"}).mark == design.icons.PATHS["crate"]


def test_the_favicon_is_a_safe_data_url():
    url = design.chrome.favicon('<path d="M4 12h16" stroke="currentColor"/>', "#B83E0C")
    assert url.startswith("data:image/svg+xml,") and "<" not in url and '"' not in url and "%23B83E0C" in url
    assert "currentColor" not in url and "%23fff" in url


def test_the_reference_page_lists_a_theme_s_sizes_and_motion_apart_from_its_colors():
    t = json.loads(json.dumps(THEME))
    t["own"]["static"].update({"kiosk-target": "64px", "kiosk-ease": "cubic-bezier(.2, 1.6, .4, 1)"})
    t["notes"]["kiosk-target"] = "Kid-sized"
    html = design.page(design.load(t))
    sizes = html[html.index("Test Crate sizes, shapes and motion"):]
    sizes = sizes[:sizes.index("</table>")]
    assert "--tc-kiosk-target</td><td><code>64px</code></td><td class=\"ref-note\">Kid-sized" in sizes
    assert "--tc-kiosk-ease" in sizes and "--tc-screen" not in sizes and "--tc-sky" not in sizes


@pytest.mark.parametrize("mark", ['<circle/data-test="x"/>', '<g><path d="M1 1"/></g><g>', '<path d="M1 1" style="x"/>',
                                  '<path d="M1 1" fill="url(#x)"/>', '<a href="x"><path d="M1 1"/></a>', '<path d="M1 1"/>text'])
def test_a_mark_that_an_html_parser_could_read_differently_is_refused(mark):
    assert any("mark" in p for p in design.check(design.load({**THEME, "mark": mark})))


def test_site_bar_links_must_stay_inside_the_site():
    t = design.load(THEME)
    for bad in ("javascript:void(0)", "https://elsewhere.example/", "//evil.example/x", "/abs"):
        with pytest.raises(ValueError, match="path inside the site"):
            design.with_design(chrome_page(), t, site=design.Site(name="T", url="https://opencrates.org/t/", links=[("x", bad)]))
    with pytest.raises(ValueError, match="web address"):
        design.with_design(chrome_page(), t, site=design.Site(name="T", url="https://opencrates.org/t/", home="javascript:x"))


def test_chrome_reads_the_real_head_and_body_not_comments():
    t = design.load(THEME)
    page = ('<html><head><!-- template starts at <body> --><link rel=\'canonical\' href=\'/preferred\'>'
            '<meta property="og:title" content="mine"><title>T</title></head>'
            '<body data-label="A > B"><a href="#m" class="oc-skip">Skip</a><!--THEME--><!-- rel="icon" --></body></html>')
    out = design.with_design(page, t, site=SITE, rel="guide/reindex.html")
    assert out.count("canonical") == 1 and out.count("og:title") == 1
    assert 'property="og:url" content="https://opencrates.org/test/guide/reindex.html"' in out
    assert 'rel="icon" href="data:' in out and 'name="twitter:card"' in out
    assert out.index('data-label="A > B">') < out.index("Skip</a>") < out.index('<nav class="oc-sitebar"')
    assert "<!-- template starts at <body> -->" in out and out.index("<nav") > out.index("</head>")


def test_equal_paths_mark_the_current_page_and_relative_favicons_follow_depth():
    t = design.load(THEME)
    site = design.Site(name="T", url="https://opencrates.org/t/", links=[("Build guide", "./guide/")], favicon="assets/i.svg")
    out = design.with_design(chrome_page(), t, site=site, rel="guide/index.html")
    assert 'aria-current="page">Build guide</a>' in out and 'rel="icon" href="../assets/i.svg"' in out


def test_the_mission_book_prints_light_with_the_missions_color():
    css = design.PATTERNS["mission-book"].read_text()
    assert ".ocp-book { --mission: var(--oc-print-accent); }" in css
    num = re.findall(r"\.ocp-book \.bstep \.num \{[^}]*\}", css)
    assert num and all("border: 2px solid var(--mission)" in r and "color-mix(in srgb, var(--mission) 18%" in r for r in num)
    # nothing in the book (print rules included) paints a solid dark circle again
    assert not re.search(r"\.bstep \.num[^{]*\{[^}]*background:\s*var\(--oc-print-ink\)", css)
    for sel in (r"\.ocp-book \.bstep \.check", r"\.ocp-book th"):
        assert re.search(sel + r" \{[^}]*color-mix\(in srgb, var\(--mission\) (\d+)%", css), sel
    assert "border: 1.5px solid var(--mission)" in re.search(r"\.ocp-book \.boxes li::before \{[^}]*\}", css)[0]
    assert "color-mix(in srgb, var(--mission) 55%" in re.search(r"\.ocp-book \.page h2 \{[^}]*\}", css)[0]
    # every use of the mission color is a border, or a tint of at most 20% mixed with paper: never a solid area
    for decl in re.findall(r"([a-z-]+):\s*([^;}]*var\(--mission\)[^;}]*)", css):
        prop, value = decl
        if prop.startswith("border"):
            continue
        if prop == "background":
            pct = re.findall(r"var\(--mission\) (\d+)%", value)
            assert "color-mix" in value and pct and all(int(x) <= 20 for x in pct), (prop, value)
            assert value.count("color-mix") == value.count("var(--oc-print-paper))"), (prop, value)   # mixed with paper, not black
    assert not re.search(r"\.ocp-book \.page h2 \{[^}]*border-bottom:[^;}]*(#|black)", css)
