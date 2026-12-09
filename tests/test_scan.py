from __future__ import annotations

from pathlib import Path

from etl.scan import scan_tree


def test_repo_has_no_committed_secrets(project_root: Path) -> None:
    report = scan_tree(project_root)
    assert report.ok, [f"{f.path}:{f.line} {f.kind}" for f in report.findings]
    assert report.files_scanned > 10
