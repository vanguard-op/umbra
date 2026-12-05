# ADR-002: JavaScript lint runner

- Status: Accepted
- Date: 2026-12-05

## Context

The `AGENTS.md` Commands table named ESLint as the runner for `pnpm lint`, and `scripts/lint.sh`
described itself as running "the ESLint script of every workspace project". No workspace carries an
ESLint configuration or dependency, and the accepted stack in ADR-001 does not include ESLint. The
Phase 0 gate (#16) reported the mismatch between the documented runner and the runner the repository
actually executes.

The repository already has two quality gates for JavaScript and TypeScript:

- each workspace declares `lint` as the TypeScript compiler (`tsc --noEmit`), with the two Next.js
  apps running `next typegen` first so route types exist;
- the web and admin apps append the shared design-token audit
  (`packages/design/src/audit/cli.ts`), which fails on any inlined colour, size, or shadow that does
  not resolve to a token, per `packages/design/AGENTS.md`.

`scripts/lint.sh` runs every workspace `lint` script through pnpm, so the entry point already executes
both gates.

## Decision

The JavaScript lint runner is the TypeScript compiler plus the design-token audit. The repository does
not use ESLint.

- The Commands table lists `pnpm lint` as the command and the TypeScript compiler plus design-token
  audit as the runner.
- The `scripts/lint.sh` header comment states the same runner.
- A workspace that adds TypeScript source declares `lint` as `tsc --noEmit`; an app that renders design
  values also invokes the shared audit binary rather than a second copy of the scanning rules.
- Additional lint rules, formatting enforcement, or a replacement linter are a new decision, not a
  silent addition to a workspace script.

## Consequences

- Type errors and inlined design values fail `pnpm lint` and therefore CI, identically on a runner and
  locally.
- Formatting and general code style are not enforced by a linter. Reviewers own style, and the
  TypeScript configuration owns type-level rules.
- Adding ESLint, Biome, or another linter later requires a superseding ADR and a change to the Commands
  table, the workspace scripts, and the `scripts/lint.sh` comment together.
