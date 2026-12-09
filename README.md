# DevOps in Data Engineering — CI/CD, Terraform, AWS

Automate a **small data-engineering footprint** the way CodeWithYu walks in [DevOps in Data Engineering: End-to-End Automation with CI/CD, Terraform & AWS](https://www.youtube.com/watch?v=RAPAO2ZMZb4) (`RAPAO2ZMZb4`). The catalog also lists a **Part 1** cut (~57 min) and a longer companion (~2h45). Chapter timestamps below come from [Class Central](https://www.classcentral.com/course/youtube-devops-in-data-engineering-end-to-end-automation-with-ci-cd-terraform-aws-part-1-442515) (fetched 2026-12-09, America/New_York) and track the long recording.

This repository is **original code**, not a copy of paid/buymeacoffee sources. It sits on the playlist [AWS End to End Data Engineering Projects](https://www.youtube.com/watch?v=LSlt6iVI_9Y&list=PL_Ct8Cox2p8WjETeFftZePYTvuTRDx5h-). Sibling of `C:\Users\thoma\OneDrive\Documents\data-projects\reddit-aws-pipeline` — do not mix the trees.

Local path: **no AWS apply**. Terraform flags (`enable_s3`, `enable_glue`, `enable_glue_crawler`, `enable_iam_deploy_role`, `enable_github_oidc`) default **false**. GitHub Actions runs **ruff, pytest, a secret scan, a dry-run ETL promotion, and `terraform fmt` + `validate`**. It never runs `plan` or `apply`.

## Architecture

```mermaid
flowchart LR
  subgraph Dev["Developer laptop"]
    Code[etl/transform.py]
    Gen[python -m etl generate]
    Unit[pytest + ruff]
  end

  subgraph GHA["GitHub Actions CI"]
    Lint[Ruff]
    Test[Pytest]
    Scan[Secret scan]
    Tf[terraform fmt / validate]
    Dry[Promote dry-run]
  end

  subgraph Envs["Environments"]
    DevLake["data/dev lake prefixes"]
    ProdLake["data/prod lake prefixes"]
    DistDev["dist/dev ETL package"]
    DistProd["dist/prod ETL package"]
  end

  subgraph AWS["AWS — flags default off"]
    S3["S3 lake prefixes"]
    Glue["Glue catalog"]
    IAM["Deploy IAM role"]
    OIDC["GitHub OIDC"]
  end

  Code --> Unit
  Gen --> DevLake
  Unit --> GHA
  Lint --> Test --> Scan --> Dry
  Tf --> Dry
  Dry -->|gates fail| Stop[Block merge]
  Dry -->|gates pass --apply| DistProd
  DevLake --> DistDev
  DistDev --> DistProd
  DistProd --> ProdLake
  DistProd -.->|optional apply| S3
  S3 --- Glue
  IAM --- OIDC
```

Lake prefixes (local mock under `data/<env>/`, Terraform when `enable_s3=true`): `raw/orders/`, `curated/orders/`, `artifacts/etl/`, `athena-results/`.

## How to run locally without AWS

Unit tests and the file-lake demo need only Python 3.11 (3.10 works on this machine). **No Terraform binary, no AWS account, no keys.**

```powershell
cd C:\Users\thoma\OneDrive\Documents\data-projects\devops-terraform-aws-cicd
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements-dev.txt
copy .env.example .env
python -m pytest
python -m etl generate --env dev --sample
python -m etl run --env dev
python -m etl build --env dev
python -m etl promote --from dev --to prod
python -m etl scan
```

`--apply` on `promote` copies the tiny ETL script plus curated JSONL into `dist/prod` and the prod lake mock **after prod quality gates**. Omit it (CI default) to evaluate gates without writing prod.

Terraform on a machine that has the CLI (CI installs it):

```powershell
cd terraform
terraform init -backend=false
terraform fmt -check -recursive
terraform validate
terraform workspace new dev
# terraform plan -var-file=envs/dev.tfvars   # only if you accept a real AWS plan
```

Workspaces: `dev` and `prod` with `terraform/envs/*.tfvars.example`. Copy to gitignored `*.tfvars` if you ever plan against an account. **Do not apply from this repo's default path.**

## Promotion

| Env | Config | Gates |
| --- | --- | --- |
| `dev` | `environments/dev/config.json` | `min_rows=1`, `max_reject_rate=0.5` |
| `prod` | `environments/prod/config.json` | `min_rows=3`, `max_reject_rate=0.2` |

`python -m etl promote --from dev --to prod --apply` reuses the same `etl/transform.py`, stamps `dist/prod/manifest.json` with checksums, and copies the script to `data/prod/artifacts/etl/`. Prod is blocked when row counts or reject rate miss the stricter gates.

## Video coverage

| Time | Chapter | In this repo |
| --- | --- | --- |
| 0:00 | Introduction | README |
| 1:22 | Introduction to DevOps in Data Engineering | this page |
| 3:44 | Why CI/CD for Data Engineering | mermaid + GHA |
| 6:44 | Key DevOps tools | Terraform, GitHub Actions, pytest, ruff |
| 11:26 | Automated Testing in Data Engineering | `tests/` |
| 13:17 | Challenges in Data Engineering DevOps | env-specific gates, default-off AWS |
| 19:19 | System Architecture | mermaid |
| 21:30 | Setting up Terraform IaC project Scratch | `terraform/` |
| 43:00 | Generating Data for Automation | `python -m etl generate` |
| 1:25:49 | Writing End to End Unit tests | `tests/test_*.py` |
| 1:42:50 | DevOps Automation with Github Actions | `.github/workflows/ci.yml` |
| 1:50:00 | Automating Security and Vulnerability Scanning | `python -m etl scan` |
| 2:10:00 | Dev Environment Automation | `environments/dev`, workspace `dev` |
| 2:15:00 | Deploying to Production Environment | `promote --from dev --to prod` |
| 2:20:00 | DevOps Automation for AWS Data Engineering | S3 prefixes, IAM, optional Glue, GitHub OIDC |
| 2:41:00 | Results And Automation of Results | `dist/*/manifest.json` |
| 2:43:00 | Outro | CONTRIBUTING |

Full outline: `notes/VIDEO.md`.

## Layout

| Path | Role |
| --- | --- |
| `etl/` | generate, transform, quality gates, promote, secret scan |
| `environments/` | per-env JSON (dev vs prod lake + gates) |
| `terraform/` | S3 prefixes, IAM deploy role, optional Glue, GitHub OIDC |
| `.github/workflows/ci.yml` | lint, pytest, scan, dry-run promote, `terraform fmt`/`validate` |
| `data/samples/orders.jsonl` | committed fixture |
| `tests/` | unit + file-content checks (no AWS) |

## License

MIT. See `LICENSE`.
