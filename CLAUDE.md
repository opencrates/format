# Working on the Open Crate format

Read README.md and SPEC.md first. This repository is the shared standard and tool every Open Crate builds on, so a
change here reaches every crate.

Rules:
- A rule lives in three places that change together: SPEC.md (what it says), `src/opencrate/check.py` (what
  enforces it) and `tests/test_check.py` (a test that breaks a starter crate in exactly that way).
- Only rules that apply to any crate belong here. A rule only one crate needs goes in that crate's own `checks:`.
- Before a release, run every crate's `tools/check.py` and test suite against the new version. A new required
  field, or a warning turned into an error, needs a new `spec` number and a migration note.
- Words: a grown-up makes the crate (orders, prints, packs); the kid builds what's in it; someone designs a crate.
- No family's location, names or contact details anywhere, including test fixtures.
- Validate before handing anything back: `uv run pytest --cov=opencrate`, plus the crates' suites as above.
- Never break a real file to see if a test notices, not even for a moment: other sessions and reviewers test the same
  folder. Make the break in a copy of the repo (Skywave's `tools/try_breaks.py` does this) and throw the copy away.
- A stuck test ends the whole pytest run after 120 seconds (`pytest-timeout`, thread method). Fix the stuck one first:
  tests that failed earlier in that run show only as an `F`.
