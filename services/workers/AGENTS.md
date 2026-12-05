# services/workers

This file is authoritative for work in this directory and its subdirectories. Root
`AGENTS.md` is the coordinator's manual: read it for repository-wide workflow, dispatch,
and verification gates.

## Scope

`services/workers/` and its subdirectories: the asynchronous workers that classify and hold messages,
deliver push and email, build digests, ingest analytics events, and run retention and deletion. The
issue's `Own` paths are binding; everything outside `Own` is read-only.

Read before changing a job: `docs/Umbra/architecture.md` for the asynchronous data flow and the Safety,
Notification, and Analytics responsibilities; `docs/Umbra/analytics.md` for the event taxonomy and
governance; `docs/Umbra/schema.md` for the entities a job reads and writes; `docs/Umbra/nfr.md` for the
data lifecycle and quality bars; `docs/Umbra/operations.md` for runbooks and escalation;
`docs/Umbra/features/FEAT-006.md`, `FEAT-011.md`, and `FEAT-012.md` for the retry, hold, and digest
behavior these jobs carry.

## Structure

```
services/workers/
  pyproject.toml          manifest: dependencies, Ruff and pytest configuration
  src/workers/
    __main__.py           process entrypoint
    config.py             typed settings from the environment
    consumer.py           the queue loop shared by every topic
    envelope.py           inbound job model
    dispatch.py           topic to handler registry
    retry.py              error classification, backoff, dead-letter publish
    idempotency.py        effect-key guard
    db.py                 async engine and transaction scope
    logging.py            structured logging and the redaction filter
    metrics.py            job counters, queue depth, dead-letter depth
    jobs/
      safety.py           classification, holds, release, crisis resources, case open
      notifications.py    push, email, digest build and send
      analytics.py        event validation, pseudonymisation, warehouse write
      deletion.py         retention sweep and subject deletion across stores
    templates/            notification copy by channel and digest section
  tests/
    conftest.py           fake queue, rolled-back session, stubbed providers
    jobs/                 one test module per job module
```

- `src/workers/__main__.py` is the only process entrypoint. It reads `WORKER_QUEUES` (a comma-separated
  topic list), starts one consumer loop per topic against the Redis queue, and drains in-flight jobs
  before exiting on `SIGTERM` or `SIGINT`. It holds no job logic.
- `consumer.py` owns claim, dispatch, acknowledge, and the nack path for every topic. A topic's job
  logic never lives here; adding a branch for one topic is the signal it belongs in `jobs/`.
- `envelope.py` defines the inbound job (`job_id`, `topic`, `attempt`, `correlation_id`, `occurred_at`,
  `payload`) as a Pydantic model. An envelope that fails validation is dead-lettered whole; a handler
  never reads a partially parsed job. A payload that crosses a service boundary conforms to the
  `C-###` contract that declares it.
- `dispatch.py` maps each topic to one handler function and validates at startup that every configured
  topic has an entry. A topic without a handler fails boot rather than dropping jobs.
- `config.py` holds typed settings: queue names, retry bound, backoff base, batch size, concurrency,
  provider endpoints, retention windows, and delivery limits. A job module reads these fields; it never
  carries a literal period, threshold, channel, or template string.
- `retry.py` defines `RetryableJobError` and `TerminalJobError`, computes backoff, and publishes to the
  dead-letter topic. Handlers classify by raising one of the two; an uncaught exception is terminal.
- `idempotency.py` claims an effect key in Redis and reads back the stored result for a duplicate. It is
  the only place duplicate suppression is decided; a handler calls it and never re-implements a check.
- `db.py` exposes the async SQLAlchemy engine and a `session_scope()` context manager that commits or
  rolls back. Workers run no DDL; a job that needs a column or an index reports it to the data area that
  owns the Alembic migrations.
- `logging.py` builds the JSON logger and applies the redaction filter before serialization. `metrics.py`
  emits the counters and gauges an operator acts on: jobs started and failed, queue depth, dead-letter
  depth, and job duration.
- `jobs/<domain>.py` holds one handler per job kind, taking an envelope and returning nothing. A new job
  is a handler in the domain module, a dispatch entry, a topic in `config.py`, and a test under
  `tests/jobs/`.
- `templates/` holds one file of copy per notification channel and digest section. A handler resolves a
  template by key and fills it; it never assembles a sentence from fragments.
- `tests/conftest.py` supplies a fake queue, a database session rolled back after each test, a fake
  Redis, and stubbed provider doubles for APNs, FCM, email, the model gateway, and the object store.
  Tests run offline and never call a live provider.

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

- **One effect per job, claimed before it runs.** A consumer acknowledges an envelope only after the
  handler's transaction commits. Before the first write, the handler claims its effect key in Redis with
  `SET NX` and an expiry; a duplicate claim returns the stored result and acknowledges the job. The row
  the handler writes carries the same key under a unique constraint, so a lost claim still cannot write
  twice. A redelivered job produces no second message, action, notification, or deletion.
- **Intent, effect, outcome.** When a job persists state and calls a provider, it commits an intent row
  carrying the effect key, performs the call, then commits the outcome. A crash between the steps leaves
  the intent row, and the resume path re-drives the call with the same key. No handler reports success
  for an effect it did not observe, and no row records a delivery or deletion that did not happen.
- **Bounded retries, then dead-letter.** A handler raises `RetryableJobError` for a timeout, a rate
  limit, or a 5xx from APNs, FCM, email, the model gateway, or PostgreSQL; it raises
  `TerminalJobError` for a schema violation, an unknown topic, revoked consent, or a 4xx.
  `retry.py` applies exponential backoff with jitter up to the configured bound, then publishes the
  envelope and its redacted error to the dead-letter topic. No handler retries forever or discards a
  failed job.
- **Safety fails closed.** A safety handler that cannot reach the classifier, times out, or receives an
  unparseable label leaves the message held and the thread paused, records the transient reason, and
  raises `RetryableJobError`. No path returns an allow decision from a missing or malformed
  classification, and no code path treats "no result" as "not risky".
- **Validate events before the warehouse.** An analytics handler validates each event against the event
  schema in `.contracts/schemas/`, including the common properties, before writing it. A failing event is
  dead-lettered with its validation reasons and never reaches the warehouse. `user_id` is taken from the
  pseudonymous identifier on the event; it is never derived from an email, a display name, or message
  content.
- **Redact at the boundary.** `logging.py` strips message bodies, memory content, display names, email
  addresses, access tokens, and provider credentials before a line, metric, or event leaves the process.
  Emit the correlation id, job id, topic, attempt, entity ids, and status. Each redacted field has a test
  that fails if it appears in serialized output.
- **Delivery reads preference, never inlines copy.** A notification handler reads the channel, quiet
  hours, and digest hour from the owner's stored `NotificationPreference`, and the copy from
  `templates/` by template key. It builds a complete digest before dispatching it, and a failed build
  sends nothing rather than a partial one.
- **Deletion is exhaustive and resumable.** A deletion handler clears or anonymizes the subject in every
  store the data lifecycle names, commits a per-store checkpoint, and resumes from the checkpoint on
  retry. It reports complete only when every checkpoint is done, and a partial run never closes the
  request.

## Checks

| Purpose | Command |
|---|---|
| Install dependencies | `uv sync --all-packages` |
| Run a consumer locally | `uv run python -m workers` |
| Compile | `uv run python -m compileall services/workers` |
| Test | `uv run pytest services/workers` |
| Lint | `uv run ruff check services/workers` |

## Definition of Done

- All unit tests in this directory pass.
- Checks run cleanly with no unresolved stubs or TODOs.

## Report

- Report the issue number, the files changed, and the commands run with their results.
