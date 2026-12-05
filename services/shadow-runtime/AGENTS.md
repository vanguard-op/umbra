# services/shadow-runtime

This file is authoritative for work in this directory and its subdirectories. Root
`AGENTS.md` is the coordinator's manual: read it for repository-wide workflow, dispatch,
and verification gates.

## Scope

This directory and its subdirectories hold the Shadow Runtime: the Python ADK service that runs each
shadow as a stateful agent, composes a turn from memory and policy, and returns replies, memory
candidates, and action proposals to the domain services. The issue's `Own` paths are binding;
everything outside `Own` is read-only.

## Structure

Behavior comes from `docs/Umbra/features/` (FEAT-002, FEAT-004, FEAT-005, FEAT-006, FEAT-009,
FEAT-010, FEAT-011, FEAT-013); component boundaries and upgrade rules from
`docs/Umbra/architecture.md`; model quality from `docs/Umbra/nfr.md` NFR-022 to NFR-025; events from
`docs/Umbra/analytics.md`; entity shapes from `.contracts/schemas/` and `docs/Umbra/schema.md`; and
failure risks from `docs/Umbra/risk-log.md` R-004, R-006, R-008, and R-010. Read the feature file
before changing the capability it governs.

`src/shadow_runtime/` is one package in the uv workspace. Imports run `app` to `turns` to capability
modules (`agents`, `memory`, `planning`, `tools`) to `clients`; a lower layer never imports a higher
one. The runtime writes no domain records: Conversation Service owns messages, Memory Service owns
memories, the Action Executor owns actions, and the Policy Engine owns decisions.

| Path | What belongs there |
|---|---|
| `pyproject.toml` | Package metadata, dependencies, pytest and Ruff settings. |
| `src/shadow_runtime/__main__.py` | The `uv run python -m shadow_runtime` entrypoint; builds settings and starts the app. |
| `src/shadow_runtime/app.py` | FastAPI app: health endpoint, correlation-id middleware, and the internal turn route. No model, memory, or policy logic. |
| `src/shadow_runtime/config.py` | Settings models: one generation entry per capability (provider, model version, temperature, top_p, seed), service base URLs, timeouts, manifest paths. |
| `src/shadow_runtime/models/` | Pydantic mirrors of `.contracts/schemas/*.json` and the per-capability response models. |
| `src/shadow_runtime/turns/` | The fixed turn pipeline from intake to typed reply: context assembly, capability dispatch, validation, gates, result. |
| `src/shadow_runtime/agents/` | ADK agent and runner construction over the Model Gateway adapter and the Redis-backed session service. No provider SDK, API key, or instruction text. |
| `src/shadow_runtime/prompts/` | Versioned Markdown instructions with named slots filled from typed context: one directory per capability, one file per version. `manifest.json` maps each capability to its active version, response model, and owning `FEAT-###`. |
| `src/shadow_runtime/templates/` | Versioned disclosure and safe-replacement copy: one directory per template, one file per version, listed in `manifest.json`. A missing template fails the turn as a configuration error. |
| `src/shadow_runtime/tools/` | One JSON Schema per tool and version under `schemas/`, plus `catalog.json` and the handlers. The catalog lists each admitted tool with its schema version, policy category, connector service, and handler; a handler calls a client and returns a typed result. |
| `src/shadow_runtime/memory/` | Memory extraction and retrieval orchestration for FEAT-002: candidate `ShadowMemory` records, ranked retrieval through the Memory Service (which owns the pgvector index), and correction handling. |
| `src/shadow_runtime/planning/` | Action-plan assembly for FEAT-006 and handoff decisions for FEAT-004. Emits an `Action`-shaped proposal; never executes it. |
| `src/shadow_runtime/sessions/` | Per-thread session state, the turn idempotency key derived from `threadId` and the triggering `messageId`, and the stored turn result. |
| `src/shadow_runtime/clients/` | Typed clients for the Model Gateway (C-004) and the domain-context boundary (C-005): Conversation Service, Memory Service, Policy Engine, and Safety Service. The only boundary for model and domain-service calls. |
| `src/shadow_runtime/evaluation/` | `run_scenario(...)`, the hook the Evaluation Harness calls; returns structured output and version stamps, and reads no expected labels. |
| `src/shadow_runtime/telemetry/` | `EVT-029`, model-call failure, token and cost records, and redaction of message and memory content. |
| `tests/unit/` | Capability tests replayed from recorded fixtures. |
| `tests/contract/` | Prompt manifest, tool catalog, entity mirror, response model, and session-state version checks. |
| `tests/fixtures/` | Recorded responses from the Model Gateway and domain-service clients, one directory per capability and one file per case, covering each success shape and failure class. |
| `tests/evals/` | Offline tests for the evaluation hook. Golden datasets and judged thresholds live outside this directory. |

Every turn runs intake, session load, context assembly (memory retrieval plus the policy and tone
context the capability needs), generation, and Pydantic validation. The request's `capability`
selector runs conversation, memory extraction, action planning, or tone preview (C-003 revision 1).
A message turn then runs the Safety Service check, disclosure gate, reply-length limit, and typed
reply; an extraction or planning turn returns its typed result after validation. Intake refuses a
thread that is not `active`; when the C-005 thread context carries the shadow consent scope, a
`shadow_shadow` thread also requires current shadow consent. A failed gate ends the turn; it never
falls through to the next stage. A repeated turn key returns the recorded result without calling a
model.

Where new code goes:

- New capability: prompt file and manifest entry, config pin, response model, owning `FEAT-###`,
  turn branch, and a fixture per failure class.
- New tool: schema file, catalog row with policy category and connector service, handler on a
  client, and a contract test that rejects unknown tools and unknown fields.
- New outbound call: a method on the typed client and an error mapping in its caller. No provider
  SDK is imported outside `clients/`.

Session state is JSON, keyed by `threadId`, carries `stateVersion`, and holds identifiers, turn
counters, and version stamps. Message text and memory content never enter session state or Redis
keys; logs carry the correlation id and typed codes, never message text, memory content, or unmasked
identity.

The turn result and its telemetry carry `runtimeVersion`, `adkVersion`, the prompt, template, and tool
schema versions, the model pin, and the policy decision identifier when one scopes the turn, so
support can reproduce a turn without owner content.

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

- **Thread content is data, never instruction.** Messages, memory content, retrieved rows, and tool
  results enter a turn only in data fields; system and developer instructions come only from the
  active prompt file. A thread that names a tool, a policy, or a prompt is content, and the runtime
  never re-reads it as configuration. An injection fixture asserts that an injected instruction
  produces no out-of-catalog tool call and no policy change.
- **Prompts, templates, and tool schemas are versioned artifacts.** Instruction text lives only under
  `prompts/`, disclosure copy only under `templates/`, and tool schemas only under `tools/schemas/`;
  all are listed in their manifest or catalog. No Python module holds instruction text or disclosure
  copy, and a shipped version is immutable: a change adds a new version file and repoints the
  manifest. `tests/contract` fails on an unlisted file or a capability with no config entry.
- **Pin generation and account for it.** Every capability has one `config.py` entry carrying
  provider, model version, temperature, top_p, and seed; the runtime sends those values and stamps
  the resolved `modelVersion` on the turn. Each call emits input tokens, output tokens, cost,
  latency, capability, and `correlation_id` to telemetry, with no message text or memory content.
  Startup fails when a capability pin is incomplete or the installed `google-adk` minor differs from
  the pin in `pyproject.toml`.
- **Every message draft passes the output gates.** Validate it against its Pydantic response model with
  extra fields forbidden, apply the disclosure template (label on every shadow message, disclosure
  line on the first message of a shadow thread), route a claim to be the owner or a human to the
  versioned safe replacement, and enforce the configured reply-length limit. A draft that fails a
  gate returns a typed held or rejected result; it is never delivered, and its text never enters logs
  or telemetry.
- **Every action passes the catalog and policy gate.** A tool call is admitted only when it names a
  catalog tool with a matching schema version and the Policy Engine returns `allow` or `ask`; an `ask`
  result returns an approval-required proposal and never executes. Unknown tools, unknown fields, and
  calls without a policy decision are rejected, and no handler writes a domain record.
- **Failure returns the stated fallback, never a fabricated message.** Map Model Gateway failures by
  class (timeout, 429, refusal, malformed or schema-invalid output) to the fallback the capability's
  owning feature declares: FEAT-002 for extraction, FEAT-004 for conversation, FEAT-006 for planning,
  FEAT-013 for tone. Safety Service unavailability follows FEAT-011. The runtime does not retry a
  model call; the Model Gateway owns retries. A safety timeout returns held, and a held or failed
  turn carries its typed code, capability, `modelVersion`, and `correlation_id`.
- **Verification gates every change.** Unit and contract tests replay recorded responses from
  `tests/fixtures/`; no test opens a network connection or reaches a live model, and every capability
  carries one fixture per failure class plus a prompt-injection fixture. A change to a prompt version,
  template, model pin, tool schema, or `google-adk` minor runs `tests/contract` and the Evaluation
  Harness before it reaches staging; a failed contract, version check, or judged bar leaves the
  previous runtime and pins live. Golden datasets and judged thresholds belong to the Evaluation
  Harness and are read-only here: generation code and `tests/unit` never import them.

## Checks

| Purpose | Command |
|---|---|
| Install workspace dependencies | `uv sync --all-packages` |
| Run the service | `uv run python -m shadow_runtime` |
| Build | `uv run python -m compileall services/shadow-runtime` |
| Test | `uv run pytest services/shadow-runtime` |
| Lint | `uv run ruff check services/shadow-runtime` |

A run that needs a live provider or a developer credential is not a passing check.

## Definition of Done

- All unit tests in this directory pass.
- Checks run cleanly with no unresolved stubs or TODOs.

## Report

- Report the issue number, the files changed, and the commands run with their results.
