# Contributing

Thanks for improving this pipeline. Keep changes small, tested, and free of secrets.

## Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
make install
```

Copy examples, never commit the filled-in files:

```bash
cp .env.example .env
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
```

## Checks to run locally

```bash
make lint
make test
make scan
python -m etl promote --from dev --to prod
```

GitHub Actions runs Ruff + Pytest + `python -m etl scan` + a **dry-run** promote, then a second job with `terraform fmt -check` and `terraform validate`. Unit tests must pass without AWS credentials or a Terraform binary. CI must not `terraform apply`.

## Project conventions

- `etl/transform.py` is the tiny ETL script that gets packaged into `dist/<env>/`.
- Promotion copies that script plus curated JSONL after **prod** quality gates (`environments/prod/config.json`).
- Terraform compute/catalog flags (`enable_s3`, `enable_glue`, `enable_glue_crawler`, `enable_iam_deploy_role`, `enable_github_oidc`) default **false**.
- Prefer GitHub OIDC over long-lived access keys when you later enable AWS.
- Do not commit `.env`, `terraform.tfvars`, tokens, or lake dumps under `data/dev` / `data/prod`.

## Pull requests

1. Branch from `main`.
2. Include tests for transform, gates, promote, scan, or Terraform flag changes.
3. Describe whether you touched the Python ETL, GitHub Actions, or AWS Terraform.
