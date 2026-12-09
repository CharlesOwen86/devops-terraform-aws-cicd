from __future__ import annotations

from pathlib import Path

LAKE_PREFIXES = ("raw/orders", "curated/orders", "artifacts/etl", "athena-results")


def ensure_prefixes(root: Path, prefixes: tuple[str, ...] = LAKE_PREFIXES) -> list[Path]:
    """Create the S3-shaped lake prefixes used by the Terraform module (local mock)."""
    created: list[Path] = []
    for prefix in prefixes:
        path = root / prefix.strip("/")
        path.mkdir(parents=True, exist_ok=True)
        keep = path / ".gitkeep"
        if not keep.exists():
            keep.write_text("", encoding="utf-8")
        created.append(path)
    return created


def object_key(prefix: str, *parts: str) -> str:
    chunks = [prefix.strip("/"), *[p.strip("/") for p in parts if p]]
    return "/".join(chunks)
