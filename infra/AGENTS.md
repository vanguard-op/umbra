# infra

This file is authoritative for work in this directory and its subdirectories. Root
`AGENTS.md` is the coordinator's manual: read it for repository-wide workflow, dispatch,
and verification gates.

## Scope

`infra/` and every subdirectory below it: environments, reusable modules, networking, data
stores, secrets, CI/CD, and deployment configuration. The area also owns `docker-compose.yml`
at the repository root and `.github/workflows/` when an issue's `Own` names them. Application
code under `apps/`, `packages/`, `services/`, and `tests/` is read-only here; this area deploys
that code and never embeds product behavior. The issue's `Own` paths are binding; everything
outside `Own` is read-only.

## Structure

```text
infra/
  versions.tf    Terraform and provider pins for the whole area
  modules/       one directory per component: main.tf, variables.tf, outputs.tf, versions.tf
  envs/
    dev/         root module: feature work and local integration
    staging/     root module: release candidate validation and load tests
    prod-us/     root module: first production region
    prod-eu/     root module: second production region
  global/        shared identity, remote state backend, and account-level resources
docker-compose.yml   local PostgreSQL 16 + pgvector, Redis 7, and S3-compatible store
.github/workflows/   CI: format, validate, plan, promotion
```

- Every directory under `envs/` is a root module with `main.tf`, `providers.tf`,
  `variables.tf`, `outputs.tf`, `versions.tf`, and a `.tfvars` file named after the directory.
  It composes `modules/` and declares directly only the resources no module owns.
- Create a module when a component is used by more than one environment. Give every variable
  a description and a type; a specification value such as region, size, or retention is set in
  the environment's `.tfvars`, never in the module. A module declares no provider block; the
  calling environment configures the provider and passes its alias.
- `global/` holds the remote state backend, identity, and account-level resources. It declares
  no regional data store and no resource scoped to one environment.
- Environment directories map one-to-one to the environments `docs/Umbra/architecture.md`
  declares. Adding or removing one is a specification change, not a new directory.
- Do not add a Terraform root outside `envs/` and `global/`; an apply from a scratch directory
  produces state the next apply cannot see.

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

- **State is remote and locked.** Every root module reads and writes state in the remote
  backend `global/` provisions, with locking enabled. Run `plan` and `apply` only through that
  backend; never `-state`, a local backend, or a state file committed to Git. Never commit
  `.terraform/`, a plan file, or a Terraform crash log.
- **Plan before apply, and read the plan.** Print and read the full plan for the target
  environment before applying. Stop and report any destroy or replacement of a stateful
  resource — data store, vector index, audit store, object store bucket, encryption key, or the
  state backend — unless the issue's `Criteria` names that replacement. A second `plan`
  immediately after an `apply` must be empty.
- **Production changes only through a PR.** Changes under `envs/prod-us/` and `envs/prod-eu/`
  reach the cloud only from a merged PR whose CI applied the reviewed plan. Never apply from a
  workstation against a production directory, and never change a production resource in the
  cloud console. A console change is drift: reproduce it in configuration, or report it.
- **Version pins live in the manifest.** Pin the Terraform CLI constraint and every provider
  source and version in `infra/versions.tf`, and commit the dependency lock file. A module
  repeats the provider constraints it needs in its own `versions.tf`. Never widen a pin or add
  a provider to make a run pass; report the conflict.
- **One input per environment.** Each environment takes every setting from variables set in
  its own `.tfvars`; a module hardcodes no region, size, name, or retention. No module reads
  another environment's state or data source. List every variable the local stack and CI need
  in `.env.example` with a descriptive placeholder, and keep that file the only committed
  environment file.
- **Secrets are referenced, never written.** Read each secret from the managed secret store at
  apply time and pass it as a sensitive variable; write none into a `.tf` file, `.tfvars` file,
  `docker-compose.yml`, workflow YAML, or output. Mark a value `sensitive = true` where the
  provider supports it, and never emit a secret through an output or a log line.
- **Regions are isolated; residency is enforced in configuration.** `envs/prod-us/` and
  `envs/prod-eu/` share no stateful resource: each owns its relational store, vector index,
  audit store, object store, bucket policy, and encryption key, and neither replicates to the
  other. Every resource takes the environment's provider alias, so a resource with no explicit
  region inherits that alias and never a default provider. Backups, snapshots, logs, and
  exports are created in the environment's region. Reject configuration that would carry a
  message body or owner record across the boundary; the only cross-region path carries
  identifiers.
- **Least privilege for every identity.** Grant each service identity the actions its own data
  stores and integrations require. An IAM statement with a wildcard action or a wildcard
  resource needs a comment naming the API it covers and the reason the narrower statement
  fails; otherwise narrow it.
- **Backups match the stated recovery objectives.** Enable automated backup with
  point-in-time recovery on every production data store, set the retention the data document
  states for that store, and confirm the restore path after changing either. Run the restore
  drill on the cadence `docs/Umbra/operations.md` names.
- **Every change carries its rollback.** A deployment change names what reverts it: a previous
  image tag or digest, a down-migration, or a flag default that disables the behavior. Add a
  feature flag with the default and kill switch `docs/Umbra/release.md` declares before the
  change it gates ships. A migration with no tested down path is a one-way door and needs the
  sign-off the release document names.
- **This area deploys; it does not implement.** Change images, environment variables, network
  rules, secret plumbing, and pipeline steps. A deployment failure traced to application code
  goes back to the owning area as an issue. Never embed prompt text, model version selection,
  feature copy, or business rules here; pass them as configuration the consuming service reads.
- **Local services mirror the provisioned majors.** `docker-compose.yml` runs the same
  PostgreSQL with pgvector, Redis, and S3-compatible store majors the environments provision,
  with named volumes, health checks, and a fixed port set. Add no service the environments do
  not run, and keep the file valid without a real credential.
- **CI fails fast and gates promotion.** `.github/workflows/` runs format, then validate, then
  plan for every pull request that touches `infra/`, and stops at the first failure. Promotion
  between environments runs only the gate `docs/Umbra/release.md` declares. A production
  credential exists only in that environment's protected deployment job, never in a job a pull
  request runs.
- **Monitoring is provisioned with the resource.** Declare alarms, dashboards, and log sinks
  here, using the availability and latency targets `docs/Umbra/nfr.md` states. An alert created
  in the console is drift: add it to configuration or report it.
- **Provider and backend are decisions, not edits.** The cloud provider, remote state backend,
  and secret store are recorded in `.decisions/` before the first provider block is written. A
  task needing a different provider, backend, or region model is a decision and a
  specification change, not a local configuration edit.
- **The store is infrastructure; its tables are not.** Provision the instance, extension,
  roles, network access, and backup policy. Table, index, and constraint DDL belongs to the
  owning service's migrations under `services/`; never create an application table here, and
  never name an entity from the data document in Terraform.

## Checks

| Purpose | Command | Run from |
|---|---|---|
| Format and lint | `terraform fmt -check -recursive` | `infra/` |
| Validate and test | `terraform validate` | `infra/` and every root module the task changed |
| Local services config | `docker compose config` | repository root |

Run `terraform init -backend=false` once in a root module before validating it; it resolves
providers without reading remote state or touching the backend.

## Definition of Done

- All unit tests in this directory pass.
- Checks run cleanly with no unresolved stubs or TODOs.

## Report

- Report the issue number, the files changed, and the commands run with their results.
