# ADR-001: Technology stack and platform choices

- Status: Accepted
- Date: 2026-12-03

## Context

The specification defines the architectural, functional, and performance requirements for Umbra. The
technology stack, runtime, frameworks, and tooling were selected to fulfill these constraints and
quality targets.

## Decision

The following stack and platform choices are adopted:

| Layer | Choice | Version or pin |
|---|---|---|
| Mobile client | Flutter + Dart | Flutter 3.47.9, Dart 3.13.7 |
| Mobile state and routing | Riverpod, go_router, freezed/json_serializable | pinned in `apps/mobile/pubspec.yaml` |
| Owner web client | Next.js App Router + TypeScript | Next.js 16.5.0, TypeScript 7.0.2, Node 24.22.3 |
| Admin console | Next.js App Router + TypeScript | Next.js 16.5.0, TypeScript 7.0.2 |
| Web styling | Tailwind CSS mapped to design tokens | Tailwind CSS 4.3.5 |
| JavaScript workspace | pnpm | pnpm 10.32.0 |
| API gateway and domain services | Python + FastAPI | Python 3.14.3, FastAPI 0.165.1 |
| Persistence layer | SQLAlchemy async + Alembic + Pydantic | SQLAlchemy 2.1.9, Alembic 1.20.1, Pydantic 2.14.4 |
| Shadow runtime | Google Agent Development Kit | google-adk 2.15.1, pinned to a tested minor version |
| Python environment | uv workspace | uv 0.12.15 |
| Primary data store | PostgreSQL + pgvector | PostgreSQL 16, pgvector current |
| Cache and idempotency | Redis | Redis 7 |
| Object storage | S3-compatible object store | provider chosen in Phase 0 |
| Contracts | OpenAPI 3.1 | Spectral lint |
| Tests | Flutter test, Vitest, Playwright, pytest | Vitest 5.1.2, Playwright 1.65.2 |
| CI/CD | GitHub Actions | |
| Infrastructure | Terraform + Docker Compose for local services | |

## Consequences

- Toolchains and package manifests are bootstrapped and pinned during Phase 0 (Foundation).
- Commands defined for build, test, and verification are wired into repo scripts and CI/CD.
- Code written in subsequent roadmap phases must conform to these platform choices.
- The docs live in the private `vanguard-op/umbra-docs` repository and are mounted as a submodule;
  everyone who clones the public code repository needs access to the docs repository.
