# Umbra — build guide

This repository is built from its specification by whichever coding agent is working in it. The rules
live with the code: this file coordinates the build, and the nearest `AGENTS.md` in a folder governs
work in that folder.

## Source of truth

`docs/Umbra/` is the canonical product specification. It is owned by the product owner and maintained
in the private `vanguard-op/umbra-docs` repository, mounted here as the `docs/` submodule. A build task
reads it as the authority and never edits it.

A build task never edits the specification. A gap in it becomes a `doc-gap` issue, not an assumption
and not a silent change.

### Specification modifications & subagent isolation

The specification is modified only in these situations:
1. **Unsettled requirement (`doc-gap`):** An implementation or verification task discovers an unhandled
   edge case, missing data field, ambiguous behavior, or conflicting requirement. The worker pauses, logs
   the `doc-gap` issue, and halts implementation on that path.
2. **User-directed change:** The user requests a scope adjustment, new feature addition, or requirement revision.
3. **Architectural or platform shift:** Structural, scaling, or environmental changes require updating
   the architecture, data, or quality document the specification map names.

**Mandatory subagent isolation:** Spec modifications must **never** run inside an active coding or
debugging session. Mixing compiler logs, code diffs, and stack traces into specification writing
contaminates the product requirements. The coordinator dispatches a dedicated, isolated subagent
targeting `docs/` with a clean context window. That subagent loads `docs/AGENTS.md`, aligns with the
user, updates the specification under `docs/Umbra/`, and commits the changes in the docs repository.
The implementation session resumes only after the specification is committed, reading the updated
documents as its single source of truth. The submodule pointer bump in this repository is a separate
PR.

## Specification Map

**Specification:** `docs/Umbra/`
**Docs root:** `docs`
**Product:** Umbra
**Authoring:** `authoring-bprd`
**Anchors:** `FEAT-###`, `NFR-###`, `EVT-###`, `R-###`, `Flow #`, `Screen #`, schema entity names

| Purpose | Document | Read it for |
|---|---|---|
| scope | `docs/Umbra/overview.md` | product, market, audience, scope, assumptions, success metrics |
| users | `docs/Umbra/user-personas.md` | owner and recipient personas, stakeholder role, anti-personas |
| design | `docs/Umbra/branding.md` | brand identity, design character, tokens, typography, accessibility, asset style |
| behavior | `docs/Umbra/features.md` | feature inventory, priorities, dependencies |
| behavior | `docs/Umbra/features/` | per-feature stories, acceptance criteria, model behavior, edge cases |
| flow | `docs/Umbra/user-flow.md` | six journeys, alternate paths, global flows |
| screens | `docs/Umbra/screens.md` | screen inventory, routes, navigation map, shared assets |
| screens | `docs/Umbra/screens/` | per-screen components, states, visual focus, entry and exit points |
| roadmap | `docs/Umbra/roadmap.md` | three delivery phases, timeline, delivered features |
| architecture | `docs/Umbra/architecture.md` | components, data stores, integrations, deployment, cross-cutting rules |
| data | `docs/Umbra/schema.md` | entities, relationships, JSON Schemas, personal-data markers |
| interfaces | `docs/Umbra/architecture.md` | client-server boundary, component responsibilities, external integrations |
| quality | `docs/Umbra/nfr.md` | performance, availability, security, model quality, privacy, accessibility |
| analytics | `docs/Umbra/analytics.md` | event taxonomy, funnels, monitoring, governance |
| operations | `docs/Umbra/operations.md` | support, admin roles, moderation, incidents, runbooks |
| release | `docs/Umbra/release.md` | environments, rollout, feature flags, rollback, go-live |
| risks | `docs/Umbra/risk-log.md` | market, technical, operational, legal, financial risks |
| assets | `docs/Umbra/branding.md` | mark, iconography, illustration direction |
| assets | `docs/Umbra/screens.md` | screen-declared shared asset |

## Where truth lives

| Question | Source | How to read it |
|---|---|---|
| What to build | the `## Specification Map` | the document its purpose row names |
| Current phase | Lowest open `phase` issue | `gh issue list --label phase --state open` |
| Task scope | Issue body | `gh issue view <n>` |
| Ready work | Blocked-by links | `gh issue list --state open`, then `gh issue view <n> --json blockedBy` |
| Task status | Issue state | `gh issue view <n> --json state` |
| In flight | Pull requests | `gh pr list --state open` |
| Why a choice | `.decisions/` | `ls .decisions/`, `git log -- .decisions/` |
| Interfaces | `.contracts/` | the `C-###` file and its index row |
| Asset paths | `.assets/ASSETS.md` | the family section and its slot table |
| Area rules | nearest `AGENTS.md` | `git ls-files '*AGENTS.md'` |
| Done | this file | Definition of Done and Verification |

State that changes per task or phase lives in GitHub. Decisions that outlive a task live in this
repository. Never copy live state into a file.

## Stack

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
| Contracts | OpenAPI 3.1 | Redocly lint |
| Tests | Flutter test, Vitest, pytest; browser boot verification through the browse MCP | Vitest 5.1.2 |
| CI/CD | GitHub Actions | |
| Infrastructure | Terraform + Docker Compose for local services | |

Changing a stack choice is a decision: record it in `.decisions/` and update this table.

## Repository structure

```
docs/                         private umbra-docs submodule; read-only from code tasks
.contracts/                   C-### interface contracts and entity schemas
.assets/                      asset ledger and asset manual
apps/
  mobile/                     Flutter owner and recipient client for iOS and Android
  web/                        Next.js owner web client and one-off recipient consent
  admin/                      Next.js Trust and Safety console
packages/
  design/                     design tokens and theme generated from branding.md
  core/                       shared TypeScript config, telemetry, and generated contract re-exports
services/
  api/                        FastAPI gateway and domain modules
  model-gateway/              FastAPI pinned-model generation, classification, and embeddings
  evaluation-harness/         Python judged bars and release gates for model and prompt changes
  shadow-runtime/             Python ADK runtime, prompts, tool schemas, model versioning
  connectors/                 OAuth grants, token vault, Google and Microsoft adapters
  workers/                    safety, notification, digest, analytics, and deletion jobs
infra/                        Terraform, environments, CI/CD, and secrets
tests/                        cross-area integration tests and verification support
```

## Area rules

Area rules live in the nearest `AGENTS.md`: any coding agent working in the area loads them.
Read the nearest `AGENTS.md` at or above the issue's `Own` paths. List them with
`git ls-files '*AGENTS.md'` or `find . -name AGENTS.md`.

## Work classes

Every task is exactly one class:

- `implement` — writes product code, assets, and configuration under the issue's `Own` paths.
- `verify` — writes test files and test configuration only, under the phase gate.
- `spec` — writes only under `docs/Umbra/`, governed by `docs/AGENTS.md`. Always executed in an isolated subagent.
- `asset` — writes asset paths only, governed by `.assets/AGENTS.md` and `.assets/ASSETS.md`.

## Build workflow

1. **Read the specification.** Resolve the `## Specification Map` and read the documents it names at
   plan level: scope, users, behavior, design, roadmap, architecture, data, interfaces, quality,
   risks, and any other purpose the map declares. The docs are the authority; recall is not.
2. **Adopt the roadmap.** Take the phases of `docs/Umbra/roadmap.md`, in their order, as the build
   order. Do not re-sequence or re-group them. If the map names no roadmap or it is silent on order,
   raise a doc gap.
3. **Phase 0: Foundation.** Before any roadmap feature phase is implemented, Phase 0 (Foundation) must
   be drafted, executed, and verified. Foundation sets up:
   - `package.json`, `pnpm-workspace.yaml`, and `pnpm-lock.yaml` for the web, admin, and shared TypeScript packages;
   - `pyproject.toml` and `uv.lock` for the Python workspace;
   - `apps/mobile/pubspec.yaml` and `pubspec.lock` for the Flutter client;
   - `docker-compose.yml` for local PostgreSQL, Redis, and object storage;
   - Verified Git and GitHub infrastructure (remote repository configured, `phase` label created, `gh` CLI operational with sub-issues and blocked-by dependencies, and default branch protection enabled);
   - Verified commands (build, test, boot, lint in scripts or Makefile);
   - CI/CD workflow (`.github/workflows/ci.yml`) ensuring clean build and test runs;
   - Base test harness and verification boot check;
   - The theme and design tokens generated from `docs/Umbra/branding.md`: every colour family and shade
     in both modes, the type scale per device class, spacing and sizing, radii, shadows, and component
     tokens, emitted for Flutter and for Tailwind; a token audit proves no screen inlines a value;
   - Base telemetry client and event dispatcher from `docs/Umbra/analytics.md`;
   - Operational and data baseline from `docs/Umbra/operations.md` and `docs/Umbra/schema.md`: health
     check endpoint, structured logging, and the base database connection and migration harness;
   - Foundational assets defined in `.assets/ASSETS.md`, including the brand mark and favicon.

   Roadmap feature phases (Phase 1..N) are strictly blocked by Phase 0.
4. **Confirm frozen contracts.** Verify that every `.contracts/` file a task cites is `frozen` before
   feature tasks dispatch. Any interface modification requires an approved `change-request` issue.
5. **Draft the dispatch plan.** One phase issue for Phase 0 (Foundation) and one phase issue per roadmap
   phase from the phase template, each parented with child task issues from the task template.
   - **Declare the Phase Specification Slice:** In each phase issue, record the complete slice the
     phase delivers, using the purposes the specification map declares: behavior, design, screens,
     data, interfaces, analytics, quality, and any other purpose the phase covers. Cite the anchors the
     map defines; cite `C-###` when contracts exist.
   - **Decompose features across declared areas for parallel dispatch:** Slice features by area and
     frozen contract (`C-###`) so workers execute concurrently:
     - *Client and presentation:* tasks in `apps/` and `packages/design/` map to the screen and design
       documents the map names, and to theme tokens, wired to frozen contracts.
     - *Services and data:* tasks in `services/` map to contract files, the data document, and the
       quality document the map names.
     - *Model and intelligence:* tasks in `services/shadow-runtime/` map to model behaviors, prompt
       definitions, and the evaluation bars in `docs/Umbra/nfr.md`.
     - *Unused surfaces:* decompose only across surfaces the specification explicitly defines.
   Every task carries `Depends on` — the issue numbers that must close first, or `none`. Tasks in
   different areas bound to a frozen contract run concurrently. Present the tree — phases, tasks,
   edges — and create nothing yet.
6. **Create the plan on agreement.** After the user agrees, create the `phase` label if it is missing
   (`gh label create phase`), then the phase issues in order with `gh issue create --label phase`, then
   each task with `gh issue create --parent <phase>`, then every dependency with
   `gh issue edit <n> --add-blocked-by <dep>`. Change the draft when the user asks.
7. **Ask about dispatch.** With the issues in GitHub, ask once whether to dispatch subagents or work
   them in this session. Follow Dispatch below.
8. **Gate each phase.** The gate is a `verify` task, parented to the phase and blocked by every other
   task in it. When those tasks are closed, verify the deliverable against the phase's full
   Specification Slice (contracts, acceptance criteria, screen completeness, schema migrations,
   telemetry events, and NFR budgets) and the full regression suite. Close the phase issue only when
   the gate passes.

## Dispatch

The user decides who does the work. Once the plan exists, ask once whether to dispatch subagents or
work the issues in this session. Either answer is valid, the answer holds for the plan, and the user
can stop it at any point.

- **Draft, approve, then create.** The phase issues, the task issues, and their dependencies are a
  draft. Create them only after the user agrees, and change the draft when they ask.
- **The graph is the schedule.** A task is ready when it is in the lowest open phase and every issue
  blocking it is closed. Tasks with no edge between them may run at the same time and in any order.
  The parent phase groups its tasks; it does not order them.
- **A frozen contract is a precondition.** An issue whose `C-###` is not `frozen` is not ready, even
  with its blockers closed.
- **Subagent dispatch prompt.** When dispatching a subagent for a task, the subagent prompt is strictly
  the issue identifier:
  ```
  Issue: #<number>
  ```
  Never restate the issue description, acceptance criteria, or boundaries in the dispatch prompt. The
  subagent runs `gh issue view <number>` to read the task contract (`Class`, `Own`, `Depends on`,
  `Contract`, `Specification`, `Criteria`).
- **Task execution.** A worker focuses on its assigned issue, reads the nearest `AGENTS.md` at or above
  its `Own` paths and the documents it names, stays within its owned paths, and reports back upon
  completion.
- **Tasks are leaves.** Only a phase issue has sub-issues. Never nest a task under a task.
- **A phase issue is never dispatched.** It groups its tasks and parents the gate.
- **The coordinating session works too.** When the user keeps the work here, do it under the same
  dependency rule.
- **Spec task isolation.** When dispatching a `spec` task or resolving a `doc-gap`, always run it in an
  isolated subagent targeting `docs/`. Never execute spec tasks in an active implementation session.
- **The phase gate.** Verify the phase with a clean test and boot sweep against the criteria before
  closing the phase issue.

## In-flight feedback and defect triage

When the user points out a defect, missing behavior, or desired change in conversation — whether during
an active phase or after earlier tasks have closed — never jump directly into editing code. Impromptu
edits bypass verification, violate path boundaries, and create fragmented issue churn.

Follow this triage protocol:

1. **Inspect and trace first.** Before proposing a fix or opening an issue, inspect the relevant
   codebase, test suites, and specification. Identify the true root cause and trace all affected
   surfaces (client UI states, service endpoints, data models, contracts when present).
2. **Conduct a diagnostic interview.** Ask targeted, clarifying questions to establish complete intent:
   - Determine whether the feedback reflects an implementation bug against the existing specification
     or an intentional shift in product requirements.
   - Clarify edge-case behavior and inquire whether adjacent screens, commands, or workflows should
     follow the same pattern.
3. **Consolidate and propose the scope.** Synthesize the findings into a clear diagnosis. Present a
   single, comprehensive plan to the user rather than opening fragmented, symptom-by-symptom issues.
4. **Contract-first execution:**
   - For defects or implementation gaps against existing requirements: draft a `Class: fix` task
     parented to the active phase issue, establish exact `Own` boundaries, confirm with the user, create
     the issue, and dispatch.
   - For requirement shifts or new features: dispatch an isolated subagent under `docs/AGENTS.md` to
     update the specification under `docs/Umbra/` first, commit it separately, and then draft the
     implementation task(s).
   - For a boundary change: file a `change-request` issue for the `C-###` and update its contract file
     before the application code.
   - For a data model change: update `docs/Umbra/schema.md` through a `spec` task under
     `docs/AGENTS.md` first. Regenerate `.contracts/schemas/`; then update any contract that selects the
     changed property.

## Task contract

Every task is an issue from `.github/ISSUE_TEMPLATE/task.md`, parented to its phase issue, with:

- `Class` — implement, fix, refactor, verify, spec, asset, or chore.
- `Own` — the paths the task may write; everything outside `Own` is read-only. The nearest `AGENTS.md` at or above `Own` governs the work.
- `Depends on` — the issue numbers that must close first, or `none`. The issue's blocked-by links
  mirror this line; when they disagree, the issue body is the record and the coordinator fixes the
  links.
- `Contract` — the `C-###` it implements, or `none`.
- `Specification` — the purposes and anchors the specification map defines for this task: behavior,
  design, screens, data, interfaces, analytics, quality, or another declared purpose.
- `Criteria` — where the acceptance criteria live in the documents the map names. A screen task's
  `Criteria` names the screen's declared focus, its declared states, and the design direction the map
  names.

A task closes when its PR merges and the issue closes. There is no route file and no separate
delivery board.

## Contracts

`.contracts/` holds one file per interface, `C-###-<slug>.<ext>`, with one index row in
`.contracts/README.md`. The file format is the profile for its surface, and only the surfaces this
product ships exist. `.contracts/AGENTS.md` carries the profile table and the conformance command for
each.

A contract is a specification, not code: it states shape, transport, status codes, and guarantees, and
contains no behavior. Generated clients, stubs, types, and mocks are derived output that lives in the
consuming area. Entity properties come from `docs/Umbra/schema.md`; a contract never redefines one.

`frozen` means both sides agree; `implemented` means it shipped and conforms; `frozen-revision-N`
means it changed after freezing. A change after `frozen` is a `change-request` issue and a PR that
updates both sides. Never deviate silently.

## Assets

`.assets/ASSETS.md` is the ledger: one section per asset family. The section carries the prompt block —
source, prompt, and variants — followed by the family's slot table (`Slot | File | Status`).
`.assets/AGENTS.md` is the asset area's manual and names the prompt skill. The user is the sole
authority on what exists and where; agents read the ledger and never invent a missing asset. Asset work
writes only the asset paths its issue owns.

## Definition of Done

A task is done when:

- its unit tests pass;
- it conforms to the frozen contract;
- only its owned paths changed;
- all states and specifications assigned to the task are fully implemented;
- when the task renders a visual interface, every declared screen and state was rendered and viewed
  at each declared device class, and the screen's declared focus owns the first view;
- when the task changes model-backed behavior, the relevant judged bar in `docs/Umbra/nfr.md` passes;
- no placeholder, stub, or `TODO` remains;
- the build and boot still work;
- user-facing copy reads as human-written.

A phase is done when its gate task passes and the phase issue closes.

## Verification

A phase is verified after all its tasks are done.

Inputs: the phase's tasks, `.contracts/`, the acceptance criteria those issues name, the parent phase's
Specification Slice, the quality bar in `docs/Umbra/nfr.md`, the nearest `AGENTS.md` for each area the
phase touched, and the commands in this file.

1. Build the deliverable the way it ships and boot it. A green suite is not proof it runs; the build
   and the boot are. On failure, report the log.
2. Run the full suite, not the slice.
3. Write the integration and acceptance tests the criteria require; verify end-to-end behavior and
   appearance through the browse MCP boot check. Unit tests belong to the implementers; do not
   duplicate them.
4. Verify behavior against the criteria and contracts.
5. Verify screen completeness: confirm that all declared screen states (empty, loading, error,
   submitting, success) are implemented and functional rather than stubbed.
6. Verify appearance: render every declared screen and state at every declared device class. Judge each
   against the screen's declared focus, the UI area's composition and craft rules, and the design
   direction the map names. Report what reads wrong — hierarchy, spacing, type, colour, depth, overflow,
   or a missing state treatment — with the screen and state.
7. Verify telemetry: confirm that declared events fire with schema-valid payloads during user flows.
8. Verify quantitative NFRs from `docs/Umbra/nfr.md`: test password hashing standards, session TTLs,
   rate limits, and latency budgets.
9. Run the golden set for model-backed behavior against the pinned model, compute the metric, and
   compare it to the quality anchor the map defines. Report the metric, sample size, pass rate, and
   failing cases.
10. Treat placeholders, stubs, `TODO`s, and "just for now" shortcuts as Definition-of-Done failures.
11. Report each failure with file/line and expected vs actual. Never fix it.

Write only test files and test configuration; feature code is read-only. Never tune a threshold or
the evaluation set to make a run pass. Never disable the build check to reach a green gate. If a
requirement has no acceptance criterion, report a doc gap; do not invent the test. Behaviour is
verified by tests; appearance is verified by the rendered screen. Judge appearance against the stated
criteria, not taste.

## Git and GitHub

- `main` is protected. Work on a short-lived branch and open a PR.
- Branch naming: `<class>/<issue-number>-<slug>` where `<class>` matches the task class (`implement`, `fix`, `refactor`, `verify`, `spec`, `asset`, `chore`), `<issue-number>` is the GitHub issue number without `#`, and `<slug>` is a short kebab-case description or spec anchor (e.g. `implement/12-feat-001-auth`, `fix/45-session-ttl`, `verify/60-phase-0-gate`).
- Conventional Commits. Commits link the spec and the issue: cite the anchor the map defines (for
  example `FEAT-###`), and `Fixes #<n>`.
- Commit only the paths the issue owns. Never `git add -A`.
- A PR carries the issue number, the `C-###` it conforms to, and the checks run.
- A phase issue closes only after its gate task passes.
- Sub-issues and dependencies need GitHub CLI 2.94.0 or newer: `--parent`, `--add-sub-issue`, and
  `--blocked-by`.
- The `docs/` submodule is the private `vanguard-op/umbra-docs` repository. Specification changes commit
  there; the pointer bump in this repository is a separate PR.

## Decisions

`.decisions/ADR-###-<slug>.md`, one decision per file, append-only. A decision records the choice,
the reason, and the consequences. Supersede a decision with a new file; never rewrite an accepted
one.

## Commands

| Purpose | Command | Runner |
|---|---|---|
| Install JavaScript dependencies | `pnpm install` | pnpm |
| Install Python dependencies | `uv sync --all-packages` | uv |
| Install Flutter dependencies | `flutter pub get` in `apps/mobile` | Flutter |
| Start local data services | `docker compose up -d` | Docker Compose |
| Dev web and admin | `pnpm dev` | pnpm |
| Dev API | `uv run uvicorn app.main:app --reload --app-dir services/api` | uv |
| Dev mobile | `flutter run` in `apps/mobile` | Flutter |
| Build web and admin | `pnpm build` | pnpm |
| Build mobile | `flutter build apk --release` or `flutter build ipa` | Flutter |
| Test JavaScript | `pnpm test` | Vitest |
| Test Python | `uv run pytest` | pytest |
| Test Flutter | `flutter test` | Flutter |
| Boot verification | Boot the stack with the rows above, then drive each client through the browse MCP (`navigate`, `snapshot`, `screenshot`) | browse MCP |
| Lint JavaScript | `pnpm lint` | TypeScript (`tsc --noEmit`) + design-token audit |
| Lint Python | `uv run ruff check .` | Ruff |
| Lint Flutter | `flutter analyze` | Flutter |
| Lint contracts | `npx --yes @redocly/cli lint .contracts/api/openapi.yaml` | Redocly |
| Build design tokens | `pnpm --filter @umbra/design build` | pnpm |

A root `Makefile` wraps these commands for local use; `make help` lists the targets. The table above
remains normative.

Phase 0 wires these commands into the root manifests and CI. Until then, a missing script is a
foundation task, not an invitation to improvise a different command.

## Boundaries

- Never write under `docs/` from an implementation task.
- Never invent a requirement. A missing answer is a doc gap.
- Never log or commit secrets, tokens, or unmasked identity.
- Never tune a test, threshold, or evaluation set to make a run pass.
- Never add a markdown document where inline documentation is enough.
- In durable code comments and tests, cite the anchors the specification map defines, or `C-###` when
  contracts exist. Commits and PRs link the spec and the GitHub issue.
