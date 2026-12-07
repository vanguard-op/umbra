# Umbra local command surface.
#
# Every target wraps the command the root AGENTS.md Commands table documents or
# an existing package script. Nothing here changes behavior: it is a discoverable
# shortcut layer for local use. Run `make help` for the list.
SHELL := /bin/bash
.DEFAULT_GOAL := help

PNPM ?= pnpm
UV ?= uv
FLUTTER ?= flutter
COMPOSE ?= docker compose
REDOCLY ?= npx --yes @redocly/cli

MOBILE := apps/mobile
DESIGN := packages/design

.PHONY: help install install-js install-py install-flutter data-up data-down data-logs \
	dev dev-web dev-api dev-connectors dev-mobile \
	build build-web build-mobile build-tokens tokens \
	test test-js test-py test-flutter test-connectors test-acceptance test-stripe test-gate \
	load-plan lint lint-js lint-py lint-flutter lint-contracts check \
	contracts migrate migrate-connectors health generate-api clean

help: ## Show this help
	@awk 'BEGIN {FS = ":.*## "; printf "Usage: make <target>\n\n"} /^[a-zA-Z0-9_.-]+:.*## / {printf "  %-24s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: install-js install-py install-flutter ## Install every dependency

install-js: ## Install JavaScript dependencies
	$(PNPM) install

install-py: ## Install Python dependencies
	$(UV) sync --all-packages

install-flutter: ## Install Flutter dependencies
	cd $(MOBILE) && $(FLUTTER) pub get

data-up: ## Start local PostgreSQL, Redis, and object storage
	$(COMPOSE) up -d --wait

data-down: ## Stop the local data services
	$(COMPOSE) down

data-logs: ## Follow the local data-service logs
	$(COMPOSE) logs -f

dev: dev-web ## Start the web and admin clients (alias)

dev-web: ## Start web and admin development servers
	$(PNPM) dev

dev-api: ## Start the API gateway with reload
	$(UV) run uvicorn app.main:app --reload --app-dir services/api

dev-connectors: ## Start the connector service with reload
	$(UV) run uvicorn app.main:app --reload --app-dir services/connectors

dev-mobile: ## Run the mobile app on the selected device
	cd $(MOBILE) && $(FLUTTER) run

build: build-tokens build-web ## Build tokens, web, and admin (mobile: build-mobile)

build-web: ## Build the web and admin applications
	$(PNPM) build

build-tokens: ## Build the design tokens and theme
	$(PNPM) --filter @umbra/design build

tokens: build-tokens ## Alias for build-tokens

build-mobile: ## Build the release Android APK
	cd $(MOBILE) && $(FLUTTER) build apk --release

test: test-js test-py test-flutter ## Run the unit suites

test-js: ## Run the Vitest suites
	$(PNPM) test

test-py: ## Run the Python suites (connectors have their own target)
	$(UV) run pytest

test-flutter: ## Run the Flutter suite
	cd $(MOBILE) && $(FLUTTER) test

test-connectors: ## Run the connector suite in its own process
	cd services/connectors && $(UV) run pytest

test-acceptance: ## Run the C-006 connector acceptance suite
	UMBRA_CONNECTOR_ACCEPTANCE=1 $(UV) run pytest tests/connectors

test-stripe: ## Run the Stripe test-mode lifecycle acceptance suite
	UMBRA_STRIPE_ACCEPTANCE=1 $(UV) run pytest tests/phase2/stripe

test-gate: ## Run the Phase 2 gate suite against a booted stack
	UMBRA_PHASE2_GATE=1 $(UV) run pytest tests/phase2/gate

load-plan: ## Print the local 2x NFR-001/NFR-003 load plan
	$(UV) run python -m tests.performance.load_harness.runner plan --environment development --scale 2 --base-url "$${UMBRA_LOAD_BASE_URL:-http://127.0.0.1:8000}"

lint: lint-js lint-py lint-flutter lint-contracts ## Run every linter

lint-js: ## TypeScript check and design-token audit
	$(PNPM) lint

lint-py: ## Ruff
	$(UV) run ruff check .

lint-flutter: ## Flutter analyze
	cd $(MOBILE) && $(FLUTTER) analyze

lint-contracts: ## Redocly OpenAPI lint
	$(REDOCLY) lint .contracts/api/openapi.yaml

check: lint test ## Run lint and the unit suites

contracts: lint-contracts ## Alias for lint-contracts

migrate: ## Apply the API Alembic migrations
	$(UV) run alembic -c services/api/alembic.ini upgrade head

migrate-connectors: ## Apply the connector Alembic migrations
	cd services/connectors && $(UV) run alembic -c app/db/migrations/alembic.ini upgrade head

health: ## Check the local API health endpoint
	curl -fsS http://127.0.0.1:8000/health

generate-api: ## Regenerate the owner web API client from C-001
	$(PNPM) --filter @umbra/web generate:api

clean: ## Remove generated build output and Flutter caches
	rm -rf apps/web/.next apps/admin/.next $(DESIGN)/dist packages/core/dist
	cd $(MOBILE) && $(FLUTTER) clean
