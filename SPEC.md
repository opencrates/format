# The Open Crate format, spec 1

An **Open Crate** is a year of monthly boxes that add up to one real thing a kid keeps using. A grown-up **makes**
the crate (orders each box's parts, prints the guide, packs the box); the kid **builds** what's inside; someone
**designs** the crate. This spec says what a crate's repository holds so that anyone can design one, any family
can make one, and the Open Crates hub can list it.

The key words MUST, SHOULD and MAY mean what RFC 2119 says. `opencrate check` enforces every MUST below; each
rule has a test in this repository that breaks a crate in exactly that way.

This spec is dedicated to the public domain (CC0 1.0). Copy it, change it, build on it.

## 1. Units

Each month's box is a **unit**. A crate names its unit in `kit/crate.yaml` (Skywave says Mission; others might
say Box, Build, Kit or Upgrade). The name sets everything else, so a crate whose unit is `Upgrade` has:

| | Mission (Skywave) | Upgrade |
|---|---|---|
| folder of unit files | `kit/missions/` | `kit/upgrades/` |
| number key in each unit file and parts entry | `mission: 3` | `upgrade: 3` |
| list key in `parts.yaml` | `missions:` | `upgrades:` |
| part and step id prefix | `m03-`, `m03-s01` | `u03-`, `u03-s01` |

Set `unit: {name: Box, plural: Boxes, prefix: x}` to override the plural or prefix. A crate has `rules.count`
units (default 12), numbered from 1, and each MUST have exactly one unit file and one `parts.yaml` entry.

## 2. Files

| File | Required | Holds |
|---|---|---|
| `kit/crate.yaml` | yes | the crate itself: what the hub shows, its unit, its licenses, its rule options |
| `kit/parts.yaml` | yes | every part: price, how sure the price is, store, quote date; the stores and how long they take |
| `kit/<units>/NN-name.yaml` | yes | each unit: name, page copy, box contents, features, the build guide |
| `kit/features.yaml` | yes | everything the crate promises it can do, with its status |
| `kit/bench.yaml` | no | checks on a real build ("does the camera fit the enclosure?") |
| `bench/test_*.py` | no | bench tests as pytest functions |
| `kit/ranks.yaml` | no | ranks grouping the units (Rookie: 1–3 ...) |
| `kit/disclaimer.yaml` | no | the one fine-print notice shown beside the shopping lists (section 11) |

Every fact lives in one of these files. Pages, books and `crate.json` are generated from them; nobody edits
generated output by hand.

## 3. `kit/crate.yaml`

```yaml
spec: 1
name: Skywave
slug: skywave                      # lowercase, digits, dashes
repo: opencrates/skywave           # GitHub owner/name
site: https://opencrates.org/skywave/   # optional; https only
category: Radio                    # optional; the hub's label
pitch: A home radio station built one mission at a time ...
ages: 12+
status: live                       # idea | in-design | live
status_line: ...                   # optional; otherwise worked out from the guides
maintainer: brookr
accent: '#B83E0C'
facts: [US stores]                 # optional; short extras for the hub card
data: Only a rounded location leaves the house, for the weather forecast.   # what leaves the home, honestly
safety: ...                        # SHOULD: small parts, mains power, heat, lasers
unit: {name: Mission}
licenses: {code: MIT, content: CC-BY-SA-4.0}
rules: {...}                       # options, section 8
checks: [tools/skywave_checks.py]  # optional; the crate's own rules, section 9
```

- `name`, `slug`, `repo`, `pitch`, `ages`, `status`, `maintainer`, `accent` (a hex color), `data` and both
  licenses MUST be set.
- The content license MUST be CC0-1.0, CC-BY-4.0 or CC-BY-SA-4.0: no NonCommercial or NoDerivatives terms. The
  code license SHOULD be OSI-approved (MIT is common).

## 4. `kit/parts.yaml`

```yaml
currency: USD
stores:
  pishop: {name: PiShop, url: 'https://www.pishop.us/', days: [2, 5], seen: quoted}
  print: {name: Your printer, days: [0, 0], local: true}
missions:
- mission: 1
  name: Sky Command               # MUST match the unit file's name
  rows:
  - id: m01-pi5                   # MUST start with the unit's id prefix; unique across the crate
    name: Raspberry Pi 5, 4 GB
    model: SC1112                 # '' if there's none
    job: The computer
    price: 110                    # a number, 0 or more
    price_status: ok              # ok (checked at a store) | test (price checked, fit unproven) | est (estimate)
    quoted: '2026-11-27'          # MUST for the statuses in rules.quoted_for; any quote warns after rules.stale_days
    kind: part                    # part (in the box) | optional (an extra) | shipping
    store: pishop                 # MUST be a key of stores
    link: https://...             # one https link, never a list
    buy_with: 1                   # optional: order it with an earlier unit's box (it still arrives with its own unit)
    bench: [camera-fit]           # optional: bench tests that prove the fit
    days: [5, 10]                 # optional: overrides the store's delivery days
  - feature: sunrise-alarm        # a row that shows a software feature; MUST belong to this unit
```

- Every store MUST have a `name` and `days: [fewest, most]`. `local: true` marks one with nothing to wait for.
- A unit's cost is its `part` and `shipping` rows, less those bought with an earlier unit, plus later units'
  rows bought with it. The crate's yearly cost is the sum.

## 5. Unit files

```yaml
mission: 1
name: Sky Command
color: '#3B6FD9'                  # optional; a hex color
page: {...}                       # copy for the crate's pages; required fields set by rules.page_fields
features: [moon-phases, ...]      # MUST list exactly the features.yaml entries for this unit
guide:
  status: draft                   # not-written | draft (written, untested) | ready (every step verified by a family)
  grown_up_prep: ...
  steps:
  - id: m01-s01                   # MUST start with <prefix>NN-s; unique
    title: Check the box
    who: together                 # one of rules.who
    minutes: 5                    # a whole number
    parts: [m01-pi5, ...]         # parts that have arrived by this unit
    features: [...]               # optional
    text: ...
    check: Every part on the list is on the table.
    bench: [test_name]            # optional: bench tests proving "check it works"
    verify: ...                   # what isn't confirmed on a real build yet
```

- A `draft` or `ready` guide MUST have steps. Once a unit has steps, every `part` row in its box MUST be used by
  one.
- A `ready` guide MUST NOT have `verify:` notes, rely on a planned feature, or rely on a bench test in
  `kit/bench.yaml` that hasn't passed. In a `draft` these are warnings.
- Text in the fields named by `rules.no_markup` MUST be plain words: pages show it as HTML.
- Any `link`, `url`, `manual` or `video` field MUST be one https:// link, not a list of them.
- A step MUST only use a part from its own unit or an earlier one. `buy_with` changes which order a part is bought
  in, not when it arrives. A `ready` guide MUST NOT use a part whose own `bench:` tests (in `kit/bench.yaml`)
  haven't all passed; in a `draft` that is a warning.

## 6. `kit/features.yaml`

```yaml
features:
- id: moon-phases
  mission: 1
  title: Moon phases with names and a 5-week sky calendar
  status: built          # planned -> built -> bench-tested -> family-tested
  kind: firmware         # MUST be one of rules.feature_kinds when that's set
  path: firmware/moon.py # MUST exist once the feature is past planned; required per rules.feature_paths
```

A feature MUST appear in its unit's file. Ids are unique.

## 7. Bench tests

A step's or part's `bench:` names resolve against either:

- `bench/test_*.py`: a pytest function or `Test` class method that pytest really runs (not skipped); or
- `kit/bench.yaml`: `{id, <unit>: N, title, what, status: open | passed | failed, result}`. A passed or failed
  test MUST say what was found in `result`.

## 8. Rule options (`rules:` in crate.yaml)

| Option | Default | Means |
|---|---|---|
| `count` | 12 | units in the crate |
| `who` | kid, grown-up, grown-up helps, together | allowed `who:` on a step |
| `unit_fields` | [] | top-level fields every unit file MUST fill |
| `page_fields` | [] | `page:` fields every unit file MUST fill |
| `feature_kinds` | none | if set, every feature MUST have one of these kinds |
| `feature_paths` | none | `always` or `built`: when a feature MUST have `path:` |
| `quoted_for` | [ok] | price statuses that MUST have a quote date |
| `test_needs_bench` | false | a `test` part MUST name the bench test that proves its fit |
| `stale_days` | 60 | a quoted price (any status) older than this many days warns |
| `no_markup` | name, page, guide | unit fields shown as HTML |
| `markup_chars` | `` <>` `` | characters that count as markup there (any HTML entity always does) |

## 9. A crate's own rules

A crate MAY add rules the format doesn't have (Skywave checks its app's mission manifests, levels, logbook and
kiosk). List the files in `checks:`; each defines `check(kit, err, warn)` and may return extra counts. They run
after the shared rules.

## 10. `crate.json`

`opencrate card --out site/dist/crate.json` writes what the hub shows, computed from the kit: name, slug,
category, pitch, ages, accent, status and status line, unit name and count, currency, yearly and first-unit cost,
facts, what data leaves the home, maintainer, licenses, site and repo. A crate SHOULD publish it next to its
site so the hub's card is never copied by hand.

## 11. `kit/disclaimer.yaml` and review mode

`kit/disclaimer.yaml` (optional) holds the crate's one fine-print notice: `age:` (like `10 and up`) and `text:`,
plain words in which `{age}` is filled in from `age` and nothing else in braces is allowed. The crate's guide shows
it once beside the shopping lists and never on a kid's page (`opencrate.disclaimer.disclaimer_html`).

Every generated page SHOULD carry the review-mode loader (`opencrate.review.with_review_loader`): a tiny script that
does nothing for visitors, and after a page is opened once with `?edit` loads the hub's `review.js`, which files
notes as a GitHub issue on `repo` (kit/crate.yaml). It tells review.js which kit file each page's words come from,
so fixes land in `kit/`, never in the generated site.

## 12. Privacy

- A crate MUST NOT publish any family's location, names or contact details, in the repo, its issues or its
  commits.
- Maintainers list words that must never be published in a git-ignored `.private-words` file, one per line.
  `opencrate scan` fails if any of them appears in a file git would publish (its name, its working copy, what is
  staged, a symlink's target, UTF-8 or UTF-16 text; the `.private-words` file itself too, if it isn't ignored), or in
  a built site (`--site site/dist`, which has to exist). It prints the word masked, in file names too.
- `data` in crate.yaml MUST say honestly what leaves the home.

## 13. Words

In everything families read: a grown-up **makes** the crate (orders, prints, packs); the kid **builds** what's in
it; someone **designs** a crate. Crates SHOULD test their own pages for this.

## Versions

`spec` changes only for a change that can break a crate that passed before: a new required field, or a warning
turned into an error. New options and new warnings are tool releases within the same spec.
