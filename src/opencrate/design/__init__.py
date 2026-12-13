"""The Open Crates design system: one foundation of tokens, base styles and components, and a theme per crate.

    from opencrate import design
    theme = design.load("design/theme.json")     # the foundation with this crate's theme on top
    page = design.with_design(page, theme)        # fonts, tokens, base, components and the light/dark toggle
    problems = design.check(theme, kit)           # contrast and token rules; empty means it passes

Tokens are CSS custom properties. The foundation's are named --oc-*; a theme's own extras use the theme's prefix
(Skywave's are --sw-*). A page uses tokens, never raw colors or sizes. DESIGN.md is the guide.

A theme file (JSON) can set:
- name, slug, about, prefix: what it is, and the prefix for its own tokens;
- palette: named colors (added to the foundation's, or replacing one with the same name);
- modes: light and dark values for the foundation's semantic tokens ("{name}" refers to a palette color or
  another token in the same mode);
- own: the theme's own tokens, {"static": {...}, "light": {...}, "dark": {...}}, written --<prefix>-<name>;
- contrast: more pairs to check, as {"fg", "bg", "min", "for"};
- units: the text color drawn on each unit's color badge, and the contrast it needs.
A theme never changes the foundation's scales (type, space, radius, motion, layout): it may add new keys to them.
"""
from __future__ import annotations

import copy
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from html import unescape as html_unescape

from . import chrome, icons
from .chrome import Site
from .toggle import CSS as TOGGLE_CSS
from .toggle import JS as TOGGLE_JS
from .toggle import MARK, TOGGLE

HERE = Path(__file__).resolve().parent
FOUNDATION = HERE / "foundation.json"
PATTERNS = {p.stem: p for p in sorted((HERE / "patterns").glob("*.css"))}
FONTS_HREF = ("https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@500;600;700"
              "&family=Nunito:wght@400;600;700;800;900&family=JetBrains+Mono:wght@500;700&display=swap")
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         f'<link rel="stylesheet" href="{FONTS_HREF.replace("&", "&amp;")}">')
PATTERN_MARK = re.compile(r"<!--oc:pattern:([a-z0-9-]+)-->")
HEX = re.compile(r"#[0-9A-Fa-f]{6}")
REF = re.compile(r"\{([a-z0-9-]+)\}")
NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
MODES = ("light", "dark")

__all__ = ["page", "tokens_json", "icon", "Site", "Theme", "load", "css", "tokens_css", "head", "with_design", "check", "contrast", "resolved",
           "dtcg", "undefined_tokens", "FONTS", "FONTS_HREF", "MARK", "TOGGLE", "TOGGLE_CSS", "TOGGLE_JS", "PATTERNS"]


@dataclass
class Theme:
    name: str
    slug: str
    about: str
    prefix: str
    palette: dict
    modes: dict
    scales: dict
    breakpoints: dict
    units: dict
    contrast: list
    own: dict = field(default_factory=lambda: {"static": {}, "light": {}, "dark": {}})
    notes: dict = field(default_factory=dict)          # what each of the theme's own tokens is for (docs)
    problems: list = field(default_factory=list)      # what loading found wrong; check() reports them
    source: str = ""
    mark: str = ""                                     # the crate's icon, SVG shapes on the 24px grid (favicon, site bar)


def _read(path: Path | str | dict) -> dict:
    if isinstance(path, dict):
        data = copy.deepcopy(path)
    else:
        try:
            data = json.loads(Path(path).read_text())
        except json.JSONDecodeError as x:
            raise ValueError(f"{path}: not valid JSON ({x.msg}, line {x.lineno})") from None
    if not isinstance(data, dict):
        raise ValueError(f"{path}: a theme is a JSON object, like {{\"name\": \"My Crate\", \"prefix\": \"mc\"}}")
    return data


# A theme's prefix names its own tokens (--<prefix>-<name>), so it can't be the foundation's or clash with a token group.
RESERVED_PREFIXES = {"oc", "color", "palette", "hub-crate", "print", "unit"}
PREFIX = re.compile(r"[a-z]{2,8}")
BAD_VALUE = re.compile(r"[<>{};\n\\]")        # what could end a declaration, a rule or the <style> element


def load(theme: Path | str | dict | None = None) -> Theme:
    """The foundation, with a crate's theme (a path to its JSON, or the dict itself) on top. None: the foundation."""
    base = _read(FOUNDATION)
    t = _read(theme) if theme is not None else {}
    problems = []
    base_groups = set(base["scales"])
    for k in t:
        if k not in {"name", "slug", "about", "prefix", "palette", "modes", "own", "contrast", "units", "scales", "notes", "mark", "$comment"}:
            problems.append(f"theme: unknown field {k!r}")
    scales = copy.deepcopy(base["scales"])
    for group, values in (t.get("scales") or {}).items():
        if group not in scales:
            scales[group] = dict(values)
            continue
        for k, v in values.items():
            if k in scales[group] and scales[group][k] != v:
                problems.append(f"theme: scales.{group}.{k} is the foundation's; a theme may add keys, not change them")
            else:
                scales[group][k] = v
    for m in t.get("modes") or {}:
        if m not in MODES:
            problems.append(f"theme: modes.{m} isn't a mode; there are light and dark")
    modes = {m: {**base["modes"][m], **((t.get("modes") or {}).get(m) or {})} for m in MODES}
    for m in MODES:
        for k in (t.get("modes") or {}).get(m) or {}:
            if k not in base["modes"][m]:
                problems.append(f"theme: modes.{m}.{k} isn't a foundation token; put a theme's own tokens under own")
    own = {"static": {}, "light": {}, "dark": {}, **(t.get("own") or {})}
    for scope in list(own):
        if scope not in ("static", *MODES):
            problems.append(f"theme: own.{scope} isn't a scope; there are static, light and dark")
            own.pop(scope)
    prefix = t.get("prefix", "oc" if theme is None else "")
    if theme is not None and (not isinstance(prefix, str) or not PREFIX.fullmatch(prefix)
                              or prefix in RESERVED_PREFIXES | base_groups):
        problems.append("theme: prefix should be a short lowercase word of its own (2 to 8 letters), like sw; "
                        "oc and the names of token groups are taken")
    if "mark" in t:
        problems += chrome.mark_problems(t["mark"])
    for k in t.get("palette") or {}:
        if k in base["modes"]["light"] or not NAME.fullmatch(str(k)):
            problems.append(f"theme: palette color {k!r} needs a name of its own (lowercase words joined by -), "
                            "not a semantic token's")
    for scope in own.values():
        for k in scope:
            if not NAME.fullmatch(k):
                problems.append(f"theme: own token name {k!r} should be lowercase words joined by -")
    return Theme(name=t.get("name", base["name"]), slug=t.get("slug", base["slug"]), about=t.get("about", base["about"]),
                 prefix=prefix or "x", palette={**base["palette"], **(t.get("palette") or {})}, modes=modes,
                 scales=scales, breakpoints=base["breakpoints"], units={**base["units"], **(t.get("units") or {})},
                 contrast=base["contrast"] + list(t.get("contrast") or []), own=own, notes=dict(t.get("notes") or {}),
                 mark=chrome.clean_mark(t["mark"]) if not chrome.mark_problems(t.get("mark")) else icons.PATHS["crate"],
                 problems=problems,
                 source=str(theme) if isinstance(theme, (str, Path)) else "")


def resolved(theme: Theme, mode: str) -> dict:
    """Every color-ish token for one mode, references followed: palette names, semantic tokens (bare names) and the
    theme's own tokens (<prefix>-<name>)."""
    raw = dict(theme.palette)
    raw.update(theme.modes[mode])
    for scope in ("static", mode):
        raw.update({f"{theme.prefix}-{k}": v for k, v in theme.own.get(scope, {}).items()})
    out: dict = {}

    def get(name, seen=()):
        if name in out:
            return out[name]
        if name in seen:
            raise ValueError(f"{mode}: {' -> '.join(seen + (name,))} goes round in a circle")
        if name not in raw:
            raise ValueError(f"{mode}: {{{name}}} doesn't name a palette color or token")
        v = str(raw[name])
        v = REF.sub(lambda m: get(m.group(1), seen + (name,)), v)
        out[name] = v
        return v
    for k in raw:
        get(k)
    return out


def _value_problems(theme: Theme) -> list[str]:
    """Values that would break the CSS they go into, and static values that secretly change with the mode."""
    out = []
    light, dark = resolved(theme, "light"), resolved(theme, "dark")
    for name, v in sorted({(n, v) for r in (light, dark) for n, v in r.items()}):
        if BAD_VALUE.search(v):
            out.append(f"theme: {name} is {v!r}; a token value can't hold < > {{ }} ; a backslash or a new line")
    for group, values in theme.scales.items():
        for k, v in values.items():
            if BAD_VALUE.search(str(v)):
                out.append(f"theme: scales.{group}.{k} is {v!r}; a token value can't hold < > {{ }} ; a backslash or a new line")
    fixed = list(theme.palette) + [f"{theme.prefix}-{k}" for k in theme.own.get("static", {})]
    for name in fixed:
        if light[name] != dark[name]:
            out.append(f"theme: {name} is the same in both modes, but it refers to a token that isn't "
                       f"({light[name]} in light, {dark[name]} in dark); give it a light and a dark value instead")
    return out


def _decls(d: dict, prefix: str) -> str:
    return "".join(f"--{prefix}-{k}:{v};" for k, v in d.items())


def tokens_css(theme: Theme) -> str:
    """The tokens as custom properties: light on :root, dark for the device setting and for the toggle's pick."""
    light, dark = resolved(theme, "light"), resolved(theme, "dark")
    base = json.loads(FOUNDATION.read_text())["palette"]
    static = _decls({k: light[k] for k in theme.palette if k in base}, "oc")
    static += _decls({k: light[k] for k in theme.palette if k not in base}, theme.prefix)
    for group, values in theme.scales.items():
        static += _decls({f"{group}-{k}": v for k, v in values.items()}, "oc")
    static += f"--oc-unit-text:{theme.units['text']};"
    # paper stays paper: the printed book uses the light mode's ink, accent and soft fill in both modes
    static += _decls({"print-ink": light["ink"], "print-accent": light["accent-ink"], "print-soft": light["sunken"]}, "oc")
    static += _decls({k: light[f"{theme.prefix}-{k}"] for k in theme.own.get("static", {})}, theme.prefix)

    def mode(r, m):
        return (_decls({k: r[k] for k in theme.modes[m]}, "oc")
                + _decls({k: r[f"{theme.prefix}-{k}"] for k in theme.own.get(m, {})}, theme.prefix))
    d = mode(dark, "dark")
    motion = _decls({f"duration-{k}": "0ms" for k in theme.scales["duration"]}, "oc")
    # :where() keeps the dark blocks as specific as :root, so a page that sets a token on :root after these wins in
    # both modes, as it does in light
    return (f":root{{color-scheme:light;{static}{mode(light, 'light')}}}"
            f"@media (prefers-color-scheme:dark){{:root:where(:not([data-theme=light])){{color-scheme:dark;{d}}}}}"
            f":root:where([data-theme=dark]){{color-scheme:dark;{d}}}"
            f"@media (prefers-reduced-motion:reduce){{:root{{{motion}}}}}")


def _css_file(name: str) -> str:
    return (HERE / name).read_text()


def css(theme: Theme, patterns=()) -> str:
    """Everything a page needs from the system: tokens, base, components, the toggle, and any patterns it asks for."""
    unknown = [p for p in patterns if p not in PATTERNS]
    if unknown:
        raise ValueError(f"no pattern named {', '.join(unknown)} (there are: {', '.join(PATTERNS)})")
    parts = [tokens_css(theme), _css_file("base.css"), _css_file("components.css"), TOGGLE_CSS]
    parts += [PATTERNS[p].read_text() for p in patterns]
    return _minify("\n".join(parts))


STRING = re.compile(r'/\*.*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', re.S)


def _minify(text: str) -> str:
    """Comments and needless spaces out; quoted strings (font names, content) kept exactly as written."""
    out, last = [], 0
    for m in STRING.finditer(text):
        out.append(_squeeze(text[last:m.start()]))
        if not m.group(0).startswith("/*"):
            out.append(m.group(0))
        last = m.end()
    out.append(_squeeze(text[last:]))
    return "".join(out).replace(";}", "}").strip()


def _squeeze(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s*([{};,>])\s*", r"\1", text)
    text = re.sub(r":\s+", ":", text)
    return re.sub(r"\s+!important", "!important", text)


def head(theme: Theme, patterns=()) -> str:
    """What goes in a page's head, before its own styles: fonts, the system's CSS and the toggle script."""
    return f"{FONTS}<style>{css(theme, patterns)}</style><script>{TOGGLE_JS}</script>"


def with_design(page: str, theme: Theme, site: "chrome.Site | None" = None, rel: str = "index.html") -> str:
    """The page with the system in its head (just before the <title>) and the toggle where its <!--THEME--> mark is.
    A page asks for a pattern's CSS with a <!--oc:pattern:NAME--> mark anywhere in it.

    With a `site` (chrome.Site), the page also gets the shared chrome: a favicon from the theme's mark, the
    description, canonical address and link preview it lacks, and the site bar at the top. `rel` is the page's
    path inside the site, for its links and its address."""
    if page.count(MARK) != 1:
        raise ValueError(f"a page needs exactly one {MARK} for the light/dark toggle; this one has {page.count(MARK)}")
    if "<title" not in page:
        raise ValueError("a page needs a <title> in its head; the design system goes just before it")
    patterns = tuple(dict.fromkeys(PATTERN_MARK.findall(page)))
    page = PATTERN_MARK.sub("", page)
    extra = ""
    if site is not None:
        m = re.search(r"<title[^>]*>(.*?)</title>", page, re.S)
        title = html_unescape(m.group(1)).strip() if m else site.name
        icon = chrome.favicon(theme.mark, resolved(theme, "light")["accent-ink"])
        extra = chrome.head_tags(page, site, rel, title, icon)
        if site.bar:
            page = chrome.add_bar(page, chrome.bar(site, rel, theme.mark))
    return page.replace("<title", extra + head(theme, patterns) + "<title", 1).replace(MARK, TOGGLE, 1)


# ---- contrast (WCAG 2.2) ----

def _lum(hex_: str) -> float:
    h = hex_.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: str, b: str) -> float:
    """The WCAG contrast ratio of two #RRGGBB colors, from 1 to 21."""
    for x in (a, b):
        if not HEX.fullmatch(x):
            raise ValueError(f"{x!r} isn't a #RRGGBB color")
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _down(ratio: float, need: float) -> str:
    """A failing ratio to two places; rounded down when rounding would make it look like it reached what it needs
    (2.996 against 3 reads 2.99, not 3.00)."""
    shown = f"{ratio:.2f}"
    return f"{math.floor(ratio * 100) / 100:.2f}" if float(shown) >= need else shown


def pairs(theme: Theme) -> list[dict]:
    """Each contrast pair in each mode, with its ratio and whether it passes."""
    out = []
    for m in MODES:
        r = resolved(theme, m)
        for p in theme.contrast:
            fg, bg = r.get(p["fg"]), r.get(p["bg"])
            row = {**p, "mode": m, "fg_value": fg, "bg_value": bg, "ratio": None, "ok": False}
            if fg and bg and HEX.fullmatch(fg) and HEX.fullmatch(bg):
                row["ratio"] = contrast(fg, bg)
                row["ok"] = row["ratio"] + 1e-9 >= p["min"]
            out.append(row)
    return out


def unit_colors(kit) -> list[tuple[str, str]]:
    """(label, color) for every unit and rank color in a kit."""
    out = []
    for u in getattr(kit, "units", []) or []:
        if isinstance(u, dict) and u.get("color"):
            out.append((f"{kit.unit.name} {kit.n(u)} ({u.get('_file', '?')})", str(u["color"])))
    for r in getattr(kit, "ranks", []) or []:
        if isinstance(r, dict) and r.get("color"):
            out.append((f"rank {r.get('name', '?')} (ranks.yaml)", str(r["color"])))
    return out


def check(theme: Theme, kit=None) -> list[str]:
    """Everything wrong with a theme (and the unit colors in a kit, if given). Empty means it passes."""
    problems = list(theme.problems)
    try:
        for m in MODES:
            resolved(theme, m)
    except ValueError as x:
        return problems + [f"theme: {x}"]
    problems += _value_problems(theme)
    for m in MODES:
        missing = sorted(set(theme.modes["light"]) ^ set(theme.modes[m]))
        if missing:
            problems.append(f"theme: {m} lacks {', '.join(missing)}")
        own_l, own_m = set(theme.own.get("light", {})), set(theme.own.get(m, {}))
        if own_l ^ own_m:
            problems.append(f"theme: own tokens {', '.join(sorted(own_l ^ own_m))} need a light and a dark value")
    for p in pairs(theme):
        if p["ratio"] is None:
            problems.append(f"contrast ({p['mode']}): {p['fg']} on {p['bg']} isn't two #RRGGBB colors "
                            f"({p['fg_value']} on {p['bg_value']})")
        elif not p["ok"]:
            problems.append(f"contrast ({p['mode']}): {p['fg']} {p['fg_value']} on {p['bg']} {p['bg_value']} is "
                            f"{_down(p['ratio'], p['min'])}:1; {p['for']} needs {p['min']}:1")
    if kit is not None:
        text, need = theme.units["text"], float(theme.units["min"])
        for label, color in unit_colors(kit):
            if not HEX.fullmatch(color):
                problems.append(f"units: {label} color {color!r} isn't a #RRGGBB color")
                continue
            ratio = contrast(text, color)
            if ratio + 1e-9 < need:
                problems.append(f"units: {label} color {color} is {_down(ratio, need)}:1 against {text}; "
                                f"{theme.units['for']} needs {need}:1")
    return problems


LOCAL_VARS = {"c", "s", "d", "pc", "oc-grid-min"}     # set per element in a style="" attribute (a unit's color, etc.)


def undefined_tokens(page: str) -> set[str]:
    """Custom properties a built page uses but never defines (a typo, or a token renamed away)."""
    used = set(re.findall(r"var\(\s*--([a-zA-Z0-9-]+)", page))
    defined = set(re.findall(r"--([a-zA-Z0-9-]+)\s*:", page))
    return {u for u in used - defined if u not in LOCAL_VARS}


# ---- export ----

def _dtcg_color(v: str):
    """A CSS color as a DTCG color value (sRGB components 0 to 1), or None if it isn't #RRGGBB or rgba()."""
    if HEX.fullmatch(v):
        rgb = [int(v[i:i + 2], 16) for i in (1, 3, 5)]
        return {"colorSpace": "srgb", "components": [round(c / 255, 4) for c in rgb], "alpha": 1, "hex": v.upper()}
    m = re.fullmatch(r"rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)", v.replace(" ", ""))
    if m:
        rgb = [int(m[i]) for i in (1, 2, 3)]
        return {"colorSpace": "srgb", "components": [round(c / 255, 4) for c in rgb], "alpha": float(m[4]),
                "hex": "#" + "".join(f"{c:02X}" for c in rgb)}
    return None


def _dtcg_value(group: str, v: str):
    """(type, value) for one scale token, in the DTCG format; (None, v) for a CSS expression with no DTCG type."""
    num = re.fullmatch(r"(-?[\d.]+)(px|rem|ms|s)", v)
    if group in ("duration",) and num and num[2] in ("ms", "s"):
        return "duration", {"value": float(num[1]) if "." in num[1] else int(num[1]), "unit": num[2]}
    if num and num[2] in ("px", "rem"):
        return "dimension", {"value": float(num[1]) if "." in num[1] else int(num[1]), "unit": num[2]}
    if group == "space" and v == "0":
        return "dimension", {"value": 0, "unit": "px"}
    if group == "font":
        return "fontFamily", [f.strip().strip('"') for f in v.split(",")]
    if group == "weight":
        return "fontWeight", int(v)
    if group == "ease":
        m = re.fullmatch(r"cubic-bezier\(([^)]*)\)", v)
        if m:
            return "cubicBezier", [float(x) for x in m[1].split(",")]
    if re.fullmatch(r"-?[\d.]+", v):
        return "number", float(v)
    return None, v


def dtcg(theme: Theme) -> dict:
    """The tokens in the W3C Design Tokens Community Group format (2025.10), for design tools (Tokens Studio for
    Figma, Style Dictionary). Colors carry their light and dark values; a CSS expression (clamp(), a shadow, a
    transparent overlay) is kept as text in $extensions, untyped."""
    light, dark = resolved(theme, "light"), resolved(theme, "dark")

    def token(lv: str, dv: str | None = None):
        c = _dtcg_color(lv)
        t = {"$type": "color", "$value": c} if c else {"$value": lv, "$extensions": {"org.opencrates.css": lv}}
        if not c:
            t.pop("$value")
        if dv is not None:
            t.setdefault("$extensions", {})["org.opencrates.mode"] = {"light": lv, "dark": dv}
        return t
    base_palette = json.loads(FOUNDATION.read_text())["palette"]
    out = {"$description": theme.about,
           "palette": {k: token(light[k]) for k in theme.palette if k in base_palette},
           "color": {k: token(light[k], dark[k]) for k in theme.modes["light"]}}
    own_palette = {k: token(light[k]) for k in theme.palette if k not in base_palette}
    for g, values in theme.scales.items():
        group = {}
        for k, v in values.items():
            typ, val = _dtcg_value(g, str(v))
            group[k] = {"$type": typ, "$value": val} if typ else {"$extensions": {"org.opencrates.css": val}}
        out[g] = group
    own = dict(own_palette)
    for k in theme.own.get("static", {}):
        own[k] = token(light[f"{theme.prefix}-{k}"])
    for k in theme.own.get("light", {}):
        own[k] = token(light[f"{theme.prefix}-{k}"], dark[f"{theme.prefix}-{k}"])
    if own:
        out[theme.prefix] = own
    return out


from .icons import icon  # noqa: E402
from .page import page, tokens_json  # noqa: E402
