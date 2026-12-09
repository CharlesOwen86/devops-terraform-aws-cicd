from __future__ import annotations

from pathlib import Path

from etl.quality import evaluate
from etl.settings import load_config
from etl.transform import TransformStats


def test_prod_gates_are_stricter_than_dev(project_root: Path) -> None:
    dev = load_config("dev", root=project_root)
    prod = load_config("prod", root=project_root)
    assert prod.min_rows > dev.min_rows
    assert prod.max_reject_rate < dev.max_reject_rate


def test_evaluate_fails_on_high_reject_rate(project_root: Path) -> None:
    prod = load_config("prod", root=project_root)
    stats = TransformStats(accepted=10, rejected=8, reasons={"missing_order_id": 8})
    rows = [
        {
            "order_id": "o-1",
            "sku": "X",
            "qty": 1,
            "unit_price": 1,
            "line_total": 1,
            "ts": "t",
            "dt": "d",
            "region": "r",
            "currency": "USD",
        }
    ]
    gate = evaluate(rows, stats, prod)
    assert gate.passed is False
    assert any("reject_rate" in r for r in gate.reasons)
