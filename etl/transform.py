from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from etl.lake import ensure_prefixes
from etl.settings import EnvConfig, load_config

REQUIRED_RAW = ("sku", "qty", "unit_price", "ts")


@dataclass
class TransformStats:
    accepted: int = 0
    rejected: int = 0
    reasons: dict[str, int] = field(default_factory=dict)

    @property
    def reject_rate(self) -> float:
        total = self.accepted + self.rejected
        return 0.0 if total == 0 else self.rejected / total

    def bump(self, reason: str) -> None:
        self.rejected += 1
        self.reasons[reason] = self.reasons.get(reason, 0) + 1


def read_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        for line_no, raw in enumerate(handle, start=1):
            text = raw.strip()
            if not text:
                continue
            try:
                payload = json.loads(text)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON") from exc
            if not isinstance(payload, dict):
                raise ValueError(f"{path}:{line_no}: expected object")
            yield payload


def _parse_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    text = value.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def clean_row(raw: dict[str, Any], *, currency: str) -> tuple[dict[str, Any] | None, str | None]:
    order_id = str(raw.get("order_id") or "").strip()
    if not order_id:
        return None, "missing_order_id"
    for key in REQUIRED_RAW:
        if raw.get(key) in (None, ""):
            return None, f"missing_{key}"
    try:
        qty = int(raw["qty"])
        unit_price = float(raw["unit_price"])
    except (TypeError, ValueError):
        return None, "bad_numeric"
    if qty <= 0:
        return None, "non_positive_qty"
    if unit_price < 0:
        return None, "negative_price"
    ts = _parse_ts(raw.get("ts"))
    if ts is None:
        return None, "bad_timestamp"
    sku = str(raw["sku"]).strip()
    if not sku:
        return None, "missing_sku"
    return {
        "order_id": order_id,
        "customer_id": str(raw.get("customer_id") or "").strip() or None,
        "sku": sku,
        "qty": qty,
        "unit_price": round(unit_price, 4),
        "line_total": round(qty * unit_price, 4),
        "ts": ts.isoformat().replace("+00:00", "Z"),
        "dt": ts.date().isoformat(),
        "region": str(raw.get("region") or "unknown"),
        "currency": str(raw.get("currency") or currency),
    }, None


def collect_raw_files(raw_dir: Path) -> list[Path]:
    if not raw_dir.exists():
        return []
    files = sorted(p for p in raw_dir.rglob("*.jsonl") if p.is_file())
    return files


def transform_rows(
    rows: list[dict[str, Any]],
    *,
    currency: str = "USD",
) -> tuple[list[dict[str, Any]], TransformStats]:
    stats = TransformStats()
    accepted: list[dict[str, Any]] = []
    for raw in rows:
        cleaned, reason = clean_row(raw, currency=currency)
        if cleaned is None:
            stats.bump(reason or "rejected")
            continue
        stats.accepted += 1
        accepted.append(cleaned)
    return accepted, stats


def run(config: EnvConfig | None = None) -> tuple[Path, TransformStats]:
    cfg = config or load_config()
    ensure_prefixes(cfg.lake_root)
    source_rows: list[dict[str, Any]] = []
    files = collect_raw_files(cfg.raw_dir())
    if not files:
        sample = cfg.lake_root.parents[0] / "samples" / "orders.jsonl"
        if sample.is_file():
            files = [sample]
    for path in files:
        source_rows.extend(read_jsonl(path))
    accepted, stats = transform_rows(source_rows, currency=cfg.currency)
    by_dt: dict[str, list[dict[str, Any]]] = {}
    for row in accepted:
        by_dt.setdefault(row["dt"], []).append(row)
    curated_root = cfg.curated_dir()
    curated_root.mkdir(parents=True, exist_ok=True)
    empty_marker = curated_root / "empty.jsonl"
    if not by_dt:
        empty_marker.write_text("", encoding="utf-8")
        return empty_marker, stats
    if empty_marker.exists():
        empty_marker.unlink()
    last_written = empty_marker
    for dt, rows in sorted(by_dt.items()):
        dest = curated_root / f"dt={dt}" / "orders.jsonl"
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, separators=(",", ":")) + "\n")
        last_written = dest
    return last_written, stats
