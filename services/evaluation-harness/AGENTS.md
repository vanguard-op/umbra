# services/evaluation-harness

This file is authoritative for work in this directory and its subdirectories. Root
`AGENTS.md` is the coordinator's manual: read it for repository-wide workflow, dispatch,
and verification gates.

## Scope

`services/evaluation-harness/` and every path under it: the offline CLI that runs scenario suites,
rubric judging, regression reports, and release gates for model and prompt changes. The issue's `Own`
paths are binding; everything outside `Own` is read-only.

## Specification

Read the document this table names before changing behavior in the area it covers. Do not restate a
value from these documents in code, comments, or this file; consume it.

| Question | Document |
|---|---|
| Component responsibility, inputs, and release gate | `docs/Umbra/architecture.md` — Evaluation Harness |
| Judged behavior, metric, sample size, and pass threshold | `docs/Umbra/nfr.md` NFR-022 to NFR-025 |
| Model pin, model-change gate, and upgrade rules | `docs/Umbra/architecture.md` — model behavior and upgrade rules |
| Scenario behavior under judgement | `docs/Umbra/features/` for the `FEAT-###` a suite covers |
| Recorded outputs and the runtime evaluation hook | `services/shadow-runtime/AGENTS.md` |
| Model capability interface | the frozen `C-004` in `.contracts/api/` |
| Run cadence, ownership, and escalation | `docs/Umbra/nfr.md`, `docs/Umbra/operations.md` |

## Structure

```
services/evaluation-harness/
  pyproject.toml               package metadata, dependencies, pytest and Ruff settings
  datasets/                    one synthetic JSONL dataset per suite
  src/evaluation_harness/
    __init__.py                package identity and version
    cli.py                     argument parser, help, and version
    __main__.py                process entrypoint; exits with the CLI result
    opencode_bridge.py         evaluation-only OpenAI-compatible bridge onto OpenCode
    profile.py                 local OpenCode run: bridge, gateway, safety route, suites
```

`cli.py` owns argument parsing. Scenario suites, dataset loading, judging, and reporting land in
modules beneath `src/evaluation_harness/`; datasets and thresholds stay outside the runtime package.

`opencode_bridge.py` and `profile.py` are evaluation-only. The bridge forwards the Model Gateway's
OpenAI-compatible calls to the local OpenCode server and reads the local OpenCode auth at run time;
it never runs on the product path and never logs a credential. The profile starts the bridge, the
Model Gateway with its generation and classification capabilities pinned to the same model version,
and the C-005 safety-check route, then runs the three suites. `uv run python -m evaluation_harness
opencode` runs it; the model pin and the run report name `opencode-go/deepseek-v4.1-flash`.

The harness runner is the boundary. It calls `shadow_runtime.evaluation.run_scenario(...)` for
structured output and version stamps, and replays pinned models through the Model Gateway. It reads no
expected labels from the runtime, and it never imports runtime internals beyond that hook. Datasets,
rubrics, thresholds, and pass/fail reports live in this area.

The harness never receives owner data. Suites use synthetic or approved test accounts, and recorded
outputs are checked for owner content before a run. A model or prompt change ships only when the
judged bars pass; a failed bar blocks the change and leaves the last passing configuration live.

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

- **Never tune a threshold or the evaluation set to make a run pass.** The bar, sample size, and
  metric come from `docs/Umbra/nfr.md`; a suite that cannot meet it reports a failure.
- **Report the metric, sample size, pass rate, and failing cases.** A gate that hides a failing case
  is not a gate. Failing cases carry scenario identifiers and expected versus actual output.
- **Pin the configuration under test.** A run records the model version per capability, the prompt and
  tool-schema versions, and the gateway configuration it replayed, so a result is reproducible.
- **Keep owner content out.** A dataset entry that contains real owner data is rejected before the run;
  recorded outputs are checked and redacted where a suite needs a message-shaped input.
- **Judge against the stated bar, not taste.** A rubric judge scores the criteria the specification
  names; a human spot check covers the sample the quality bar declares.
- **No provider calls, prompts, or datasets in the scaffold.** They arrive with the harness
  implementation tasks. The declared entrypoint is help and version only.

## Checks

| Purpose | Command |
|---|---|
| Install dependencies | `uv sync --all-packages` |
| Build | `uv run python -m compileall services/evaluation-harness` |
| CLI help | `uv run python -m evaluation_harness --help` |
| Test | `uv run pytest services/evaluation-harness` |
| Lint | `uv run ruff check services/evaluation-harness` |

## Definition of Done

- All unit tests in this directory pass.
- The build and the CLI help succeed.
- A run records the metric, sample size, pass rate, and failing cases, and compares them to the
  quality bar `docs/Umbra/nfr.md` declares.
- Checks run cleanly with no unresolved stubs or TODOs.

## Report

- Report the issue number, the files changed, and the commands run with their results.
