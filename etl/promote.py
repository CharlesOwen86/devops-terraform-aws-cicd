from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from etl.quality import GateResult, evaluate
from etl.settings import ROOT, EnvConfig, load_config
from etl.transform import TransformStats, read_jsonl, run

ETL_SCRIPT = ROOT / "etl" / "transform.py"


@dataclass
class Promotion:
    source: str
    target: str
    passed: bool
    artifact_dir: Path
    manifest: dict[str, Any]
    gate: GateResult


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def dist_dir(environment: str, *, root: Path = ROOT) -> Path:
    return root / "dist" / environment


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _copy_tree(src: Path, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    if src.exists():
        shutil.copytree(src, dest)
    else:
        dest.mkdir(parents=True, exist_ok=True)


def package_environment(config: EnvConfig, stats: TransformStats, gate: GateResult) -> Path:
    dest = dist_dir(config.environment)
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    shutil.copy2(ETL_SCRIPT, dest / "transform.py")
    curated_src = config.curated_dir()
    curated_dest = dest / "curated"
    _copy_tree(curated_src, curated_dest)
    files = sorted(p for p in curated_dest.rglob("*.jsonl") if p.is_file())
    checksums = {str(p.relative_to(dest)).replace("\\", "/"): sha256_file(p) for p in files}
    manifest = {
        "environment": config.environment,
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "script": "transform.py",
        "script_sha256": sha256_file(dest / "transform.py"),
        "accepted": stats.accepted,
        "rejected": stats.rejected,
        "reject_rate": stats.reject_rate,
        "reject_reasons": stats.reasons,
        "gate": gate.as_dict(),
        "checksums": checksums,
    }
    _write_json(dest / "manifest.json", manifest)
    return dest


def load_curated_rows(curated_dir: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not curated_dir.exists():
        return rows
    for path in sorted(curated_dir.rglob("*.jsonl")):
        rows.extend(read_jsonl(path))
    return rows


def build(environment: str) -> Promotion:
    config = load_config(environment)
    _, stats = run(config)
    rows = load_curated_rows(config.curated_dir())
    gate = evaluate(rows, stats, config)
    artifact = package_environment(config, stats, gate)
    manifest = json.loads((artifact / "manifest.json").read_text(encoding="utf-8"))
    return Promotion(
        source=environment,
        target=environment,
        passed=gate.passed,
        artifact_dir=artifact,
        manifest=manifest,
        gate=gate,
    )


def promote(source: str, target: str, *, apply: bool = True) -> Promotion:
    """Re-run the tiny ETL, gate it with the target env rules, then copy the script + data.

    `apply=False` still builds the source package and evaluates the target gates, but does
    not write `dist/{target}` — that is the CI default (no production apply).
    """
    if source == target:
        raise ValueError("source and target environments must differ")
    source_build = build(source)
    target_config = load_config(target)
    rows = load_curated_rows(source_build.artifact_dir / "curated")
    stats = TransformStats(
        accepted=int(source_build.manifest["accepted"]),
        rejected=int(source_build.manifest["rejected"]),
        reasons=dict(source_build.manifest.get("reject_reasons") or {}),
    )
    gate = evaluate(rows, stats, target_config)
    dest = dist_dir(target)
    manifest = {
        "environment": target,
        "promoted_from": source,
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "script": "transform.py",
        "script_sha256": source_build.manifest["script_sha256"],
        "accepted": stats.accepted,
        "rejected": stats.rejected,
        "reject_rate": stats.reject_rate,
        "gate": gate.as_dict(),
        "source_manifest": source_build.manifest,
        "apply": apply,
    }
    if not gate.passed:
        return Promotion(
            source=source,
            target=target,
            passed=False,
            artifact_dir=source_build.artifact_dir,
            manifest=manifest,
            gate=gate,
        )
    if apply:
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(source_build.artifact_dir, dest)
        _write_json(dest / "manifest.json", manifest)
        lake_curated = target_config.curated_dir()
        _copy_tree(dest / "curated", lake_curated)
        target_config.artifacts_dir().mkdir(parents=True, exist_ok=True)
        shutil.copy2(dest / "manifest.json", target_config.artifacts_dir() / "manifest.json")
        shutil.copy2(dest / "transform.py", target_config.artifacts_dir() / "transform.py")
        return Promotion(
            source=source,
            target=target,
            passed=True,
            artifact_dir=dest,
            manifest=manifest,
            gate=gate,
        )
    return Promotion(
        source=source,
        target=target,
        passed=True,
        artifact_dir=source_build.artifact_dir,
        manifest=manifest,
        gate=gate,
    )
