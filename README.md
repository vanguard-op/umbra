# Umbra

Umbra is a social app where every person has a personal agent — a **shadow** — that talks to friends'
agents and acts for its owner under rules the owner sets. The owner reads what happened, changes the
rules, or takes over the conversation.

## Repository layout

| Path | What it holds |
|---|---|
| `apps/mobile/` | Flutter client for iOS and Android |
| `apps/web/` | Next.js owner web client and one-off recipient consent |
| `apps/admin/` | Next.js Trust and Safety console |
| `packages/design/` | Design tokens and theme generated from the brand document |
| `packages/core/` | Shared TypeScript config, telemetry, and generated contract re-exports |
| `services/api/` | FastAPI gateway and domain modules |
| `services/shadow-runtime/` | Python ADK shadow runtime, prompts, and tool schemas |
| `services/connectors/` | OAuth grants, token vault, and Google/Microsoft adapters |
| `services/workers/` | Safety, notification, digest, analytics, and deletion jobs |
| `infra/` | Terraform, environments, CI/CD, and secrets |
| `tests/` | Cross-area integration tests and verification support |
| `docs/` | Private specification submodule |
| `.contracts/` | Frozen interface contracts and entity schemas |
| `.assets/` | Brand and illustration asset ledger |

## Specification

The canonical product specification lives in the private repository
[vanguard-op/umbra-docs](https://github.com/vanguard-op/umbra-docs), mounted at `docs/`. Access to that
repository is required; an anonymous clone of this public repository cannot fetch the submodule.

```bash
git clone --recurse-submodules https://github.com/vanguard-op/umbra.git
# or, after a normal clone:
git submodule update --init
```

Start reading at [docs/Umbra/overview.md](docs/Umbra/overview.md).

## Building

The build rules live in [AGENTS.md](AGENTS.md). Any coding agent working here must read the nearest
`AGENTS.md` first; the root file carries the specification map, phase order, task contract, and
verification gate.

The root `Makefile` wraps the command table for local use. `make help` lists every target; the table in
`AGENTS.md` remains the normative reference.

Prerequisites for the confirmed stack: Flutter 3.47.9, Node 24, pnpm 10, Python 3.14, uv 0.12, Docker,
and GitHub CLI 2.94 or newer.

## Commands

```bash
make help          # every target and a one-line description
make install       # JS, Python, and Flutter dependencies
make data-up       # PostgreSQL, Redis, and object storage
make migrate       # API Alembic chain
make dev           # web and admin
make dev-api       # API gateway, in a second terminal
make dev-connectors
make dev-mobile    # selected Flutter device
make check         # lint + unit suites
```

| Target | What it does |
|---|---|
| `make install` | Installs pnpm, uv, and Flutter dependencies |
| `make data-up` / `make data-down` | Starts or stops the local Compose data services |
| `make dev` | Starts the owner web client and admin console |
| `make dev-api` / `make dev-connectors` | Starts the API or connector service with reload |
| `make dev-mobile` | Runs the Flutter client on the selected device |
| `make build` / `make build-mobile` | Builds tokens + web + admin, or the release APK |
| `make test` | Vitest, Python, and Flutter unit suites |
| `make test-connectors` | Connector suite in its own process |
| `make test-acceptance` / `make test-stripe` | C-006 connector and Stripe test-mode acceptance |
| `make test-gate` | Phase gate suite against a booted stack |
| `make lint` | TypeScript, Ruff, Flutter, and contract lint |
| `make contracts` | Redocly OpenAPI lint |
| `make migrate` / `make migrate-connectors` | Apply the API or connector migrations |
| `make health` | Checks `http://127.0.0.1:8000/health` |
| `make clean` | Removes generated build output and Flutter caches |

The acceptance and gate targets expect the data services, API, and connector to be running. `make
load-plan` prints the 2× NFR profile without contacting the stack.

## Status

Phase 0 (Foundation & Tooling), Phase 1 (Private Beta), and Phase 2 (Public Launch) are delivered.
Phase 2 covers connected-account actions, approvals, the action log and undo, recipient controls, and
the admin console. Phase 3 (Retention and Control) is next: the activity digest and shadow tone
controls.
