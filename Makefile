# chakravyuh — developer entrypoints. Every target assumes `uv sync` has run.
.DEFAULT_GOAL := help
.PHONY: help install lint fmt type test test-all cov loop-demo serve console local verify clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

install: ## Create the venv and install core + dev dependencies
	uv sync

lint: ## Ruff lint + format check
	uv run ruff check .
	uv run ruff format --check .

fmt: ## Apply ruff formatting and import sorting
	uv run ruff check --fix .
	uv run ruff format .

type: ## mypy (strict)
	uv run mypy

test: ## Fast test suite (offline, fixture-backed)
	uv run pytest -m "not slow"

test-all: ## Full suite including slow real-data / latency tests
	uv run pytest

cov: ## Fast suite with coverage report
	uv run pytest -m "not slow" --cov=chakravyuh --cov-report=term-missing

loop-demo: ## Run the canonical 5-round closed loop and print the scoreboard
	uv run chakra loop run --rounds 5 --profile demo --out artifacts/runs/demo
	uv run chakra verify artifacts/runs/demo

serve: ## Start the FastAPI scorer
	uv run chakra serve

console: ## Start the React ops console
	uv run chakra console

local: ## Print local no-Docker URLs
	@echo Scorer  http://127.0.0.1:8080/healthz
	@echo Console http://127.0.0.1:5173/

verify: lint type test ## Lint + type + fast tests — the pre-commit gate

clean: ## Remove tooling caches and build artifacts
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage coverage.xml dist build
	find . -type d -name __pycache__ -exec rm -rf {} +
