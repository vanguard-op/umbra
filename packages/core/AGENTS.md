# packages/core

This file is authoritative for work in this directory and its subdirectories. Root
`AGENTS.md` is the coordinator's manual: read it for repository-wide workflow, dispatch,
and verification gates.

## Scope

`packages/core` and every folder beneath it. The issue's `Own` paths are binding; everything outside
`Own` is read-only.

This package is the shared TypeScript layer for `apps/web` and `apps/admin`: typed environment access,
the telemetry client and event dispatcher, and generated contract re-exports. It holds no product
domain logic and no React components. The Python services and the Flutter app never import it.

## Structure

```
packages/core/
  package.json                @umbra/core; exports map, scripts, dependencies
  tsconfig.json
  src/
    index.ts                  the only public entry; re-exports the three areas
    config/
      env.ts                  the only module that reads the environment; schema and parse
      index.ts
    telemetry/
      events.ts               event names and payload types from the analytics taxonomy
      schema.json             JSON Schema the dispatcher validates every payload against
      dispatcher.ts           consent gate, queue, flush, injected transport and clock
      index.ts
    contracts/
      index.ts                generated re-exports; written by scripts/generate-contracts.mjs
      schemas/                one generated TypeScript module per .contracts/schemas/*.json
  scripts/
    generate-contracts.mjs    reads .contracts/ and writes src/contracts/
  test/
    config/
    telemetry/
    contracts/
```

- `src/config/` parses the environment once into a typed object. `env.ts` is the only file in `src/`
  that touches `process.env`.
- `src/telemetry/` accepts an event from a caller, validates it, gates it on consent, and hands it to
  the injected transport. The dispatcher owns queue order; the app owns consent state and identifiers.
- `src/contracts/` is generated output. `scripts/generate-contracts.mjs` writes it from `.contracts/`;
  nothing in this folder is authored by hand.
- `test/` mirrors `src/`, one folder per area. `test/contracts/` fails when generation drifts from
  `.contracts/`.
- A new shared concern goes in the folder that names it. A fourth top-level folder under `src/` is a
  structural decision the coordinator records before the folder is created.

## Task rules

- Work only inside the issue's `Own` paths; everything outside `Own` is read-only.
- Code tasks never write under `docs/`. A doc gap becomes a `doc-gap` issue.
- Commit only your owned paths. Conventional Commits linking spec and issue: cite the anchor the specification map defines, and `Fixes #<n>`. Never `git add -A`.
- Branch from `main` with `<class>/<issue-number>-<slug>` (e.g. `implement/12-feat-001-auth`), open a PR, never push to `main`.
- In code and tests, cite the durable anchors the specification map defines (`FEAT-###, NFR-###, EVT-###, R-###, Flow #, Screen #, schema entity names`), or `C-###`. Commits and PRs link the spec and the GitHub issue.
- Implement all states, schemas, and events assigned to your area; never leave stubbed states or skip declared non-happy paths.
- Never log or commit secrets, tokens, or unmasked identity; credentials live in the secret store.
- Document code inline with docstrings and comments on non-obvious logic; skip trivial comments. Never create ad-hoc markdown documentation files.
- Write lean unit tests for the behavior your issue names.
- If a contract is wrong or incomplete, report a change request; never deviate.
- Execute strictly against the assigned issue contract. Never modify files outside your owned paths. If feedback or findings uncover defects outside your scope, report back to the coordinator for triage rather than performing out-of-scope edits.
- Do not reinvent the wheel: prefer established, battle-tested ecosystem packages over bespoke implementations. Research standard libraries and agree with the user before adding or changing external dependencies.
- Check the harness for capabilities that fit the task — installed skills, MCP servers, and tools — and use the ones that apply. They add capability and never replace these rules; when none applies, proceed from them.
- Packages and dependencies belong strictly in this area's manifest (package.json), never in `AGENTS.md`.
- If blocked, state the assumption or ask for clarification before proceeding.
- When a fact resists you, verify it with evidence before falling back on recall.
- User-facing copy reads as human-written.

## Discipline

- **Shared surface only.** Add code here only when both `apps/web` and `apps/admin` import it. A helper
  one app uses stays in that app; a helper that encodes a feature rule belongs to the client or service
  that owns the feature.
- **No domain logic, no framework.** No React, no Next.js, no route handlers, no policy evaluation, no
  entity mapping. `src/` imports no `react`, no `next`, and no Node built-in, so the package bundles for
  a browser build as it stands. A module that needs one is app code; Node built-ins stay in `scripts/`
  and `test/`.
- **One public entry.** `src/index.ts` and the `exports` map in `package.json` define what apps may
  import. Apps import `@umbra/core`; never a deep path such as `@umbra/core/src/telemetry/schema.json`.
  Renaming or removing an export is a breaking change: name every consumer that must change in the PR.
- **Environment is typed and read once.** `src/config/env.ts` parses the environment with one schema;
  every variable core reads is declared there with its type, required or optional status, and a
  one-line meaning. A missing required value throws during parse and names the variable, never its
  value. No non-null assertion and no silent default for a required key.
- **No secret crosses this package.** Both apps bundle `src/` for the browser. A value that must stay
  server-side — API key, signing secret, vault token, database URL — is read in the app's own server
  module and never declared in the core schema. A config value that reaches a browser bundle is public
  by definition.
- **Validate before dispatch; send nothing invalid.** Every event is checked against
  `src/telemetry/schema.json` before it enters the queue. A payload that fails is rejected and
  returned as a failure result; the dispatcher never throws into the call site and never sends a
  partial or coerced event. The failure names the event and the failing schema path, never the payload.
- **The taxonomy owns event names.** `src/telemetry/events.ts` carries one typed entry per event the
  two web apps emit, keyed by the name in `docs/Umbra/analytics.md`. An event the taxonomy does not
  declare is a `doc-gap`, not a new key. The dispatcher fills the common envelope from the caller's
  `TelemetryContext`; a payload carries only event-specific fields.
- **Consent is an input, not a decision.** The dispatcher sends nothing until the app reports consent
  accepted, and returns to suppression when consent is withdrawn. Core never evaluates the privacy
  notice, infers consent from a route, or emits from a gate or invite surface.
- **Pseudonymous by construction.** Identifiers arrive as opaque strings the app supplies; core never
  derives one from an email, name, or device value. The payload types declare no email, display name,
  message body, memory content, report detail, approval note, or token field. A new field that could
  carry free text is checked against the analytics governance before it is added.
- **No sampling, storage, or retention in core.** The dispatcher forwards every accepted event to the
  transport. Sampling, aggregation, retention, and deletion belong to the analytics pipeline; core
  writes no browser storage, no file, and no queue that outlives the page.
- **Import has no effects.** Importing a module starts no timer, opens no connection, and reads no
  storage. The dispatcher takes its transport, clock, and identifier factory as arguments, so a test
  constructs one without a network or a real clock.
- **Correlation identifiers pass through.** The app supplies the request's `correlation_id`; the
  dispatcher attaches it and never mints a second one. An event that requires a correlation id and
  receives none is rejected as a failure result, not sent with a generated substitute.
- **Contracts are derived, never edited.** `src/contracts/` is written by
  `scripts/generate-contracts.mjs` from `.contracts/`. A type the schema does not declare is not added
  by hand; the next generation reverts a hand edit. When generated output and `.contracts/` disagree,
  the contract wins and the generator is fixed. A contract that cannot express what a screen needs
  becomes a `change-request` issue for that `C-###`.
- **Tests are offline and deterministic.** Every test injects the transport, clock, and identifier
  factory and runs with no network, no real timer, and no wall-clock assertion. Flush and retry
  behavior is driven by `vi.useFakeTimers()`. A test that reaches the analytics endpoint is a defect.

## Checks

| Purpose | Command |
|---|---|
| Install workspace dependencies | `pnpm install` |
| Build | `pnpm --filter @umbra/core build` |
| Test | `pnpm --filter @umbra/core test` |
| Lint | `pnpm --filter @umbra/core lint` |

Run all four before reporting. A type error or a lint finding blocks the PR.

## Definition of Done

- All unit tests in this directory pass.
- Checks run cleanly with no unresolved stubs or TODOs.

## Report

- Report the issue number, the files changed, and the commands run with their results.
