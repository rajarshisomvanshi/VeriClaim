# Common developer commands. Run `make help` for the list.
.DEFAULT_GOAL := help
PY := backend/.venv/bin

.PHONY: help setup env backend frontend test lint format check build up down logs clean

help: ## Show available commands
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

env: ## Create .env from .env.example if missing
	@test -f .env || (cp .env.example .env && echo "Created .env")

setup: env ## Install backend (venv) and frontend dependencies
	python3 -m venv backend/.venv
	$(PY)/pip install -e "backend[dev]"
	cd frontend && npm ci

backend: ## Run the API locally (reads .env)
	cd backend && .venv/bin/python -m app.main

frontend: ## Run the Vite dev server (proxies the API)
	cd frontend && npm run dev

test: ## Run backend tests
	cd backend && .venv/bin/pytest

lint: ## Lint backend (ruff) and frontend (eslint + tsc)
	cd backend && .venv/bin/ruff check app tests && .venv/bin/ruff format --check app tests
	cd frontend && npm run lint && npm run typecheck

format: ## Auto-format backend code
	cd backend && .venv/bin/ruff format app tests && .venv/bin/ruff check --fix app tests

check: lint test ## Everything CI runs

build: ## Build Docker images
	docker compose build

up: ## Start the stack with Docker Compose
	docker compose up --build -d

down: ## Stop the stack
	docker compose down

logs: ## Tail container logs
	docker compose logs -f

clean: ## Remove caches and build output
	find backend -name __pycache__ -type d -prune -exec rm -rf {} + ; rm -rf backend/.pytest_cache backend/.ruff_cache frontend/dist
