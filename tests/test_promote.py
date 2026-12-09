from __future__ import annotations

import json
from pathlib import Path

import pytest

from etl.generate import generate, sample_orders, write_jsonl
from etl.promote import build, promote
from etl.settings import load_config


def test_dev_build_passes_gates(project_root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(project_root)
    generate(load_config("dev"), count=12)
    result = build("dev")
    assert result.passed
    assert (result.artifact_dir / "transform.py").is_file()
    manifest = json.loads((result.artifact_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["accepted"] == 10
    assert manifest["rejected"] == 2
    assert manifest["gate"]["passed"] is True


def test_promote_dry_run_does_not_write_prod(project_root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(project_root)
    generate(load_config("dev"), count=12)
    prod_dist = project_root / "dist" / "prod"
    if prod_dist.exists():
        for child in list(prod_dist.iterdir()):
            if child.is_file():
                child.unlink()
            else:
                pass
    result = promote("dev", "prod", apply=False)
    assert result.passed
    assert result.manifest["apply"] is False
    assert result.manifest["promoted_from"] == "dev"
    assert result.gate.environment == "prod"
    assert result.artifact_dir == project_root / "dist" / "dev"


def test_promote_apply_copies_script(project_root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(project_root)
    generate(load_config("dev"), count=12)
    result = promote("dev", "prod", apply=True)
    assert result.passed
    dest = project_root / "dist" / "prod"
    assert (dest / "transform.py").is_file()
    prod_cfg = load_config("prod")
    assert (prod_cfg.artifacts_dir() / "transform.py").is_file()
    assert list(prod_cfg.curated_dir().rglob("orders.jsonl"))


def test_promote_fails_when_prod_min_rows_unmet(project_root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(project_root)
    cfg = load_config("dev")
    write_jsonl(cfg.raw_dir() / "dt=2026-03-02" / "orders.jsonl", sample_orders(2))
    result = promote("dev", "prod", apply=True)
    assert result.passed is False
    assert any("min_rows" in r for r in result.gate.reasons)
