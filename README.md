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

Phase 0 (Foundation & Tooling) delivered the manifests, pinned toolchains, CI, design tokens,
telemetry client, health check, and database/migration harness. The command table in `AGENTS.md` is
live: every row runs the script that ships.

Prerequisites for the confirmed stack: Flutter 3.47.9, Node 24, pnpm 10, Python 3.14, uv 0.12, Docker,
and GitHub CLI 2.94 or newer.

## Status

Phase 0 (Foundation & Tooling) is delivered. Phase 1 (Private Beta) is next, delivering account
creation, owner memory, delegation policy, the friend graph, shadow conversation, agent disclosure, and
safety review.
