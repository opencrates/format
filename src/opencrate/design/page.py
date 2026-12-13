"""The reference page for one design system: every token in both modes, every contrast pair with its ratio, the
scales, the icons, and each component and pattern drawn with the same CSS the real pages use.

    html = page(theme, kit=kit, home="../", repo="https://github.com/opencrates/skywave")

The page is built with with_design, so it is also a test of the system: if a token is wrong, it shows here.
"""
from __future__ import annotations

import json
import re
from html import escape

from . import FONTS_HREF, MARK, check, contrast, dtcg, pairs, resolved, unit_colors, with_design
from .icons import PATHS, icon

e = lambda v: escape(str(v), quote=True)  # noqa: E731

CSS = """
.ref-top{display:flex;justify-content:space-between;align-items:center;gap:var(--oc-space-3);flex-wrap:wrap}
.ref-hero{padding:clamp(36px,6vw,72px) 0 clamp(28px,4vw,48px)}
.ref-hero h1{margin:var(--oc-space-3) 0}
.ref-links{display:flex;gap:var(--oc-space-3);flex-wrap:wrap;margin-top:var(--oc-space-6)}
.ref-toc{display:flex;flex-wrap:wrap;gap:var(--oc-space-2);list-style:none;margin:0;padding:0}
.ref-toc a{display:inline-block;padding:var(--oc-space-1) var(--oc-space-3);border:var(--oc-border-hair) solid var(--oc-line);border-radius:var(--oc-radius-pill);
  text-decoration:none;color:var(--oc-ink);font-weight:var(--oc-weight-bold);font-size:var(--oc-text-md);min-height:32px}
.ref-toc a:hover{border-color:var(--oc-accent)}
.ref-sec{scroll-margin-top:var(--oc-space-4)}
.ref-sec h2{margin-bottom:var(--oc-space-2)}
.ref-sec > .oc-wrap > h3{margin:var(--oc-space-7) 0 var(--oc-space-3)}
.ref-sec > .oc-wrap > .oc-lede{margin-bottom:var(--oc-space-6)}
.ref-sw{display:inline-block;width:56px;height:32px;border-radius:var(--oc-radius-sm);border:var(--oc-border-hair) solid var(--oc-line);vertical-align:middle}
.ref-swl{display:flex;gap:var(--oc-space-2);align-items:center;font:var(--oc-text-sm) var(--oc-font-mono);white-space:nowrap}
.ref-name{font:var(--oc-weight-bold) var(--oc-text-md) var(--oc-font-mono);white-space:nowrap}
.ref-note{color:var(--oc-ink-muted);font-size:var(--oc-text-md)}
.ref-tbl{width:100%;border-collapse:collapse;font-size:var(--oc-text-base-sm)}
.ref-tbl th,.ref-tbl td{text-align:left;padding:var(--oc-space-2) var(--oc-space-3);border-top:var(--oc-border-hair) solid var(--oc-line);vertical-align:middle}
.ref-tbl thead th{border-top:0;font:var(--oc-weight-bold) var(--oc-text-sm) var(--oc-font-mono);letter-spacing:var(--oc-tracking-label);text-transform:uppercase;color:var(--oc-ink-muted)}
.ref-fixed{table-layout:fixed;min-width:760px}
.ref-fixed td{overflow-wrap:anywhere}
.ref-card{background:var(--oc-surface);border:var(--oc-border-hair) solid var(--oc-line);border-radius:var(--oc-radius-lg);padding:var(--oc-space-2) var(--oc-space-2) var(--oc-space-1);overflow-x:auto}
.ref-pal{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:var(--oc-space-3)}
.ref-pal div{display:grid;gap:var(--oc-space-1)}
.ref-pal i{display:block;height:56px;border-radius:var(--oc-radius-md);border:var(--oc-border-hair) solid var(--oc-line)}
.ref-pal span{font:var(--oc-text-sm) var(--oc-font-mono)}
.ref-sample{display:inline-block;padding:var(--oc-space-1) var(--oc-space-3);border-radius:var(--oc-radius-sm);font-weight:var(--oc-weight-bold);white-space:nowrap}
.ref-pass{color:var(--oc-ok);font-weight:var(--oc-weight-heavy)}
.ref-fail{color:var(--oc-danger);font-weight:var(--oc-weight-heavy)}
.ref-type{display:grid;gap:var(--oc-space-4)}
.ref-type div{display:grid;grid-template-columns:160px 1fr;gap:var(--oc-space-4);align-items:baseline;border-top:var(--oc-border-hair) solid var(--oc-line);padding-top:var(--oc-space-3)}
.ref-bar{height:16px;background:var(--oc-accent);border-radius:var(--oc-radius-xs)}
.ref-boxes{display:flex;flex-wrap:wrap;gap:var(--oc-space-4);align-items:end}
.ref-boxes div{display:grid;gap:var(--oc-space-2);justify-items:center;font:var(--oc-text-sm) var(--oc-font-mono)}
.ref-boxes i{display:block;width:72px;height:72px;background:var(--oc-surface);border:var(--oc-border-thick) solid var(--oc-accent)}
.ref-shadow i{border:0;box-shadow:var(--s)}
.ref-motion{display:grid;gap:var(--oc-space-3)}
.ref-motion div{display:grid;grid-template-columns:160px 1fr;gap:var(--oc-space-4);align-items:center}
.ref-track{height:28px;border-radius:var(--oc-radius-pill);background:var(--oc-sunken);position:relative}
.ref-track i{position:absolute;left:4px;top:4px;width:20px;height:20px;border-radius:50%;background:var(--oc-accent);transition:left var(--d) var(--oc-ease-out)}
.ref-motion:hover .ref-track i,.ref-motion:focus-within .ref-track i{left:calc(100% - 24px)}
.ref-icons{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:var(--oc-space-3)}
.ref-icons div{display:grid;justify-items:center;gap:var(--oc-space-2);padding:var(--oc-space-4) var(--oc-space-2);background:var(--oc-surface);border:var(--oc-border-hair) solid var(--oc-line);border-radius:var(--oc-radius-md);font:var(--oc-text-sm) var(--oc-font-mono)}
.ref-demo{display:grid;gap:var(--oc-space-4);margin-top:var(--oc-space-4)}
.ref-spec{background:var(--oc-surface);border:var(--oc-border-hair) solid var(--oc-line);border-radius:var(--oc-radius-lg);overflow:hidden}
.ref-spec > header{display:flex;justify-content:space-between;gap:var(--oc-space-3);align-items:baseline;flex-wrap:wrap;padding:var(--oc-space-4) var(--oc-space-5);border-bottom:var(--oc-border-hair) solid var(--oc-line)}
.ref-spec > header h3{margin:0}
.ref-spec > header code{color:var(--oc-ink-muted);font-size:var(--oc-text-sm)}
.ref-stage{padding:var(--oc-space-5);display:flex;flex-wrap:wrap;gap:var(--oc-space-3);align-items:center;background:var(--oc-bg)}
.ref-stage.oc-night{background:var(--oc-night)}
.ref-stage.col{display:grid;align-items:stretch}
.ref-use{padding:var(--oc-space-4) var(--oc-space-5);display:grid;gap:var(--oc-space-2);font-size:var(--oc-text-base-sm);border-top:var(--oc-border-hair) solid var(--oc-line)}
.ref-use ul{margin:0;padding-left:var(--oc-space-5);display:grid;gap:var(--oc-space-1)}
.ref-code{margin:0;padding:var(--oc-space-4) var(--oc-space-5);background:var(--oc-sunken);font:var(--oc-text-sm)/1.5 var(--oc-font-mono);overflow-x:auto;white-space:pre}
.ref-dd{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:var(--oc-space-4)}
.ref-rules{display:grid;gap:var(--oc-space-3);margin:0;padding-left:var(--oc-space-5)}
"""

PRINCIPLES = [
    ("Tokens, never raw values", "A page names a token (var(--oc-ink)) instead of a color or a size. Change the token and every page follows; "
     "a crate's theme is just a different set of values."),
    ("Light and dark, always", "Every color has a light and a dark value. A page follows the device until the reader picks one, and the pick "
     "carries across opencrates.org."),
    ("Readable first", "Text passes WCAG 2.2 AA in both modes: 4.5:1, or 3:1 for large bold text, icons and borders that carry meaning. "
     "The check fails the build when a pair drops below."),
    ("Built for kids' hands", "Controls are at least 44px tall, 56px on a touchscreen and 64px on the kiosk; nothing is smaller than 24px. "
     "Motion is short, and stops when the device asks for less."),
    ("One family, many crates", "Every crate shares the type, spacing, shapes and components, and brings its own colors. Someone who has "
     "seen one crate's page already knows how the next one works."),
]

A11Y = [
    "Contrast: text 4.5:1 and large bold text (19px bold, or 24px) 3:1, in both modes. UI parts that carry meaning (focus rings, accent "
    "borders, status dots, icons without words) 3:1. Each pair is listed above and checked by <code>opencrate design check</code>.",
    "Color is never the only signal: a status dot sits next to words, a part still being tested says so, a locked tile shows a lock.",
    "Focus: every control shows a 3px ring in the focus color, 2px outside it; in a night band the ring is glow, in an accent band the "
    "page color, so it always shows. Never remove an outline without drawing another.",
    "Targets: 44px for page controls, 56px on a touchscreen, 64px on the Pi kiosk. Nothing under 24px, and small targets keep their distance.",
    "Motion: 80 to 700ms, ease-out. With reduced motion asked for, the duration tokens drop to 0 and the base stops animations.",
    "Structure: one h1, headings in order, a skip link, landmarks (header, main, footer), lists for lists, tables with headers.",
    "Icons are decorative (aria-hidden) when words sit beside them; a standalone icon gets a label.",
    "Words: plain and short. A grown-up makes the crate, the kid builds what's in it, someone designs a crate.",
]


def _swatch(v: str) -> str:
    return f'<span class="ref-swl"><i class="ref-sw" style="background:{e(v)}"></i>{e(v)}</span>'


def _spec(title: str, cls: str, stage: str, use: list[str], code: str, night=False, col=False) -> str:
    stage_cls = "ref-stage" + (" oc-night" if night else "") + (" col" if col else "")
    uses = "".join(f"<li>{u}</li>" for u in use)
    return (f'<article class="ref-spec"><header><h3>{e(title)}</h3><code>{e(cls)}</code></header>'
            f'<div class="{stage_cls}">{stage}</div><div class="ref-use"><ul>{uses}</ul></div>'
            f'<pre class="ref-code"><code>{e(code.strip())}</code></pre></article>')


COMPONENTS = [
    ("Button", ".oc-btn",
     '<a class="oc-btn" href="#components">Primary</a><a class="oc-btn oc-btn--secondary" href="#components">Secondary</a>'
     '<a class="oc-btn oc-btn--cta" href="#components">Call to action</a><a class="oc-btn oc-btn--accent" href="#components">Accent, large</a>'
     '<button class="oc-btn oc-btn--toy" type="button">Toy button</button><button class="oc-btn oc-btn--sm" type="button">Small</button>'
     '<button class="oc-btn" type="button" disabled>Disabled</button>',
     ["Primary for the one main action in a view; secondary beside it. Call to action for the sign-up link, at most twice a page.",
      "Accent and toy buttons carry 19px bold text, because white on a bright accent only passes as large text. A small accent or toy "
      "button fills with accent-ink instead.",
      "States: hover lifts 1px (toy: 2px with a deeper shadow), press settles, focus shows the ring, disabled is 50% and not clickable.",
      "A link that goes somewhere is an &lt;a&gt;; a control that does something here is a &lt;button type=button&gt;.",
      "Labels are verbs in the reader's words: “Tell us what you'd build”, not “Submit”."],
     '<a class="oc-btn" href="/skywave/">See Skywave</a>\n<a class="oc-btn oc-btn--secondary" href="#how">How it works</a>\n'
     '<button class="oc-btn oc-btn--toy" type="button">Try the alarm</button>'),
    ("Buttons in a night band", ".oc-btn--glow, .oc-btn--on-night",
     '<a class="oc-btn oc-btn--glow" href="#components">Glow</a><a class="oc-btn oc-btn--on-night" href="#components">On night</a>'
     '<a class="oc-btn oc-btn--paper" href="#components">Paper</a>',
     ["In heroes and call-to-action bands, which are dark in both modes. Glow is the main action; on-night is the outline beside it.",
      "Paper is the button inside an accent band."],
     '<section class="oc-band oc-band--night">\n  <a class="oc-btn oc-btn--glow" href="/updates/">Tell us what you\'d build</a>\n</section>', True),
    ("Eyebrow, lede and fine print", ".oc-eyebrow, .oc-lede, .oc-fine",
     '<div class="oc-stack"><p class="oc-eyebrow">Open-source build crates for kids</p><h2>One build that grows every month.</h2>'
     '<p class="oc-lede">A lede says what the section is for, in one or two sentences.</p>'
     '<p class="oc-fine">Fine print: prices are US retail for one of each, checked at the store.</p></div>',
     ["An eyebrow names the section or the audience above a heading. Mono, uppercase, accent-ink (glow in a night band).",
      "A lede is the paragraph right under a heading: larger, muted, at most 62 characters wide.",
      "Fine print is for the disclaimer and the small facts, never for something a reader must do."],
     '<p class="oc-eyebrow">Skywave · for grown-ups</p>\n<h1>Run your own Skywave crate</h1>\n<p class="oc-lede">…</p>', False, True),
    ("Chip, tag, status and badge", ".oc-chip, .oc-tag, .oc-status, .oc-badge",
     '<span class="oc-chip">About 1 hour</span><span class="oc-tag oc-tag--warn">fit being tested</span><span class="oc-tag">estimate</span>'
     '<span class="oc-tag oc-tag--ok">confirmed</span><span class="oc-status"><span class="oc-dot"></span>Ready to try</span>'
     '<span class="oc-status"><span class="oc-dot oc-dot--later"></span>Early idea</span>'
     '<span class="oc-badge">1</span><span class="oc-badge" style="--c:var(--oc-night)">12</span>',
     ["A chip is a plain fact (time, age, store). A tag is a part's state, outlined in the state's color, always with its word.",
      "A status pairs a dot with words: the dot alone never carries the meaning.",
      "A badge is a unit's number on the unit's own color (--c). Its white number needs 3:1, so the check tests every unit color in the kit."],
     '<span class="oc-tag oc-tag--warn">fit being tested</span>\n<span class="oc-badge" style="--c:#3B6FD9">1</span>'),
    ("Card and note", ".oc-card, .oc-note",
     '<div class="oc-grid" style="width:100%"><div class="oc-card"><h3>Keep the lists right</h3><p>Prices move and parts go out of stock.</p></div>'
     '<div class="oc-card oc-card--top"><h3>Accent top</h3><p>For a unit, in its color (--c).</p></div>'
     '<div class="oc-note"><h3>Faster is fine</h3><p>Go as fast as your kid wants.</p></div>'
     '<div class="oc-note oc-note--warn"><b>Before you start</b><p>Unplug the Pi before you fit the cooler.</p></div></div>',
     ["A card groups one idea with its heading. On an alt band, cards switch to the page color so they still stand out.",
      "A note is softer: advice beside the main text. A warning note (dashed, yellow) is for something that could go wrong."],
     '<div class="oc-card"><h3>Title</h3><p>Body</p></div>\n<div class="oc-note oc-note--warn"><b>Heads up</b><p>…</p></div>', False),
    ("Stat and panel", ".oc-stat, .oc-panel",
     '<div class="oc-grid" style="width:100%;--oc-grid-min:180px"><div class="oc-stat"><b>$1,652</b><span>a year in parts</span></div>'
     '<div class="oc-stat"><b>12</b><span>missions</span></div><div class="oc-panel oc-panel--rule"><b>Where it stands:</b> Mission 1 is ready.</div></div>',
     ["A stat is one number with its label. Numbers use tabular figures and never wrap.",
      "A panel is a raised block inside a night band; the rule variant marks a status line."],
     '<div class="oc-stat"><b>$300</b><span>Mission 1</span></div>', True),
    ("Disclosure", ".oc-more",
     '<details class="oc-more" style="width:100%"><summary>What you\'ll need</summary><p>A small screwdriver and an hour.</p></details>',
     ["For detail most readers skip. The summary says what is inside, and the +/– shows the state.",
      "The summary is the whole 44px row, so it is easy to tap."],
     '<details class="oc-more"><summary>What you\'ll need</summary><p>…</p></details>', False, True),
    ("Table", ".oc-table",
     '<div class="oc-scroll" style="width:100%"><table class="oc-table"><thead><tr><th>Part</th><th>Store</th><th class="num">Price</th></tr></thead>'
     '<tbody><tr><td>Raspberry Pi 5, 4 GB</td><td>CanaKit</td><td class="num">$60.00</td></tr><tr><td>Touch Display 2</td><td>PiShop</td>'
     '<td class="num">$60.00</td></tr></tbody></table></div>',
     ["Money and counts sit right-aligned in tabular figures (.num). Wide tables scroll inside .oc-scroll, never the page."],
     '<table class="oc-table">…<td class="num">$60.00</td>…</table>', False, True),
    ("Unit jump list", ".oc-jump",
     '<ul class="oc-jump" style="width:100%"><li><a href="#components" style="--c:#3B6FD9"><b>1</b>Sky Command</a></li>'
     '<li><a href="#components" style="--c:#1E9E8C"><b>2</b>Plane Spotter</a></li><li><a href="#components" style="--c:#C25E10"><b>3</b>Weather Watcher</a></li>'
     '<li><a href="#components" style="--c:#C8406A"><b>4</b>Secret Messages</a></li><li><a href="#components" style="--c:#6C4BD1"><b>5</b>Explorer</a></li>'
     '<li><a href="#components" style="--c:#4A3FA0"><b>6</b>Skywave</a></li></ul>',
     ["Twelve links to the twelve units, six across (three on a tablet, two on a phone), each edged in its unit's color."],
     '<ul class="oc-jump"><li><a href="#mission-1" style="--c:#3B6FD9"><b>1</b>Sky Command</a></li>…</ul>', False, True),
    ("Theme toggle", ".oc-theme",
     '<p class="ref-note">This page\u2019s own toggle is at the top right of the header: one per page, so it isn\u2019t repeated here.</p>',
     ["One per page, in the header. It follows the device until the reader picks; picking the same one again goes back to the device.",
      "It is drawn in currentColor, so it suits a light header and a night hero alike."],
     '<!--THEME-->  (with_design puts the toggle here)'),
]


def _components() -> str:
    out = []
    for c in COMPONENTS:
        title, cls, stage, use, code = c[:5]
        night = c[5] if len(c) > 5 else False
        col = c[6] if len(c) > 6 else False
        out.append(_spec(title, cls, stage, use, code, night, col))
    return "".join(out)


GUIDE = """<div class="ocp-guide"><div class="oc-night" style="padding:var(--oc-space-5);border-radius:var(--oc-radius-lg)">
<div class="two" style="margin-top:0"><div class="who you"><span class="tag">You make the crate</span><h3>Order, print, pack</h3><ul><li>Order each box's parts, one order per store</li><li>Print the book</li></ul></div>
<div class="who kid"><span class="tag">Your kid builds what's in it</span><h3>Open, build, unlock</h3><ul><li>Builds it in about an hour</li></ul></div></div>
<div class="year" role="list" aria-label="Twelve boxes, sized by cost">YEAR</div>
<p class="year-note">The year at a glance: each crate is sized by what its parts cost.</p></div>
<ol class="rhythm" style="margin-top:var(--oc-space-5)"><li><span class="when">1–3 weeks before</span><div><h3>Order the parts</h3><p>One order per store, with how early to order.</p></div></li>
<li><span class="when">Box day</span><div><h3>Pack it and hand it over</h3><p>Half the fun is opening it.</p></div></li></ol>
<div class="boxes" style="margin-top:var(--oc-space-5)"><details class="box" open><summary><span class="oc-badge" style="--c:#3B6FD9">1</span>
<div class="sum-t"><h3>Box 1: the start</h3><span>The base everything else plugs into</span></div><div class="sum-r"><b>$300</b><span>order 1 week ahead</span></div></summary>
<div class="box-body"><div class="facts"><span class="oc-chip">About 1 hour</span><span class="oc-chip">Kid, grown-up helps</span></div>
<div class="order"><table><tbody><tr class="store"><th colspan="2">CanaKit <span>· 3–5 days</span></th><th class="num">$60.00</th></tr>
<tr><td>Raspberry Pi 5, 4 GB<span class="model">The computer</span><span class="oc-tag oc-tag--warn">fit being tested</span></td><td></td><td class="num">$60.00</td></tr></tbody></table></div></div></details></div></div>"""


def page(theme, kit=None, home: str = "../", repo: str = "https://github.com/opencrates/format", title: str | None = None,
         site=None) -> str:
    """The whole reference page for this theme (and its kit's unit colors), ready to write as design/index.html."""
    light, dark = resolved(theme, "light"), resolved(theme, "dark")
    name = theme.name
    title = title or f"{name} design system"
    notes = {k: v for g in theme_groups(theme) for k, v in g["tokens"].items()}
    notes.update({f"{theme.prefix}-{k}": v for k, v in (theme.notes or {}).items()})

    def color_rows(keys, prefix="oc", key=lambda k: k):
        rows = []
        for k in keys:
            n = key(k)
            rows.append(f'<tr><td class="ref-name">--{prefix}-{e(k)}</td><td><span class="ref-sw" style="background:var(--{prefix}-{e(k)})"></span></td>'
                        f'<td>{_swatch(light[n])}</td><td>{_swatch(dark[n])}</td><td class="ref-note">{e(notes.get(n, ""))}</td></tr>')
        return ('<div class="ref-card"><table class="ref-tbl ref-fixed"><colgroup><col style="width:24%"><col style="width:8%"><col style="width:19%">'
                '<col style="width:19%"><col></colgroup><thead><tr><th>Token</th><th>Now</th><th>Light</th><th>Dark</th><th>Use</th></tr></thead>'
                f'<tbody>{"".join(rows)}</tbody></table></div>')

    groups = "".join(f"<h3>{e(g['name'])}</h3>" + color_rows(g["tokens"]) for g in theme_groups(theme) if g["tokens"])
    own = ""
    all_own = [*theme.own.get("static", {}), *theme.own.get("light", {})]
    colorish = lambda v: bool(re.fullmatch(r"#[0-9A-Fa-f]{6}|rgba?\(.*\)|transparent", v))  # noqa: E731
    own_keys = [k for k in all_own if colorish(light[f"{theme.prefix}-{k}"]) or colorish(dark[f"{theme.prefix}-{k}"])]
    other_keys = [k for k in all_own if k not in own_keys]
    others = ""
    if other_keys:
        rows = "".join(f'<tr><td class="ref-name">--{e(theme.prefix)}-{e(k)}</td><td><code>{e(light[f"{theme.prefix}-{k}"])}</code></td>'
                       f'<td class="ref-note">{e((theme.notes or {}).get(k, ""))}</td></tr>' for k in other_keys)
        others = (f'<h3>{e(name)} sizes, shapes and motion</h3>'
                  f'<div class="ref-card"><table class="ref-tbl"><thead><tr><th>Token</th><th>Value</th><th>Use</th></tr></thead>'
                  f'<tbody>{rows}</tbody></table></div>')
    if own_keys:
        poss = "\u2019" if name.endswith("s") else "\u2019s"
        own = (f'<h3>{e(name)}{poss} own tokens</h3><p class="ref-note">Named --{e(theme.prefix)}-*. They hold what only this theme draws.</p>'
               + color_rows(own_keys, theme.prefix, key=lambda k: f"{theme.prefix}-{k}"))

    crows = []
    for p in pairs(theme):
        ok = '<span class="ref-pass">Pass</span>' if p["ok"] else '<span class="ref-fail">Fails</span>'
        sample = (f'<span class="ref-sample" style="color:{e(p["fg_value"])};background:{e(p["bg_value"])}">Aa {e(p["fg"])}</span>'
                  if p["ratio"] else "")
        ratio = f'{p["ratio"]:.2f}:1' if p["ratio"] else "?"
        crows.append(f'<tr><td>{e(p["mode"])}</td><td>{sample}</td><td class="ref-name">{e(p["fg"])} on {e(p["bg"])}</td>'
                     f'<td class="oc-num">{ratio}</td><td class="oc-num">{p["min"]}:1</td><td>{ok}</td><td class="ref-note">{e(p["for"])}</td></tr>')
    contrast_tbl = ('<div class="ref-card"><table class="ref-tbl"><thead><tr><th>Mode</th><th>Sample</th><th>Pair</th><th>Ratio</th><th>Needs</th>'
                    f'<th>Result</th><th>For</th></tr></thead><tbody>{"".join(crows)}</tbody></table></div>')

    units = ""
    if kit is not None:
        cells = []
        for label, color in unit_colors(kit):
            try:
                r = contrast(theme.units["text"], color)
                res = f'{r:.2f}:1 ' + ('<span class="ref-pass">Pass</span>' if r + 1e-9 >= float(theme.units["min"]) else '<span class="ref-fail">Fails</span>')
            except ValueError:
                res = '<span class="ref-fail">not a #RRGGBB color</span>'
            n = label.split(" (")[0].split(" ")[-1]
            cells.append(f'<tr><td><span class="oc-badge oc-badge--sm" style="--c:{e(color)}">{e(n[:2])}</span></td><td>{e(label)}</td>'
                         f'<td>{_swatch(color)}</td><td>{res}</td></tr>')
        units = (f'<h3>Unit colors</h3><p class="ref-note">Each {e(kit.unit.name.lower())}\'s color comes from its kit file. Its badge '
                 f'carries a {e(theme.units["text"])} number, which needs {theme.units["min"]}:1.</p><div class="ref-card"><table class="ref-tbl">'
                 f'<thead><tr><th>Badge</th><th>Where</th><th>Color</th><th>Contrast</th></tr></thead><tbody>{"".join(cells)}</tbody></table></div>')

    from . import FOUNDATION
    base_palette = json.loads(FOUNDATION.read_text())["palette"]
    pal = "".join(f'<div><i style="background:var(--{p}-{e(k)})"></i><span>--{p}-{e(k)}<br>{e(light[k])}</span></div>'
                  for k in theme.palette for p in ["oc" if k in base_palette else theme.prefix])

    s = theme.scales
    type_rows = "".join(f'<div><span class="ref-name">--oc-text-{e(k)}<br><span class="ref-note">{e(v)}</span></span>'
                        f'<span style="font-size:var(--oc-text-{e(k)});font-family:{"var(--oc-font-display)" if k in ("h1", "h2", "h3", "hero", "stat") else "var(--oc-font-body)"};'
                        f'font-weight:{"700" if k in ("h1", "h2", "h3", "hero", "stat") else "400"};line-height:1.15">Twelve boxes, one build</span></div>'
                        for k, v in s["text"].items())
    fonts = "".join(f'<div><span class="ref-name">--oc-font-{e(k)}</span><span style="font-family:var(--oc-font-{e(k)});font-size:24px;font-weight:700">'
                    f'{e(dict(display="Sky Command 0123", body="Your kid builds what’s in it.", mono="M01 · 162.550 MHz").get(k, k))}</span></div>'
                    for k in s["font"])
    weights = "".join(f'<div><span class="ref-name">--oc-weight-{e(k)}<br><span class="ref-note">{e(v)}</span></span>'
                      f'<span style="font-weight:{e(v)};font-size:20px">Open the box and build</span></div>' for k, v in s["weight"].items())
    space = "".join(f'<tr><td class="ref-name">--oc-space-{e(k)}</td><td class="oc-num">{e(v)}</td><td style="width:60%"><div class="ref-bar" style="width:{e(v)}"></div></td></tr>'
                    for k, v in s["space"].items() if v != "0")
    radius = "".join(f'<div><i style="border-radius:var(--oc-radius-{e(k)})"></i>{e(k)} · {e(v)}</div>' for k, v in s["radius"].items())
    shadow = "".join(f'<div><i style="--s:var(--oc-shadow-{n})"></i>shadow-{n}</div>' for n in (1, 2, 3))
    motion = "".join(f'<div><span class="ref-name">--oc-duration-{e(k)}<br><span class="ref-note">{e(v)}</span></span><div class="ref-track"><i style="--d:var(--oc-duration-{e(k)})"></i></div></div>'
                     for k, v in s["duration"].items())
    eases = "".join(f'<tr><td class="ref-name">--oc-ease-{e(k)}</td><td><code>{e(v)}</code></td></tr>' for k, v in s["ease"].items())
    layout = "".join(f'<tr><td class="ref-name">--oc-layout-{e(k)}</td><td><code>{e(v)}</code></td></tr>' for k, v in s["layout"].items())
    bps = "".join(f'<tr><td class="ref-name">{e(k)}</td><td class="oc-num">{e(v)}px</td><td class="ref-note">{BP_NOTE.get(k, "")}</td></tr>'
                  for k, v in theme.breakpoints.items())
    targets = "".join(f'<tr><td class="ref-name">--oc-target-{e(k)}</td><td class="oc-num">{e(v)}</td><td class="ref-note">{TARGET_NOTE.get(k, "")}</td></tr>'
                      for k, v in s["target"].items())
    icons = "".join(f'<div>{icon(n, cls="oc-icon oc-icon--xl")}{e(n)}</div>' for n in PATHS)
    year = "".join(f'<a class="crate" href="#patterns" role="listitem"><i style="height:{h}%"></i><b>{i + 1}</b></a>'
                   for i, h in enumerate((40, 70, 55, 38, 46, 64, 100, 58, 72, 30, 52, 44)))

    sections = [
        ("principles", "Principles", "Five rules every page keeps.",
         '<div class="oc-grid">' + "".join(f'<div class="oc-card"><h3>{e(t)}</h3><p class="ref-note">{e(b)}</p></div>' for t, b in PRINCIPLES) + "</div>"),
        ("color", "Color", "Semantic tokens: what a color is for, with its light and dark value. The Now column follows the toggle.",
         groups + own + others + units + f'<h3>Palette</h3><p class="ref-note">The named colors the tokens are made from: the foundation’s are --oc-*, a theme’s own are under its prefix. Pages use the tokens above; only illustrations reach for these.</p><div class="ref-pal">{pal}</div>'),
        ("contrast", "Contrast", "Every pair a page puts together, in both modes, against WCAG 2.2 AA. <code>opencrate design check</code> fails the build on any Fails.",
         contrast_tbl),
        ("type", "Type", "Chakra Petch for titles and numbers, Nunito for reading, JetBrains Mono for labels and codes. Body text is 17px at 1.55.",
         f'<div class="ref-type">{fonts}</div><h3>Scale</h3><div class="ref-type">{type_rows}</div><h3>Weights</h3><div class="ref-type">{weights}</div>'),
        ("space", "Space, shape and depth", "A 4px grid. Corners get rounder as things get bigger. Shadows are rare: only what floats.",
         f'<div class="ref-card"><table class="ref-tbl"><tbody>{space}</tbody></table></div><h3>Radius</h3><div class="ref-boxes">{radius}</div>'
         f'<h3>Elevation</h3><div class="ref-boxes ref-shadow">{shadow}</div>'),
        ("motion", "Motion", "Short and calm. Hover or focus a row to see each duration. With reduced motion on, every duration is 0.",
         f'<div class="ref-motion" tabindex="0">{motion}</div><h3>Easing</h3><div class="ref-card"><table class="ref-tbl"><tbody>{eases}</tbody></table></div>'),
        ("layout", "Layout and targets", "One column, 980px for reading (1160px for wide pages), with gutters that grow with the screen.",
         f'<div class="ref-dd"><div class="ref-card"><table class="ref-tbl"><tbody>{layout}</tbody></table></div>'
         f'<div class="ref-card"><table class="ref-tbl"><thead><tr><th>Breakpoint</th><th>Width</th><th>Use</th></tr></thead><tbody>{bps}</tbody></table></div>'
         f'<div class="ref-card"><table class="ref-tbl"><thead><tr><th>Target</th><th>Size</th><th>Where</th></tr></thead><tbody>{targets}</tbody></table></div></div>'),
        ("icons", "Iconography", "A 24px grid, 2px round strokes, no fills, drawn in currentColor so an icon takes its text's color and size.",
         f'<div class="ref-icons">{icons}</div>'),
        ("components", "Components", "The shared building blocks, drawn here with the same CSS the pages use.", f'<div class="ref-demo">{_components()}</div>'),
        ("patterns", "Patterns", "Bigger pieces made of components. The crate guide is every crate's page for grown-ups (crate.html).",
         GUIDE.replace("YEAR", year)),
        ("a11y", "Accessibility", "What every page keeps, checked by tests where a machine can check it.",
         '<ol class="ref-rules">' + "".join(f"<li>{r}</li>" for r in A11Y) + "</ol>"),
    ]
    toc = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t, *_ in sections)
    body = "".join(f'<section class="oc-band{" oc-band--alt" if n % 2 else ""} ref-sec" id="{i}"><div class="oc-wrap oc-wrap--wide">'
                   f'<h2>{t}</h2><p class="oc-lede">{lede}</p>{content}</div></section>' for n, (i, t, lede, content) in enumerate(sections))
    problems = check(theme, kit)
    state = ('<span class="oc-status"><span class="oc-dot"></span>Every check passes</span>' if not problems else
             f'<span class="oc-status"><span class="oc-dot oc-dot--later"></span>{len(problems)} checks fail</span>')
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{e(name)}'s design system: tokens, type, color in light and dark, components and accessibility rules.">
<title>{e(title)}</title>
<!--oc:pattern:crate-guide-->
<style>{CSS}</style>
</head>
<body>
<a class="oc-skip" href="#main">Skip to the page</a>
<header class="oc-night ref-hero">
  <div class="oc-wrap oc-wrap--wide">
    <div class="ref-top"><p class="oc-eyebrow">{e(name)} · design system</p>{MARK}</div>
    <h1>{e(title[0].upper() + title[1:])}</h1>
    <p class="oc-lede">{e(theme.about)}</p>
    <div class="ref-links"><a class="oc-btn oc-btn--glow" href="tokens.json">Download the tokens (JSON)</a>
    <a class="oc-btn oc-btn--on-night" href="{e(repo)}">Source on GitHub</a><a class="oc-btn oc-btn--on-night" href="{e(home)}">Back to {e(name)}</a></div>
    <p class="year-note" style="margin-top:var(--oc-space-5);color:var(--oc-on-night-muted)">{state}</p>
  </div>
</header>
<nav class="oc-band" aria-label="On this page" style="padding-block:var(--oc-space-5)"><div class="oc-wrap oc-wrap--wide"><ul class="ref-toc">{toc}</ul></div></nav>
<main id="main">{body}</main>
<footer class="oc-footer"><div class="oc-wrap oc-wrap--wide"><p>Built from the Open Crates foundation (opencrate {e(_version())}) and {e(name)}'s theme. Tokens in the
W3C design-tokens format: <a href="tokens.json">tokens.json</a>. Fonts: <a href="{e(FONTS_HREF)}">Google Fonts</a>, SIL Open Font License.</p></div></footer>
</body>
</html>
"""
    return with_design(html, theme, site=site, rel="design/index.html")


BP_NOTE = {"sm": "Phones: two-up grids go to one", "md": "Large phones: table cells tighten", "lg": "Tablets: six-across lists go to three",
           "xl": "Desktops"}
TARGET_NOTE = {"min": "Any page control", "touch": "Touchscreen controls", "kiosk": "The Pi kiosk (Command Center)"}


def theme_groups(theme) -> list[dict]:
    from . import FOUNDATION
    base = json.loads(FOUNDATION.read_text()).get("groups", [])
    out = [{"name": g["name"], "tokens": dict(g["tokens"])} for g in base]
    return out


def tokens_json(theme) -> str:
    return json.dumps(dtcg(theme), indent=2, ensure_ascii=False) + "\n"


def _version() -> str:
    from .. import __version__
    return __version__
