from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
VALID_ENVS = ("dev", "prod")


@dataclass(frozen=True)
class EnvConfig:
    environment: str
    lake_root: Path
    raw_prefix: str
    curated_prefix: str
    artifacts_prefix: str
    min_rows: int
    max_reject_rate: float
    currency: str
    required_columns: tuple[str, ...]

    def raw_dir(self) -> Path:
        return self.lake_root / self.raw_prefix

    def curated_dir(self) -> Path:
        return self.lake_root / self.curated_prefix

    def artifacts_dir(self) -> Path:
        return self.lake_root / self.artifacts_prefix


def project_root() -> Path:
    return ROOT


def load_dotenv(path: Path | None = None) -> dict[str, str]:
    """Parse KEY=VALUE lines. Does not override a variable already in os.environ."""
    env_path = path or (ROOT / ".env")
    loaded: dict[str, str] = {}
    if not env_path.is_file():
        return loaded
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        loaded[key] = value
        os.environ.setdefault(key, value)
    return loaded


def _as_path(value: str, root: Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else (root / path)


def load_config(environment: str | None = None, *, root: Path | None = None) -> EnvConfig:
    load_dotenv()
    base = root or ROOT
    env = (environment or os.environ.get("ENVIRONMENT") or "dev").strip().lower()
    if env not in VALID_ENVS:
        raise ValueError(f"environment must be one of {VALID_ENVS}, got {env!r}")
    path = base / "environments" / env / "config.json"
    payload: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    columns = payload.get("required_columns") or [
        "order_id",
        "sku",
        "qty",
        "unit_price",
        "line_total",
        "ts",
        "dt",
        "region",
        "currency",
    ]
    return EnvConfig(
        environment=env,
        lake_root=_as_path(str(payload.get("lake_root", f"data/{env}")), base),
        raw_prefix=str(payload.get("raw_prefix", "raw/orders")),
        curated_prefix=str(payload.get("curated_prefix", "curated/orders")),
        artifacts_prefix=str(payload.get("artifacts_prefix", "artifacts/etl")),
        min_rows=int(payload.get("min_rows", 1)),
        max_reject_rate=float(payload.get("max_reject_rate", 0.5)),
        currency=str(payload.get("currency", "USD")),
        required_columns=tuple(str(c) for c in columns),
    )
