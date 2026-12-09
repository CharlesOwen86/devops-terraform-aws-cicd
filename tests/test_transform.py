from __future__ import annotations

import json
from pathlib import Path

import pytest

from etl.settings import load_config
from etl.transform import clean_row, read_jsonl, run, transform_rows


def test_clean_row_computes_line_total() -> None:
    row, reason = clean_row(
        {
            "order_id": "o-1",
            "sku": "WIDGET",
            "qty": 2,
            "unit_price": 10.5,
            "ts": "2026-03-02T10:00:00Z",
            "region": "us-east",
        },
        currency="USD",
    )
    assert reason is None
    assert row is not None
    assert row["line_total"] == 21.0
    assert row["dt"] == "2026-03-02"
    assert row["currency"] == "USD"


def test_transform_drops_invalid_fixture_rows(fixtures_dir: Path) -> None:
    rows = list(read_jsonl(fixtures_dir / "orders.jsonl"))
    accepted, stats = transform_rows(rows, currency="USD")
    assert stats.accepted == 1
    assert stats.rejected == 4
    assert accepted[0]["order_id"] == "o-good"
    assert "non_positive_qty" in stats.reasons
    assert "missing_order_id" in stats.reasons
    assert "negative_price" in stats.reasons
    assert "bad_timestamp" in stats.reasons


def test_run_writes_partitioned_curated(tmp_path: Path, project_root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    lake = tmp_path / "lake"
    raw = lake / "raw" / "orders" / "dt=2026-03-02"
    raw.mkdir(parents=True)
    (raw / "orders.jsonl").write_text(
        json.dumps(
            {
                "order_id": "o-9",
                "sku": "GADGET",
                "qty": 3,
                "unit_price": 2.0,
                "ts": "2026-03-02T08:00:00Z",
                "region": "us-west",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(project_root)
    cfg = load_config("dev", root=project_root)
    cfg = cfg.__class__(
        environment="dev",
        lake_root=lake,
        raw_prefix="raw/orders",
        curated_prefix="curated/orders",
        artifacts_prefix="artifacts/etl",
        min_rows=cfg.min_rows,
        max_reject_rate=cfg.max_reject_rate,
        currency=cfg.currency,
        required_columns=cfg.required_columns,
    )
    dest, stats = run(cfg)
    assert stats.accepted == 1
    assert dest.name == "orders.jsonl"
    body = json.loads(dest.read_text(encoding="utf-8").splitlines()[0])
    assert body["line_total"] == 6.0
