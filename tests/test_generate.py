from __future__ import annotations

from pathlib import Path

import pytest

from etl.generate import generate, sample_orders
from etl.settings import load_config


def test_sample_orders_has_two_invalid_rows() -> None:
    rows = sample_orders(12)
    assert len(rows) == 12
    assert rows[-2]["qty"] == 0
    assert "order_id" not in rows[-1]


def test_generate_writes_raw_partition(project_root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(project_root)
    dest = generate(load_config("dev"), count=12)
    assert dest.is_file()
    assert "dt=2026-03-02" in dest.as_posix()
    lines = [ln for ln in dest.read_text(encoding="utf-8").splitlines() if ln]
    assert len(lines) == 12
