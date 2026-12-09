PYTHON ?= python
TERRAFORM ?= terraform

.PHONY: help install test lint fmt generate run build promote scan tf-fmt tf-validate

help:
	@echo "install      pip install requirements-dev.txt"
	@echo "test         pytest (no AWS)"
	@echo "lint         ruff check"
	@echo "fmt          ruff format"
	@echo "generate     synthetic orders into data/<env>/raw"
	@echo "run          transform raw -> curated"
	@echo "build        package dist/<env> after quality gates"
	@echo "promote      dry-run promote ETL script dev -> prod"
	@echo "scan         fail on committed secrets"
	@echo "tf-fmt       terraform fmt -check (skipped if terraform missing)"
	@echo "tf-validate  terraform init -backend=false && validate"

install:
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements-dev.txt

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check .

fmt:
	$(PYTHON) -m ruff format .

generate:
	$(PYTHON) -m etl generate --env dev --sample

run:
	$(PYTHON) -m etl run --env dev

build:
	$(PYTHON) -m etl build --env dev

promote:
	$(PYTHON) -m etl promote --from dev --to prod

scan:
	$(PYTHON) -m etl scan

tf-fmt:
	@$(TERRAFORM) -chdir=terraform fmt -check -recursive

tf-validate:
	$(TERRAFORM) -chdir=terraform init -backend=false
	$(TERRAFORM) -chdir=terraform validate
