# services/api

This file is authoritative for work in this directory and its subdirectories. Root
`AGENTS.md` is the coordinator's manual: read it for repository-wide workflow, dispatch,
and verification gates.

## Scope

`services/api/` and every path under it: the FastAPI gateway, the identity, friend graph, policy,
conversation, action, audit, and notification modules, the persistence and migration harness, and this
area's tests. The issue's `Own` paths are binding; everything outside `Own` is read-only.

## Specification

Read the document this table names before changing behavior in the module it covers. Do not restate a
value from these documents in code, comments, or this file; consume it.

| Question | Document |
|---|---|
| What a feature does, its acceptance criteria and fallback | `docs/Umbra/features/FEAT-###.md`, as cited by the issue's `Specification` |
| Entity, property, enum, and personal-data marker | `docs/Umbra/schema.md`; generated schemas live in `.contracts/schemas/` |
| Component boundary, data flow, cross-cutting rule | `docs/Umbra/architecture.md` |
| Route, status code, header, payload shape | the frozen `C-###` in `.contracts/` |
| Latency, security control, retention, residency | `docs/Umbra/nfr.md` |
| Event name and payload property | `docs/Umbra/analytics.md` |
| Degradation and escalation behavior | `docs/Umbra/operations.md` |

## Structure

`app/` is one FastAPI application with one public entry point. A module owns its tables, its HTTP
surface, and its rules; nothing outside it queries its tables.

```
services/api/
  pyproject.toml               dependencies and tool configuration
  alembic/                     sequential migrations, one revision per schema change
  app/
    main.py                    app factory, lifespan, middleware order, router mounting
    settings.py                Pydantic Settings; secrets come from the environment, never a default
    errors.py                  typed failure model and exception handlers; correlation id on every error
    telemetry/                 structured logger and emitter for the event taxonomy
    persistence/               async engine, session factory, unit of work, declarative base
    gateway/                   auth, rate limits, correlation ids, request validation, routing
    identity/                  accounts, passkeys, sessions, age attestation, roles
    friends/                   friendships, consent scope, groups, blocks
    policy/                    deterministic rule resolution
    conversations/             threads, participants, messages, delivery, disclosure, takeover
    actions/                   proposals, approvals, idempotent execution, connector calls
    audit/                     append-only audit writes and queries
    notifications/             preferences, dispatch, digest hand-off
  tests/
    conftest.py                async client, transactional session, fake Redis, fake connector, fake model gateway
    identity/                  route and service tests for app/identity, and one folder per other module
    integration/               flows that cross module boundaries
```

Each module folder under `app/` holds `router.py` (HTTP surface bound to its `C-###`), `schemas.py` (Pydantic
request and response models), `service.py` (domain logic and transaction boundary), `repository.py`
(async SQLAlchemy queries, the only place the module's tables are read or written), and `models.py` (ORM
mapping of the entities the module owns). A new endpoint, table, or rule lands in the module that owns
the resource; a new top-level module needs its own issue.

Dependencies point one way: `router.py` → `service.py` → `repository.py` → `models.py`. A module calls
another module's `service.py`, never its repository, models, or SQL. `policy` and `audit` may be called
by any domain module and import none of them. `gateway/` mounts routers and holds no domain rules.

Calls to `services/connectors` and `services/shadow-runtime` go through the client defined by their
contract; this package does not import their code or reach their stores.

`alembic/` is the source of truth for the deployed schema: generate a revision, hand-check the diff,
never edit a merged one, and keep one test asserting the migrated schema matches the ORM metadata. The
OpenAPI 3.1 document is generated from the route models and is the artifact `spectral lint` checks;
never hand-write it.

Tests run without a network: `tests/conftest.py` fakes the connector, model gateway, push, and email
boundaries, and a test that needs live credentials is a defect.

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

**Contract conformance is the entry condition.** Every route, payload, header, and status code mirrors
the frozen `C-###` it implements; a route whose contract is not `frozen` is not ready — report it and
stop. Declare `response_model=` on every route and return a typed schema, never a bare `dict`. Name
models for the domain (`CreateThreadRequest`, `ApprovalDecision`), never after a tracking ID, and cite
the `C-###` and `FEAT-###` anchor in the module docstring. A shape the contract does not state is a
`doc-gap`, not a local choice.

**Validate at the boundary before domain logic.** Every path, query, header, and body value enters
`service.py` as a validated Pydantic model with unknown fields rejected; a handler that reads
`Request` or `dict` for business data is a defect. Limit body size, content type, and pagination at
`gateway/` so oversized or malformed input never reaches the database. Treat message bodies, memory
content, action plans, and thread content as untrusted at every read: parse them into their declared
schema before use, and never interpolate them into SQL, prompts, filenames, or outbound headers. A
shadow message that arrives without a disclosure label is rejected, never defaulted.

**Keep secrets and personal data out of every observability path.** Log records carry an allowlist —
correlation id, route, method, status, latency, actor id, module — and never a message body, memory
content, report detail, approval note, access or refresh token, `tokenRef` value, or unmasked email or
display name. Error responses use the typed envelope in `errors.py`: no stack trace, SQL fragment,
provider text, or rule text the contract does not expose. Analytics payloads carry only the properties
the event taxonomy names. Connector tokens are held by `services/connectors`; this area stores and
passes the vault reference only.

**One unit of work per request, and idempotency on every retryable write.** The service layer opens,
commits, and rolls back the `AsyncSession`; a router never commits. Every write reachable by a client
retry or an offline replay — message send, action propose, approve, execute, payment, connection
change — requires an idempotency key derived from the inputs the contract names, recorded in Redis with
the response fingerprint before the side effect, and replayed as the first stored result. A unique
constraint on the action table backs the application check so a duplicate execution fails in the
database. An external provider call happens only after its local decision row is persisted, so a crash
between the call and the commit resolves by replaying the recorded key, never by charging twice.

**Authorization and feature gates are enforced here, never by the client.** `gateway/` resolves the
principal once per request from the session store, applies the session lifetime `docs/Umbra/nfr.md`
sets, and rejects an unverified or expired session before routing. Every owner-scoped query filters by
the principal's `userId` in SQL; fetching a row and checking ownership in Python is a defect. Role
checks live in a route dependency (`require_role("trust_safety")`), admin routes require the
second-factor claim, and no payload field grants access. Rate limits are counted in Redis per
principal and route; a throttled request returns the typed throttled error and never reaches the
service. Feature flags are read server-side per request; a disabled flag returns the contract's
unavailable response and blocks the side effect. The principal's region selects the store, and a
request never reads or writes another region's messages, memories, or reports.

**A policy decision precedes every executable action.** No connector call, payment, message delivery,
or delegated state change runs before a persisted decision for that exact action plan; the executor
re-reads the decision and rejects a plan whose hash differs from the one decided. Keep the resolver a
pure function of rule set, scope, action category, spend, and an injected `now` — no I/O, no model
call, no ambient clock read — with resolution order and the default policy taken from `FEAT-005`. When
the rule store cannot answer, return `ask`, surface the degraded state, and never default to allow. The
returned reason is the matched rule and reaches the owner; the blocked path never reveals rule text to
the recipient.

**Audit writes are append-only and synchronous for privileged actions.** `audit/service.py` exposes
the only write path; no other module inserts an audit row. Staff suspension, warning, safety-hold
clear, data export, and break-glass grant write their audit entry inside the privileged transaction,
and a failed audit write fails and rolls back the action. Every executed delegated action writes its
entry in the same unit of work as the status change. Rows are insert-only: no `UPDATE`, no `DELETE`, no
`session.merge`, no cascade delete from a parent entity — retention belongs to `services/workers`. An
entry without actor, role at time of action, action, target, or a non-empty reason is rejected before
commit.

## Checks

| Purpose | Command |
|---|---|
| Install dependencies | `uv sync --all-packages` |
| Dev server | `uv run uvicorn app.main:app --reload --app-dir services/api` |
| Build | `uv run python -m compileall services/api` |
| Test | `uv run pytest services/api` |
| Lint | `uv run ruff check services/api` |

## Definition of Done

- All unit tests in this directory pass.
- Checks run cleanly with no unresolved stubs or TODOs.

## Report

- Report the issue number, the files changed, and the commands run with their results.
