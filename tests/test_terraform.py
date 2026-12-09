from __future__ import annotations

from pathlib import Path

FLAGS = (
    "enable_s3",
    "enable_glue",
    "enable_glue_crawler",
    "enable_iam_deploy_role",
    "enable_github_oidc",
)


def _read(root: Path, *parts: str) -> str:
    return (root.joinpath(*parts)).read_text(encoding="utf-8")


def test_expensive_resources_default_off(project_root: Path) -> None:
    variables = _read(project_root, "terraform", "variables.tf")
    example = _read(project_root, "terraform", "terraform.tfvars.example")
    for flag in FLAGS:
        assert flag in variables
        assert f"{flag}" in example
        assert "default     = false" in variables or "default = false" in variables
        # example file sets every flag false
        assert f"{flag}" in example
    for line in example.splitlines():
        stripped = line.strip()
        if stripped.startswith("enable_") and "=" in stripped:
            assert stripped.endswith("false")


def test_lake_prefixes_and_optional_glue_oidc(project_root: Path) -> None:
    s3 = _read(project_root, "terraform", "s3.tf")
    glue = _read(project_root, "terraform", "glue.tf")
    oidc = _read(project_root, "terraform", "oidc.tf")
    iam = _read(project_root, "terraform", "iam.tf")
    assert "raw/orders/" in _read(project_root, "terraform", "variables.tf")
    assert "aws_s3_bucket" in s3
    assert "var.enable_s3" in s3
    assert "aws_glue_catalog_database" in glue
    assert "var.enable_glue" in glue
    assert "aws_iam_openid_connect_provider" in oidc
    assert "token.actions.githubusercontent.com" in oidc
    assert "AssumeRoleWithWebIdentity" in iam
    assert "aws_iam_role" in iam


def test_env_tfvars_and_workspaces_documented(project_root: Path) -> None:
    readme = _read(project_root, "README.md")
    assert "terraform workspace" in readme
    dev = _read(project_root, "terraform", "envs", "dev.tfvars.example")
    prod = _read(project_root, "terraform", "envs", "prod.tfvars.example")
    assert 'environment  = "dev"' in dev
    assert 'environment  = "prod"' in prod
    for body in (dev, prod):
        assert "enable_s3               = false" in body
        assert "enable_github_oidc      = false" in body
