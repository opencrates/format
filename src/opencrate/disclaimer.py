"""The one fine-print notice, kept in kit/disclaimer.yaml (optional) and shown once beside the shopping lists.

    age: 10 and up
    text: >-
      Fine print: ... Suggested age: {age}, with a grown-up supervising. ...

`{age}` in `text` is filled in from `age`. Pages show it through `disclaimer_html`, never on a kid's page.
"""
from __future__ import annotations

import string
from pathlib import Path

import yaml

from .html import e


def read(root: Path | str) -> dict | None:
    """kit/disclaimer.yaml as a mapping, None if the crate has none; ValueError if it can't be read as YAML."""
    f = Path(root) / "kit" / "disclaimer.yaml"
    if not f.exists():
        return None
    try:
        return yaml.safe_load(f.read_text()) or {}
    except yaml.YAMLError as x:
        raise ValueError(f"kit/disclaimer.yaml: can't be read as YAML ({x})") from x


def problems(d) -> list[str]:
    """What is wrong with a kit/disclaimer.yaml's contents (an empty list when it's fine)."""
    if not isinstance(d, dict):
        return ["kit/disclaimer.yaml: should be a mapping with age and text"]
    out = []
    for k in ("age", "text"):
        v = d.get(k)
        if k == "text" and not isinstance(v, str) or isinstance(v, (bool, list, dict)) or v is None or not str(v).strip():
            out.append(f"kit/disclaimer.yaml: needs {k} (words)")
    if not out:
        try:
            fields = [(name, spec, conv) for _, name, spec, conv in string.Formatter().parse(d["text"]) if name is not None]
        except ValueError as x:
            return [f"kit/disclaimer.yaml: text has a stray brace ({x})"]
        if any(name != "age" or spec or conv for name, spec, conv in fields):
            out.append("kit/disclaimer.yaml: text can only use {age}, nothing else in braces")
        if any(c in d["text"] for c in "<>"):
            out.append("kit/disclaimer.yaml: text should be plain words; pages show it as HTML")
    return out


def disclaimer_text(root: Path | str) -> str | None:
    d = read(root)
    return None if d is None else str(d["text"]).format(age=d["age"])


def disclaimer_html(root: Path | str) -> str:
    """The fine print as a paragraph for the crate guide ('' if the crate has no kit/disclaimer.yaml)."""
    text = disclaimer_text(root)
    return "" if text is None else f'<p class="oc-fine">{e(text)}</p>'
