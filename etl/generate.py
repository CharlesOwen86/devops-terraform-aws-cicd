from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from etl.lake import ensure_prefixes, object_key
from etl.settings import EnvConfig, load_config

REGIONS = ("us-east", "us-west", "eu-west")
SKUS = ("WIDGET", "GADGET", "SPROCKET", "DOOHICKEY")


def sample_orders(count: int = 12, *, seed_hour: int = 10) -> list[dict[str, Any]]:
    """Deterministic orders: most valid, two deliberately rejected by the transform."""
    base = datetime(2026, 3, 2, seed_hour, 0, tzinfo=timezone.utc)
    rows: list[dict[str, Any]] = []
    for i in range(count):
        rows.append(
            {
                "order_id": f"o-{i + 1:03d}",
                "customer_id": f"c-{(i % 5) + 1}",
                "sku": SKUS[i % len(SKUS)],
                "qty": (i % 4) + 1,
                "unit_price": round(8.5 + (i % 6) * 1.25, 2),
                "ts": (base + timedelta(minutes=5 * i)).isoformat().replace("+00:00", "Z"),
                "region": REGIONS[i % len(REGIONS)],
            }
        )
    if len(rows) >= 2:
        rows[-2]["qty"] = 0
        rows[-1].pop("order_id", None)
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, separators=(",", ":")) + "\n")
    return path


def generate(config: EnvConfig | None = None, *, count: int = 12) -> Path:
    cfg = config or load_config()
    ensure_prefixes(cfg.lake_root)
    rows = sample_orders(count)
    dest = cfg.raw_dir() / "dt=2026-03-02" / "orders.jsonl"
    write_jsonl(dest, rows)
    return dest


def committed_sample_path(root: Path) -> Path:
    return root / "data" / "samples" / object_key("", "orders.jsonl").lstrip("/")
