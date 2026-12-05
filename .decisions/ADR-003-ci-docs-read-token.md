# ADR-003: CI reads the private specification with a scoped read-only token

- Status: Accepted
- Date: 2026-12-05

## Context

The JavaScript CI job builds the design tokens, and that build parses `docs/Umbra/branding.md`. The
`docs/` directory is the private `vanguard-op/umbra-docs` submodule. The `GITHUB_TOKEN` that Actions
issues is scoped to the repository running the workflow and cannot read another private repository.

The Phase 0 CI task (#11) carried the criterion "the default-branch run requires no secrets". A clean
checkout of this repository cannot fetch the private submodule without a credential, so that criterion
conflicts with the documented requirement that CI build the design tokens from the specification. The
Phase 0 gate (#16) reported the conflict.

## Decision

CI reads the specification with `DOCS_READ_TOKEN`, a GitHub fine-grained personal access token that is:

- read-only, granted `Contents: read` on `vanguard-op/umbra-docs` and no other repository or scope;
- stored as the `DOCS_READ_TOKEN` Actions secret, never in the repository, a log, or a build artifact;
- exposed only to the JavaScript job step that checks out the `docs` submodule. No other job and no
  other step receives it.

The CI task criterion is amended to: **the default-branch run requires no secrets other than
`DOCS_READ_TOKEN`, the read-only specification read token.**

## Consequences

- A default-branch run succeeds on a clean runner without any other credential.
- The token is rotated on the same schedule as every other managed credential (`NFR-017`) and is
  revoked immediately if the specification repository becomes public or the submodule is removed.
- A pull request from a fork does not receive repository secrets, so its JavaScript job cannot check out
  the specification and fails at the submodule step. A maintainer run or a same-repository branch is
  required for that job until a different mechanism is decided.
- The token is a read capability, not an identity: it grants no write access and cannot be used to
  modify the specification.
