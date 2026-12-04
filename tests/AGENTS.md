# tests

This file is authoritative for work in this directory and its subdirectories. Root
`AGENTS.md` is the coordinator's manual: read it for repository-wide workflow, dispatch,
and verification gates.

## Scope

`tests` and every subdirectory: `e2e/`, `api/`, `fixtures/`, and `support/`. The issue's `Own` paths
are binding; everything outside `Own` is read-only. Work here writes test files, fixtures, and test
configuration; product code, contracts, and `docs/` stay read-only.

## Structure

```
tests/
  e2e/        Playwright specs and the Playwright fixtures they build on
  api/        pytest integration tests
  fixtures/   seed manifests and recorded provider and model responses
  support/    stack startup, sign-in, seeding, and cleanup helpers
```

- One Playwright spec per flow or screen behaviour in `tests/e2e/`, named for what it verifies
  (`flow-3-approval.spec.ts`). The repository-root Playwright config sets its `testDir` to
  `tests/e2e`; authenticated-page fixtures sit beside the specs in `tests/e2e/fixtures.ts`.
- One pytest module per service boundary in `tests/api/`, named `test_` plus the boundary
  (`test_policy_engine.py`). `tests/api/conftest.py` wires the database transaction, the API client, and
  the seed helper.
- Seed manifests in `tests/fixtures/` are JSON and named for the scenario they seed. Recorded
  third-party responses live under `tests/fixtures/recordings/`, one directory per provider. A manifest
  names the entities and values a scenario needs; the harness resolves their ids at run time.
- `tests/support/` holds the helpers both suites call, in the suite's language: `*.py` for pytest,
  `*.ts` for Playwright. A spec uses the fixture that starts the stack, signs in, seeds, and cleans up;
  it never boots the stack or authenticates on its own.
- Device flows run from `apps/mobile/integration_test/` against the same seed manifests; the
  `apps/mobile/AGENTS.md` file governs edits there.
- A new cross-area test goes where its boundary sits: a client driven through the API into
  `tests/e2e/`, a service exercised over HTTP or through the queue into `tests/api/`. A test of one
  package's internal logic belongs to that package's own unit suite.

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
- Packages and dependencies belong strictly in this area's coordinating manifest, never in `AGENTS.md`.
- If blocked, state the assumption or ask for clarification before proceeding.
- When a fact resists you, verify it with evidence before falling back on recall.
- User-facing copy reads as human-written.

## Discipline

- **Start the stack the way it ships.** Boot local dependencies with `docker compose up -d`, the API
  with the root command table's `uvicorn` command, and both web clients with `pnpm dev`; poll the API
  health endpoint and each client URL until they answer before the first test. Never stand a scenario's
  PostgreSQL, Redis, object store, or provider behind an in-memory or mocked substitute.
- **Wait on state, never on time.** Wait for a health response, a locator, a queue depth, or a recorded
  call. A fixed sleep, a retry count, or a raised timeout is not a wait.
- **Seed deterministically through the harness.** Load the scenario's manifest from `tests/fixtures/`,
  set the feature flags the release document assigns to the scenario, and create every entity the test
  reads. Pin the clock for a scenario that depends on a digest hour, quiet hours, expiry, or a retention
  window. Never read another run's data, a developer's local database, or production data.
- **Namespace every test.** Give each created entity a unique per-worker suffix and delete it in
  teardown — rows, object-store keys, queued jobs, cached sessions — even when the test fails.
- **Make order irrelevant.** Any spec passes alone, in any order, against a freshly migrated database.
  A test that needs another test's output is merged with it or given its own seed.
- **Reach no live third party.** No test calls a live external service: every provider and model
  response comes from `tests/fixtures/recordings/` or a local stub. A base URL that resolves outside
  localhost fails the run with the variable named.
- **Sign in through the product.** Obtain a session by driving the real sign-in route: Playwright
  registers a virtual authenticator through the CDP `WebAuthn.addVirtualAuthenticator` command for the
  passkey flow, and the admin suite completes the second factor from a seeded TOTP secret. Never inject
  a token or seed a session cookie.
- **Honor the declared device classes.** A Playwright project exists per device class the screens
  document declares; a scenario that declares a class runs in that project only.
- **Select by meaning.** Playwright locates by role and accessible name; a Flutter flow finds widgets by
  semantics label or a widget key the screen declares. Never assert on a CSS class, a widget-tree
  position, a private function, or a column order.
- **Assert the declared outcome.** Check the response shape against the `.contracts/` file and the
  visible state the flow or screen document declares, including the empty, loading, error, offline,
  submitting, permission, and read-only states the scenario's anchor names.
- **Keep the failure evidence.** On failure write the Playwright trace, screenshot, video, the API and
  worker logs, the correlation id, and the scenario manifest name to the run output directory. Never
  commit an artifact.
- **Never green a run by weakening it.** Do not tune a threshold, widen a tolerance, skip a case,
  rewrite a recording, or relax an evaluation set. The judged model bars run in the Evaluation Harness
  and the load budgets in the staging load test; this suite states neither as its own threshold.
- **Keep fixtures synthetic.** Seed identities, addresses, tokens, message text, and provider payloads
  are fabricated. No real person's data, credential, or provider token enters a fixture, a log, or a
  trace.

## Checks

| Run | Command |
|---|---|
| Cross-client end-to-end | `pnpm exec playwright test` |
| Cross-service integration | `uv run pytest tests` |
| Flutter device flows | `flutter test integration_test` in `apps/mobile` |
| Lint | `pnpm lint` |

Scope a run while iterating: `pnpm exec playwright test tests/e2e/flow-3-approval.spec.ts` for one
spec, `uv run pytest tests/api/test_policy_engine.py` for one module. The full commands above are the
check that must pass.

## Definition of Done

- All unit tests in this directory pass.
- Checks run cleanly with no unresolved stubs or TODOs.

## Report

- Report the issue number, the files changed, and the commands run with their results.
