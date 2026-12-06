from datetime import date
from pathlib import Path

import pytest
import yaml

from opencrate.new import new

TODAY = date(2026, 12, 6)


@pytest.fixture
def crate(tmp_path) -> Path:
    """A fresh starter crate: passes the check before anything is broken."""
    return new(tmp_path / "c", "Test Crate", unit="Box", count=12, owner="someone", today=TODAY)


def edit(path: Path, fn):
    doc = yaml.safe_load(path.read_text())
    fn(doc)
    path.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True))
