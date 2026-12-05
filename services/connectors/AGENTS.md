# services/connectors

This file is authoritative for work in this directory and its subdirectories. Root
`AGENTS.md` is the coordinator's manual: read it for repository-wide workflow, dispatch,
and verification gates.

## Scope

Covers `services/connectors/` and every subdirectory. The issue's `Own` paths are binding; everything outside `Own` is read-only.

## Structure

FastAPI service on Python 3.14. `app/main.py` builds the app; `app/config.py` is the only place that reads environment settings. Provider client credentials come from the managed secret store and are never committed. The service owns connection metadata in PostgreSQL, keeps idempotency reservations in Redis, and reaches token material only through `app/vault/client.py`.

```
services/connectors/
  pyproject.toml
  alembic.ini
  app/
    main.py
    config.py
    api/
      oauth.py
      connections.py
      actions.py
      health.py
    oauth/
      flow.py
      state.py
      scopes.py
    providers/
      base.py
      google.py
      microsoft.py
      registry.py
    vault/
      client.py
    actions/
      executor.py
      idempotency.py
      errors.py
    webhooks/
      lifecycle.py
    db/
      session.py
      models.py
      migrations/
  tests/
    unit/
    integration/
```

- `api/oauth.py` exposes the connect and callback routes. The callback carries no owner session; `oauth/state.py` verifies a signed, single-use state that binds owner, provider, and PKCE verifier before `oauth/flow.py` exchanges the code server-side. State and verifier live in Redis under the state value and are deleted on first use.
- `providers/base.py` defines the adapter protocol: declared capabilities, each capability's minimum scopes, authorization URL, token exchange and refresh, execute, undo, revoke, and webhook verification. `oauth/scopes.py` builds the authorization request from those declarations, and `oauth/flow.py` serializes refresh per connection so a rotated refresh token is stored before the next call. Each adapter pins its provider API version in one module constant. `google.py` and `microsoft.py` are the only modules that know a vendor request or response shape; nothing outside `providers/` imports them.
- `actions/executor.py` is the only path from an Action to a provider call. It checks owner, grant state, and granted capability, reserves the idempotency key, loads the token through the vault, calls the adapter, and records a typed outcome from `actions/errors.py` with the provider object identifier the Action stores as its external reference.
- `api/connections.py` serves grant listing and revocation; `api/actions.py` serves execute and undo. Neither calls a provider directly: revocation goes through grant state and the vault, execution through `actions/executor.py`.
- `webhooks/lifecycle.py` mounts the provider notification route, verifies each notification through its adapter before any state change, treats a repeated notification as a no-op, and routes revocation and invalidation into the same path as an owner revocation.
- `db/models.py` stores connection metadata and the opaque `tokenRef`; it has no access-token, refresh-token, authorization-code, or ciphertext column. Schema changes are Alembic revisions under `db/migrations/`; never edit a revision that has been applied.
- `api/health.py` reports process, database, Redis, and vault readiness. Provider reachability is not a readiness condition: a provider failure returns a retryable typed result so the Action Executor queues the action, and the service stays ready.
- New provider support adds one adapter module, one `registry.py` binding, and adapter tests with a stub transport. It never adds a provider branch to `actions/`, the routes, or the schemas.
- When the issue names a `C-###`, request and response models follow it; entity fields come from `.contracts/schemas/` (`Connection.json`, `Action.json`). Do not restate a contract field in a second model.
- `tests/unit/` covers flow, scope, idempotency, revocation, adapter translation, and webhook verification with the vault faked and provider HTTP stubbed. `tests/integration/` covers the routes and database through FastAPI's test client. No test calls a live provider.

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
- Packages and dependencies belong strictly in this area's manifest (pyproject.toml), never in `AGENTS.md`.
- If blocked, state the assumption or ask for clarification before proceeding.
- When a fact resists you, verify it with evidence before falling back on recall.
- User-facing copy reads as human-written.

## Discipline

- **Minimum scope only.** At connect time request exactly the union of scopes the owner's enabled capabilities need. Build the authorization request in `oauth/scopes.py` from the adapters' capability-to-scope maps, not from a provider default or a copy of another adapter's list. Parse and compare granted scopes only through `oauth/scopes.py`, matching exact tokens rather than prefixes.
- **Token vault boundary.** `app/vault/client.py` is the only code that reads or writes token material. No access token, refresh token, authorization code, or vault plaintext is returned to a client, written to the primary store, cached in Redis, logged, or placed in an error payload; a client response carries connection metadata and, only where the contract requires it, the opaque `tokenRef`. The vault resolves a reference only in the owner's region; never copy or cache ciphertext across regions.
- **Revocation is immediate and total.** On owner revocation, commit `Connection.status = revoked` with `revokedAt` first, then delete the vault secret; a failed delete leaves the revocation pending in a retry job and the grant unusable, never active. Refuse every later execution for that connection and return a cancelled outcome for an action already in flight before its provider call; the Action Executor records the action state. A provider-reported revocation follows the same path but records `error` and the reconnect state. An `invalid_grant` on refresh records `error` and the reconnect state and deletes the dead vault secret; the connection record stays for the owner to reconnect.
- **Idempotency before the call.** Require the action's idempotency key on every execution request — the key the Action Executor derives from thread, owner, and action plan hash — and reject an execution that arrives without one. Reserve the key in Redis before the first provider call and record the typed outcome under it. A duplicate request returns the recorded outcome; a concurrent duplicate returns in-progress; neither issues a second external call. Send the provider's native idempotency key on every mutating call that accepts one. When Redis is unavailable, refuse the execution instead of calling the provider without a reservation.
- **Typed timeouts and bounded retries.** Run every adapter call under connect and read timeouts from `app/config.py`. Retry only connection failures, 429, and 5xx, at most twice after the first attempt, and honor `Retry-After`; never retry a call whose provider lacks duplicate detection or an idempotency key. Exhausted retries become a typed failure on the action, never an unhandled exception.
- **Execution-time capability, scope, and ownership check.** `actions/executor.py` refuses a call when the adapter does not declare the action's required capability, when that capability is absent from the granted scopes, when `Connection.status` is not `active`, or when the action owner differs from `Connection.userId` — even when the Shadow Runtime requests it. The check runs again after the token load, immediately before the adapter call. The refusal is a typed outcome that names the unsupported capability, missing scope, or unusable grant, returned without a provider call.
- **Secret and PII hygiene.** Redact `Authorization` headers, authorization codes, OAuth state, tokens, and message bodies from logs, traces, and monitoring payloads; log connection id, provider, action id, correlation id, outcome, and latency. Error payloads carry a typed code, a correlation id, and only the fields the contract declares — never a raw provider body, address, subject, or token.

## Checks

| Purpose | Command |
|---|---|
| Install | `uv sync --all-packages` |
| Dev | `uv run uvicorn app.main:app --reload --app-dir services/connectors` |
| Build | `uv run python -m compileall services/connectors` |
| Test | `uv run pytest services/connectors` |
| Lint | `uv run ruff check services/connectors` |

## Definition of Done

- All unit tests in this directory pass.
- Checks run cleanly with no unresolved stubs or TODOs.

## Report

- Report the issue number, the files changed, and the commands run with their results.
