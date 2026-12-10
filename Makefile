# Umbra local command surface.
#
# Start everything with one command:
#   make dev          the stack and the app on the emulator
#   make dev-build    the same, rebuilding the APK first
#   make web          the stack and the web and admin clients
#   make up           the stack only (no client)
#   make down         stop all of it
#
# Every other target wraps the command the root AGENTS.md Commands table
# documents or an existing package script. Run `make help` for the list.
SHELL := /bin/bash
.DEFAULT_GOAL := help

PNPM ?= pnpm
UV ?= uv
FLUTTER ?= flutter
COMPOSE ?= docker compose
REDOCLY ?= npx --yes @redocly/cli

MOBILE := apps/mobile
DESIGN := packages/design
STACK := scripts/dev/stack.sh

.PHONY: help up dev dev-build web mobile down logs status data-up data-down data-logs \
	install install-js install-py install-flutter \
	dev-connectors \
	build build-web build-mobile build-tokens tokens \
	test test-js test-py test-flutter test-connectors test-acceptance test-stripe test-gate \
	load-plan lint lint-js lint-py lint-flutter lint-contracts check \
	contracts migrate migrate-connectors health generate-api clean

help: ## Show this help
	@awk 'BEGIN {FS = ":.*## "; printf "Usage: make <target>\n\n"} /^[a-zA-Z0-9_.-]+:.*## / {printf "  %-24s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

# --- run the application ----------------------------------------------------

up: ## Start the local stack: data, migrations, mail sink, proxy, gateway, runtime, API
	$(STACK) up

dev: up ## Start the stack and launch the app on the emulator
	$(STACK) app

dev-build: up ## Start the stack, rebuild the APK, and launch the app
	$(STACK) app --build

web: up ## Start the stack and the web and admin dev servers
	$(PNPM) dev

mobile: ## Run Flutter with hot reload on the connected device (stack already up)
	cd $(MOBILE) && $(FLUTTER) run

down: ## Stop the stack, the app, the emulator, and the data services
	$(STACK) down

logs: ## Follow every local stack log
	$(STACK) logs

status: ## Show stack health, ports, and connected devices
	$(STACK) status

# --- data services (included in `up`) ---------------------------------------

data-up: ## Start only PostgreSQL, Redis, and object storage
	$(COMPOSE) up -d --wait

data-down: ## Stop only the Compose data services
	$(COMPOSE) down

data-logs: ## Follow the Compose data-service logs
	$(COMPOSE) logs -f

# --- install ----------------------------------------------------------------

install: install-js install-py install-flutter ## Install every dependency

install-js: ## Install JavaScript dependencies
	$(PNPM) install

install-py: ## Install Python dependencies
	$(UV) sync --all-packages

install-flutter: ## Install Flutter dependencies
	cd $(MOBILE) && $(FLUTTER) pub get

# --- focused services -------------------------------------------------------

dev-connectors: ## Start the connector service with reload
	$(UV) run uvicorn app.main:app --reload --app-dir services/connectors

# --- build ------------------------------------------------------------------

build: build-tokens build-web ## Build tokens, web, and admin (mobile: build-mobile)

build-web: ## Build the web and admin applications
	$(PNPM) build

build-tokens: ## Build the design tokens and theme
	$(PNPM) --filter @umbra/design build

tokens: build-tokens ## Alias for build-tokens

build-mobile: ## Build the release Android APK
	cd $(MOBILE) && $(FLUTTER) build apk --release

# --- test -------------------------------------------------------------------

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

# --- lint -------------------------------------------------------------------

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

# --- data and API upkeep ----------------------------------------------------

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