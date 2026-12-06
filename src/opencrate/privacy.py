"""The private-words scan: words a family never wants published (a town, a street, a name), listed one per line
in a git-ignored .private-words file at the crate's root. Missing or empty on CI and in other people's copies."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path


def private_words(root: Path) -> list[str]:
    f = Path(root) / ".private-words"
    if not f.exists():
        return []
    return [w.strip() for w in f.read_text().splitlines() if w.strip() and not w.lstrip().startswith("#")]


def repo_files(root: Path) -> list[Path]:
    """Every file git would publish: tracked plus untracked-but-not-ignored."""
    r = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=root, capture_output=True)
    if r.returncode:
        raise SystemExit(f"opencrate scan: {root} isn't a git repository, so it can't tell what would be published")
    out = r.stdout.decode()
    return [Path(root) / p for p in out.split("\0") if p]


def staged(root: Path) -> dict[Path, bytes]:
    """What `git commit` would publish for files whose index copy differs from the working copy."""
    r = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=AM", "-z"], cwd=root, capture_output=True)
    out = {}
    for p in r.stdout.decode().split("\0"):
        if p:
            blob = subprocess.run(["git", "show", f":{p}"], cwd=root, capture_output=True)
            if blob.returncode == 0:
                out[Path(root) / p] = blob.stdout
    return out


def texts(data: bytes) -> list[str]:
    """A file's text as it might be read: UTF-8, plus UTF-16 (which has NULs between the letters)."""
    out = [data.decode("utf-8", "ignore").lower()]
    if b"\0" in data:
        out.append(data.replace(b"\0", b"").decode("utf-8", "ignore").lower())
        for enc in ("utf-16", "utf-16-le", "utf-16-be"):
            out.append(data.decode(enc, "ignore").lower())
    return out


def scan(root: Path | str, extra: list[Path] = (), words: list[str] | None = None) -> list[tuple[str, str]]:
    """(file, word) for every private word found in the repo's files (the working copy and what's staged) and any
    extra folders (a built site). The .private-words file itself counts when git would publish it."""
    root = Path(root)
    words = [w.lower() for w in (private_words(root) if words is None else words)]
    if not words:
        return []
    files = repo_files(root) + [f for d in extra for f in Path(d).rglob("*") if f.is_file() or f.is_symlink()]
    found = []

    def hit(f: Path, text: str):
        rel = str(f.relative_to(root) if f.is_relative_to(root) else f)
        found.extend((rel, w) for w in words if w in text and (rel, w) not in found)

    for f in files:
        hit(f, str(f).lower())
        if f.is_symlink():
            hit(f, str(os.readlink(f)).lower())            # git publishes the link's target text
            continue
        if not f.is_file():
            continue
        try:
            data = f.read_bytes()
        except OSError:
            continue
        for t in texts(data):
            hit(f, t)
    for f, data in staged(root).items():
        for t in texts(data):
            hit(f, t)
    return found
