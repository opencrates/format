# The Open Crates design system

One foundation every crate's pages are built on, and one theme per crate on top of it. The foundation holds the
type, spacing, shapes, motion, accessibility rules and components; a theme holds a crate's colors and the few
tokens only that crate draws. Every crate's pages look like one family, and each still looks like itself.

- **Reference pages**, generated from the tokens and drawn with the same CSS as the real pages:
  [Open Crates](https://opencrates.org/design/), [Skywave](https://opencrates.org/skywave/design/),
  [Patch](https://opencrates.org/patch/design/), [LayerUp](https://opencrates.org/layerup/design/). Each shows every
  token in light and dark, every contrast pair with its ratio, and each component.
- **Source**: `src/opencrate/design/`: `foundation.json` (the tokens), `base.css`, `components.css`,
  `patterns/*.css`, `icons.py`, `toggle.py` (the light/dark toggle), and `page.py` (the reference page).
- **Tokens for design tools**: each reference page links its `tokens.json` in the W3C Design Tokens format
  (2025.10: colors as sRGB components, dimensions and durations as value and unit), which Tokens Studio for Figma
  and Style Dictionary read. Colors carry their light and dark values in `$extensions` (`org.opencrates.mode`); a
  CSS expression such as `clamp()` or a shadow is kept as text there (`org.opencrates.css`).

## Principles

1. **Tokens, never raw values.** A page names a token, `var(--oc-ink)`, instead of a color or a size. Change a
   token and every page follows. A crate's theme is only a different set of values.
2. **Light and dark, always.** Every color has both. A page follows the device until the reader picks one with
   the toggle, and the pick carries across opencrates.org.
3. **Readable first.** Text passes WCAG 2.2 AA in both modes, and the build fails when a pair drops below.
4. **Built for kids' hands.** Big targets (44px on a page, 56px on a touchscreen, 64px on the Pi kiosk), short
   calm motion that stops when the device asks for less, plain words.
5. **One family, many crates.** Someone who has seen one crate's page already knows how the next one works.

## How it fits together

```
foundation.json ──┐
                  ├─ load() ──> Theme ──> css(): tokens + base + components (+ patterns) ──> with_design(page)
design/theme.json ┘                  └──> check(): contrast pairs + unit colors      ──> opencrate design check
                                     └──> page(), tokens_json()                       ──> design/index.html, tokens.json
```

A crate's site builder calls `design.with_design(page, theme)` on every page. It puts the fonts, the system's CSS
and the toggle script in the head just before `<title>` (so a page's own `<style>` comes after and wins), and the
toggle where the page's single `<!--THEME-->` mark is. A page that uses a pattern says so with a mark such as
`<!--oc:pattern:crate-guide-->`. The hub, which has no site builder, gets the same head from `tools/build_design.py`.

## Tokens

Custom properties named `--oc-*` (a theme's own tokens use its prefix, such as Skywave's `--sw-*`).

| Group | Tokens | Notes |
|---|---|---|
| Surfaces | `bg`, `surface`, `sunken`, `line`, `scrim`, `shade`, `selection` | `line` is decoration only |
| Text | `ink`, `ink-muted`, `link` | `ink-muted` still passes 4.5:1 everywhere |
| Accent and action | `accent`, `accent-ink`, `accent-deep`, `on-accent`, `on-accent-ink`, `action`, `on-action`, `focus` | `accent` is for fills, borders and large text (3:1); `accent-ink` for small text and links (4.5:1) |
| Status | `ok`, `warn`, `danger`, `note-bg`, `note-line`, `note-ink`, `dot-ready`, `dot-later` | never the only signal |
| Night bands | `night`, `night-raised`, `night-line`, `night-alt`, `night-alt-line`, `on-night`, `on-night-muted`, `glow`, `on-glow` | heroes and call-to-action bands; dark in both modes |
| Charts | `bar`, `bar-deep`, `bar-edge`, `bar-hot`, `bar-hot-deep`, `bar-hot-edge` | the crate guide's year strip |
| Elevation | `shadow-1`, `shadow-2`, `shadow-3` | resting, hover, dialog |
| Type | `font-display` (Chakra Petch), `font-body` (Nunito), `font-mono` (JetBrains Mono); `text-2xs` 11px to `text-3xl` 28px, `text-h3`, `text-h2`, `text-h1`, `text-hero`, `text-stat`; `weight-*`, `leading-*`, `tracking-*` | body text is 17px at 1.55 |
| Space | `space-1` 4px … `space-10` 72px | a 4px grid |
| Shape | `radius-xs` 4px, `sm` 8, `md` 12, `lg` 16, `xl` 24, `pill`; `border-hair` 1px, `thick` 2, `rule` 4, `top` 6 | bigger things get rounder corners |
| Motion | `duration-instant` 80ms, `fast` 120, `base` 200, `slow` 400, `gentle` 700; `ease-out`, `ease-in-out`, `ease-spring` | every duration is 0 under reduced motion |
| Layout | `layout-wrap` 980px, `layout-wrap-wide` 1160px, `layout-measure` 62ch, `layout-gutter`, `layout-band` | breakpoints (not tokens, since CSS can't use them in media queries): 460, 640, 860, 1100px |
| Targets | `target-min` 44px, `target-touch` 56px, `target-kiosk` 64px | |
| Icons | `icon-sm` 16px … `icon-2xl` 40px, `icon-stroke` 2 | |
| Other | `z-*`, `focus-width` 3px, `focus-offset` 2px, `unit-text` | `unit-text` is the number on a unit badge |

Tokens follow the reader's pick: the dark blocks are `:root:where(...)`, as specific as `:root`, so a page that sets a
token on `:root` in its own styles changes it in both modes.

The palette (`--oc-wood-500` and friends) is what the tokens are made from. Pages use the tokens, not the palette;
the one exception is illustrations, which may use palette colors for things that don't change with the mode.

## Color rules

- **Contrast** (WCAG 2.2 AA, in both modes): text 4.5:1; large text (19px bold, or 24px) 3:1; parts of the
  interface that carry meaning (focus ring, accent borders, status dots, icons without words) 3:1. Every pair a
  page puts together is in `foundation.json` `contrast` (a theme adds its own), and `opencrate design check`
  fails on any that drop below.
- **Accent fills carry large text only.** A bright accent (Skywave's signal orange) with white text passes only as
  large text, so `oc-btn--accent` and `oc-btn--toy` are 19px bold, and their small sizes fill with `accent-ink`.
- **Unit colors** (each mission's or rank's color in the kit) carry a white number on their badge, so each needs
  3:1 against white. The check tests every one.
- **Night bands are dark in both modes.** Use them for heroes and call-to-action bands, with `on-night` text and
  `glow` accents.
- **Color is never the only signal.** A status dot sits beside words; a part still being tested is tagged with
  words; a locked thing shows a lock.

## Type

| Use | Token | Notes |
|---|---|---|
| Hero title | `text-hero`, `font-display` | one per page, the kid page's hero |
| Page title | `text-h1` | one per page |
| Section title | `text-h2` | |
| Card title | `text-h3` | |
| Lede | `text-lg`, `ink-muted` | the paragraph under a title, at most `layout-measure` wide |
| Body | `text-base`, `font-body` | 17px, line height 1.55 |
| Small print, table text | `text-base-sm`, `text-md` | never below 12px for words a reader needs |
| Label, eyebrow | `text-sm`, `font-mono`, uppercase, `tracking-wide` | |
| Numbers | `font-display`, `tabular-nums` | prices and counts never wrap |

Fonts come from Google Fonts (SIL Open Font License) with `display=swap`; Command Center ships its own copies,
since the Pi may be offline.

## Space, shape and depth

Space comes from the 4px grid: 4, 8, 12, 16, 20, 24, 32, 40, 56, 72. Inside a component, use the small steps;
between sections, `layout-band`. Corners grow with size: chips and buttons are pills, small tiles `md`, cards `lg`,
big panels `xl`. Shadows are rare: only what floats (a hover, a popover, a dialog) gets one.

## Motion

Short (120 to 400ms for interface, up to 700ms for a reveal), `ease-out` for things arriving, never a bounce on
something a reader must wait for. Under `prefers-reduced-motion: reduce` every duration token is 0 and the base
stops animations; a page that needs a movement to make sense (the alarm demo) shows its end state instead.

## Iconography

Draw on a 24px grid with 2px round strokes, no fills, in `currentColor`, so an icon takes the color and size of its
text. Sizes: 16, 20, 24 (default), 32, 40px. An icon beside words is decorative (`aria-hidden`); an icon alone gets
a label. The shared set (`design.icon(name)`): sun, moon, crate, check, close, arrow-right, external, info, alert,
clock, cart, printer, wrench, star, lock. A crate draws its own icons the same way.

## Components

All are `oc-*` classes in `components.css`. The reference page draws each one live with its code.

### Button: `.oc-btn`

| Variant | Use when |
|---|---|
| default (primary) | the one main action in a view |
| `--secondary` | beside a primary |
| `--cta` | the sign-up or "tell us" link; at most twice a page |
| `--accent` | a large accent-colored action (19px bold) |
| `--toy` | a kid-facing, pressable action (19px black, a 5px shadow that presses down) |
| `--glow`, `--on-night` | the main and the outline action inside a night band |
| `--paper` | the action inside an accent band |
| `--sm` | a smaller, secondary control: smaller type, the same 44px target |

States: hover lifts 1px (toy: 2px, with a deeper shadow); press settles; focus shows the 3px ring; disabled
(`disabled` or `aria-disabled="true"`) is 50% and not clickable. A link that goes somewhere is an `<a>`; a control
that does something here is a `<button type="button">`. Labels are verbs in the reader's words.

| Do | Don't |
|---|---|
| One primary per view | Two primaries side by side |
| "Tell us what you'd build" | "Submit", "Click here" |
| Put a small accent button on `accent-ink` (`--sm` does it) | White 15px text on a bright accent |

### Eyebrow, lede, fine print: `.oc-eyebrow`, `.oc-lede`, `.oc-fine`

An eyebrow names the section or the audience above a heading (mono, uppercase, `accent-ink`, `glow` in a night
band). A lede is the paragraph under a heading. Fine print is for the disclaimer and small facts, never for
something a reader must do.

### Chip, tag, status, badge: `.oc-chip`, `.oc-tag`, `.oc-status` + `.oc-dot`, `.oc-badge`

A chip is a plain fact (time, age, store). A tag is a part's state (`--warn` "fit being tested", `--ok`, default
"estimate"), outlined in its color, always with its word. A status pairs a dot (`--later` for in-design) with
words. A badge is a unit's number on the unit's color, set with `style="--c: …"`; `--sm` on phones.

### Card, note: `.oc-card`, `.oc-note`

A card groups one idea under its heading (`--sunken` for a quieter one, `--top` for a unit's color along its top).
On an alt band, cards switch to the page color so they still stand out. A note is softer advice; a warning note
(`--warn`, dashed yellow) is for something that could go wrong, and its first child is its heading.

### Stat, panel: `.oc-stat`, `.oc-panel`

A stat is one number with its label (tabular figures, never wraps). A panel is a raised block inside a night band;
`--rule` makes it a status line with a glow rule on the left.

### Disclosure: `.oc-more`

`<details class="oc-more"><summary>…</summary>…</details>` for detail most readers skip. The whole 44px summary row
is the target, and +/– shows the state. The browser handles the keyboard (Enter and Space toggle).

### Table: `.oc-table`

Money and counts right-aligned in tabular figures (`.num`). A wide table scrolls inside `.oc-scroll`, never the page.

### Unit jump list: `.oc-jump`

The twelve units as links, six across (three under 860px, two under 460px), each edged in its unit's color.

### Layout: `.oc-wrap`, `.oc-band`, `.oc-night`, `.oc-grid`, `.oc-stack`, `.oc-footer`, `.oc-skip`, `.oc-sr`

`oc-wrap` (`--wide`) is the column; `oc-band` a full-width section (`--alt` on the surface color, `--night`,
`--accent`); `oc-night` makes any block a night band; `oc-grid` an auto-fitting grid (set `--oc-grid-min`);
`oc-skip` the "Skip to the page" link every page starts with; `oc-sr` text for screen readers only.

### Theme toggle: `.oc-theme`

One per page, in the header, written by `with_design` at the page's `<!--THEME-->` mark. It follows the device
until the reader picks; picking the same one again goes back to the device. It is drawn in `currentColor`.

### Site chrome: favicon, link previews and the site bar

Every crate page shares the same frame, so a visitor always knows where they are and can get anywhere in two taps.
`design.with_design(page, theme, site=design.Site(...), rel="crate.html")` adds, from `chrome.py`:

- **a favicon**: the theme's `mark` (an icon on the 24px grid, the same rules as the icon set) in white on the
  crate's `accent-ink`;
- **the head tags a page lacks**: its description (the crate's pitch), canonical address and Open Graph link preview;
- **the site bar** (`.oc-sitebar`): "Open Crates" back to the hub, the crate's mark and name, then its pages (for
  kids, the crate guide, the build guide, the design system), the current one underlined in the accent. It is the
  first thing after the skip link, lines up with the page's column, keeps every link a 44px target, and on a phone
  shows the crate icon for the hub and wraps the links to a second row. The hub has its own header, so its pages
  turn the bar off (`bar=False`).

A crate's `tools/theme.py` builds its `Site` from `kit/crate.yaml` (name, `site`, `pitch`) and passes each page's
path, so links work from any depth.

## Patterns

**Crate guide** (`<!--oc:pattern:crate-guide-->`, scoped to `<body class="ocp-guide">`): every crate's page for
grown-ups. A night hero with the "you make the crate / your kid builds what's in it" pair, the year strip (twelve
crates sized by cost), stat tiles, the monthly rhythm, then box by box, each one order per store, with "fit being
tested" tags, the budget cards and the "under the hood" details. Its markup is in each crate's
`site/templates/crate.html` and `tools/build_site.py`; its look is here, so a fix reaches every crate.

**Mission book** (`<!--oc:pattern:mission-book-->`, scoped to an element with class `ocp-book`): the printable booklet,
5.5 x 8.5 inch pages shown as paper on screen and printed folded or as single sheets. Paper stays paper in dark mode.
Color is light and outlined because it is printed on home inkjets: the crate's accent, or the mission's color when the
book sets `--mission` on its `.ocp-book` element, only draws outlines, rules and light tints, never a solid area.
Each crate adds its own pieces (a cover picture, a print log) in its own style block.

## Accessibility checklist

- Contrast as above, in both modes; checked by `opencrate design check`.
- Focus: a 3px ring in `focus`, 2px outside; in a night band it is `glow`, in an accent band the page color, so
  it always shows (each pair is checked). Never remove an outline without drawing another.
- Targets: 44px on a page, 56px on a touchscreen, 64px on the Pi kiosk; nothing under 24px.
- Motion: reduced motion turns it off.
- Structure: a skip link, one h1, headings in order, landmarks, lists for lists, tables with headers.
- Icons: decorative beside words, labelled alone.
- Words: a grown-up **makes** the crate, the kid **builds** what's in it, someone **designs** a crate.

## Theming a crate

A crate keeps its theme in `design/theme.json`:

```json
{
  "name": "Skywave", "slug": "skywave", "prefix": "sw",
  "about": "One sentence on the crate's look.",
  "mark": "<path d=\"M3 15c3-6 6-6 9 0s6 6 9 0\"/>",
  "palette": {"signal-500": "#F2581B"},
  "modes": {
    "light": {"accent": "{signal-500}", "accent-ink": "#B83E0C"},
    "dark":  {"accent": "{signal-500}", "accent-ink": "#FF7A45"}
  },
  "own": {"static": {"screen-bg": "#06101E", "screen-ink": "#D8EEFF"},
          "light": {"sky-top": "#BFDDFF"}, "dark": {"sky-top": "#0A1B36"}},
  "notes": {"screen-bg": "Command Center's screen"},
  "contrast": [{"fg": "sw-screen-ink", "bg": "sw-screen-bg", "min": 4.5, "for": "text on the screen"}]
}
```

- `prefix` is 2 to 8 lowercase letters of the crate's own (`oc`, `color`, `palette`, `print`, `unit` and the scale
  group names are taken).
- `modes` may only set the foundation's semantic tokens; anything else goes in `own`, written `--<prefix>-<name>`.
  A theme's own palette colors are written `--<prefix>-<name>` too; a palette name can't be a semantic token's.
- A `static` token or a palette color is the same in both modes, so it can't refer to a token that changes with
  the mode; the check says so.
- No value may hold `<`, `>`, `{`, `}`, `;`, a backslash or a new line: they could break out of the CSS.
- `{name}` refers to a palette color or another token in the same mode.
- `mark` is the crate's icon for its favicon and site bar: SVG shapes only (path, circle, rect, line, polyline,
  polygon, ellipse, g) on a 24px grid, drawn in `currentColor`.
- A theme may add keys to a scale (`"scales": {"space": {"11": "96px"}}`) but never change the foundation's.
- `own` tokens in `light` need a `dark` value too; `static` ones are the same in both.

Then, in the crate:

```python
from opencrate import design
THEME = design.load(ROOT / "design" / "theme.json")
page = design.with_design(page, THEME)                       # every page
(out / "design/index.html").write_text(design.page(THEME, kit=kit, home="../", repo=REPO))
(out / "design/tokens.json").write_text(design.tokens_json(THEME))
```

and in CI, `uv run --locked opencrate design check` (it also checks the kit's unit colors).

```bash
opencrate design check [root]            # contrast and token rules; exits 1 on a problem
opencrate design css|tokens|page [root] [--theme file] [--out file]
```

## Changing the system

The foundation is versioned with the format: a crate moves to a new version on purpose by changing its pinned tag.
Adding a token or a component is a minor version. Renaming or removing one, or changing a scale, is a breaking
change: it needs a major version and a migration note in the README listing the old and new names.
