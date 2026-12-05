# services/model-gateway

This file is authoritative for work in this directory and its subdirectories. Root
`AGENTS.md` is the coordinator's manual: read it for repository-wide workflow, dispatch,
and verification gates.

## Scope

`services/model-gateway/` and every path under it: the FastAPI service that abstracts Foundation
Model Providers, routes each capability to a pinned model, and enforces cost and rate limits. The
issue's `Own` paths are binding; everything outside `Own` is read-only.

## Specification

Read the document this table names before changing behavior in the area it covers. Do not restate a
value from these documents in code, comments, or this file; consume it.

| Question | Document |
|---|---|
| Component responsibility, provider boundary, failure fallback | `docs/Umbra/architecture.md` — Model Gateway |
| Generation, classification, and embedding operation shape, including the caller-composed input items | the frozen `.contracts/api/C-004-model-gateway-capability.yaml` |
| Cost ceilings, latency budgets, model-quality bars | `docs/Umbra/nfr.md` NFR-005 to NFR-007, NFR-022 to NFR-025 |
| Model version pin, model-change gate, provider outage fallback | `docs/Umbra/architecture.md` — model behavior and upgrade rules |
| Provider credentials and secret handling | `docs/Umbra/nfr.md`, `docs/Umbra/operations.md` |
| Degradation and escalation behavior | `docs/Umbra/operations.md` |

## Structure

```
services/model-gateway/
  pyproject.toml               package metadata, dependencies, pytest and Ruff settings
  src/model_gateway/
    __init__.py                package identity and version
    app.py                     FastAPI app: health endpoint and operational middleware
    __main__.py                process entrypoint; starts the ASGI server
```

`app.py` carries the application surface. Generation, classification, and embedding operations land
there or in modules the implementation adds beneath `src/model_gateway/`; provider adapters,
configuration, usage accounting, and typed failures stay behind this package's boundary.

Dependencies point one way: the HTTP surface calls capability modules, which call provider adapters.
An adapter is the only place a provider SDK is imported. No module reaches into a domain service or
domain store, and no module resolves a reference into content: the caller composes every input item
before the call, and the gateway only transports those items to the pinned provider.

This area holds no domain records, prompt text, feature logic, or stored owner content. A capability
is resolved from the model configuration store; the service never invents a version, threshold, or
provider default. A provider outage returns the typed failure C-004 declares so the calling feature
applies its stated fallback.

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

- **Conform to C-004.** Every operation, field, status, and typed failure mirrors the frozen contract;
  declare a response model on every route and return a typed schema, never a bare `dict`. A route
  whose contract is not frozen is not ready — report it and stop.
- **Pin and account for every capability.** Each capability has one configuration entry carrying its
  provider, model version, and generation settings. Every response carries `modelVersion`; every call
  records input tokens, output tokens, cost, latency, and capability. A missing or retired pin is a
  typed configuration failure, never a provider default.
- **Keep provider credentials and owner content out of every observability path.** API keys come from
  the secret store and never a default. Logs and telemetry carry identifiers, capability, model
  version, token counts, cost, latency, and typed codes — never prompt text, message content, owner
  identity, or a provider's raw error body.
- **Retries are bounded and typed.** A retryable provider failure retries within the configured bound
  and backoff; an exhausted or terminal failure returns the contract's typed failure. A caller never
  sees a stack trace or provider text.
- **No prompt text and no feature logic.** Instructions live with the Shadow Runtime; the gateway
  transforms the request it is given and never decides what a capability should say.

## Checks

| Purpose | Command |
|---|---|
| Install dependencies | `uv sync --all-packages` |
| Build | `uv run python -m compileall services/model-gateway` |
| Dev server | `uv run python -m model_gateway` |
| Health check | `curl --fail http://127.0.0.1:8080/health` |
| Test | `uv run pytest services/model-gateway` |
| Lint | `uv run ruff check services/model-gateway` |

## Definition of Done

- All unit tests in this directory pass.
- The build and the health check succeed.
- Changes conform to the frozen `C-004`.
- Checks run cleanly with no unresolved stubs or TODOs.

## Report

- Report the issue number, the files changed, and the commands run with their results.
