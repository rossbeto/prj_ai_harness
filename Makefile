.DEFAULT_GOAL := help
UV ?= uv

.PHONY: help setup fmt lint typecheck test ci hooks demo record

help: ## List targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

setup: ## Install dependencies from the lock and the git hooks
	$(UV) sync --locked

fmt: ## Format and auto-fix
	$(UV) run ruff format .
	$(UV) run ruff check --fix .

lint: ## ruff (check + format) and import-linter (architecture contracts)
	$(UV) run ruff check .
	$(UV) run ruff format --check .
	$(UV) run lint-imports

typecheck: ## mypy --strict
	$(UV) run mypy

test: ## Unit, contract, architecture and e2e tests with coverage (no network)
	$(UV) run pytest --cov --cov-report=term-missing:skip-covered
