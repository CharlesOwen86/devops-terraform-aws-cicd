from __future__ import annotations

from pathlib import Path


def test_github_actions_lints_tests_and_validates_terraform(project_root: Path) -> None:
    workflow = (project_root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "ruff check" in workflow
    assert "pytest" in workflow
    assert "terraform fmt" in workflow
    assert "terraform validate" in workflow
    assert "terraform init -backend=false" in workflow
    assert "python -m etl scan" in workflow
    assert "python -m etl promote --from dev --to prod" in workflow
    assert "terraform apply" not in workflow
    assert "terraform plan" not in workflow
