# The Open Crate format

**Open Crates: open-source build crates for kids** (https://opencrates.org). An Open Crate is a year of monthly
boxes that add up to one real thing a kid keeps using. A grown-up makes the crate from free shopping lists; the kid
builds what's inside.

This repository is the shared standard every crate is built on, so anyone can design one:

- **[SPEC.md](SPEC.md)**: what a crate's repository holds (`kit/crate.yaml`, `parts.yaml`, one file per month's
  box, features, guide steps, bench tests) and the rules it keeps.
- **`opencrate`**, a small Python tool that enforces the spec and does the shared work:

| Command | Does |
|---|---|
| `opencrate check` | the sync check: parts, features, boxes, guide steps and bench tests agree; exits 1 on any error |
| `opencrate scan --site site/dist` | fails if a word from your git-ignored `.private-words` file is in the repo or the built site |
| `opencrate card --out site/dist/crate.json` | what the hub shows about your crate, computed from the kit (cost, status, ages) |
| `opencrate new my-crate --name "My Crate" --unit Build` | a starter crate that already passes the check |

Crates built on it: [Skywave](https://github.com/opencrates/skywave) (radio),
[Patch](https://github.com/opencrates/patch) (robots), [LayerUp](https://github.com/opencrates/layerup)
(3D printing).

## Design your own crate

```bash
uvx --from git+https://github.com/opencrates/format opencrate new my-crate --name "My Crate" --unit Box
cd my-crate && git init && uv sync && uv run opencrate check
```

Then fill in `kit/`: what each box holds, every part with its store and price, and the build guide. Each month's
box can be called whatever fits your crate: Box, Build, Kit, Mission, Upgrade.

## Use it in a crate

Pin a release as a dev dependency, so every crate moves to a new version on purpose:

```toml
[dependency-groups]
dev = ["opencrate @ git+https://github.com/opencrates/format@v1.1.1"]
```

In CI, before building the site:

```yaml
- run: uv run --locked opencrate check
- run: uv run --locked opencrate card --out site/dist/crate.json
- run: uv run --locked opencrate scan --site site/dist
```

A crate's site builder can import the shared helpers instead of copying them: `opencrate.load(root)` reads the
kit; `opencrate.cost` works out each box's orders, cost and how early to order; `opencrate.html` has escaping,
money, prefilled feedback-issue links and `store_orders`. Page layout and style stay in each crate.

Rules only one crate needs stay in that crate: list their files in `kit/crate.yaml` `checks:` (Skywave checks its
app's mission manifests, levels, logbook and kiosk this way).

**Updates.** Releases are tagged `vX.Y.Z`. To move a crate up, change the tag and run `uv lock`; its CI then runs
the new check against the crate, so a new rule shows up as a failing pull request, never as a surprise on `main`.
`spec:` in crate.yaml only changes for a change that could break a crate that passed before.

## Changes

**1.1.1.** A crate card's status line says "under development" (it used to say "being written") for units whose
guides aren't written yet. No change to `spec` or to any check.

**1.1.0.** New in `opencrate`: `opencrate.review` and `opencrate.disclaimer`, so crates stop copying review mode
and the fine print into their own builders. Four checks turn real crashes and inconsistencies into errors, with no
change to `spec`:

- a step can't use a part from a later unit: `buy_with` changes the order a part is bought in, not when it arrives;
- a `ready` guide can't use a part whose own `bench:` tests haven't passed (a warning in a `draft`);
- a `link`, `url`, `manual` or `video` that is a list is an error (page builders show one link);
- the stale-quote warning covers every quoted price, not only `ok` ones.

**1.0.1.** A parts.yaml unit needs `rows` and a feature needs an `id`.

## Work on it

```bash
uv sync
uv run pytest --cov=opencrate      # every rule in SPEC.md has a test that breaks a starter crate in that way
```

A change to a rule changes SPEC.md, the check and its test together. Before releasing, run each crate's own
`tools/check.py` and tests against the new version.

## License

- The `opencrate` tool and its tests: MIT ([LICENSE](LICENSE)).
- [SPEC.md](SPEC.md), and the starter files `opencrate new` writes: CC0 1.0, public domain
  ([LICENSE-CC0](LICENSE-CC0)). Your crate is yours; pick its licenses in `kit/crate.yaml`. To be listed on
  opencrates.org, a crate's content can't carry NonCommercial or NoDerivatives terms.
