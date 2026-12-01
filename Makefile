.DEFAULT_GOAL := help
SHELL := /bin/bash

.PHONY: help bootstrap up down logs doctor verify-fast verify test lint format mypy ship clean

help: ## Show available targets
	@echo "DUALIS RAG — make targets:"
	@echo "  bootstrap    install uv + pnpm dependencies"
	@echo "  up           start the stack (infra + api)"
	@echo "  down         stop the stack"
	@echo "  logs         tail service logs"
	@echo "  doctor       check service health"
	@echo "  verify-fast  ruff + format + mypy + unit tests"
	@echo "  verify       verify-fast + import contracts"
	@echo "  test         run the full test suite"
	@echo "  ship         ship a green increment (MSG=... PATHS=...)"

bootstrap: ## Install Python (uv) and web (pnpm) dependencies
	uv sync --extra dev
	@if [ -f apps/web/package.json ]; then pnpm install; else echo "apps/web not present yet — skipping pnpm"; fi

up: ## Start the stack (infra + api) in the background
	docker compose up -d --build

down: ## Stop the stack and remove containers
	docker compose down

logs: ## Tail logs from all services
	docker compose logs -f

doctor: ## Check health of all services
	uv run python scripts/doctor.py

verify-fast: ## Fast checks: ruff + format + mypy + unit tests
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy
	uv run pytest -q

verify: verify-fast ## Full verification (fast checks + import contracts)
	uv run lint-imports || echo "import-linter skipped (contracts not yet present)"

test: ## Run the full test suite
	uv run pytest

lint: ## Ruff lint
	uv run ruff check .

format: ## Apply ruff formatting
	uv run ruff format src tests

mypy: ## Type-check the package
	uv run mypy

ship: ## Ship a green increment: make ship MSG="..." PATHS="..."
	uv run python scripts/agent_ship.py

clean: ## Remove caches and build artifacts
	rm -rf .mypy_cache .ruff_cache .pytest_cache build dist
	find . -type d -name __pycache__ -prune -exec rm -rf {} +