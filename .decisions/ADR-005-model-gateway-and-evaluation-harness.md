# ADR-005: Model Gateway and Evaluation Harness have their own workspace services

- Status: Accepted
- Date: 2026-12-05

## Context

`docs/Umbra/architecture.md` declares the Model Gateway and the Evaluation Harness as containers, but
the repository had no workspace member, package, or process for either. Generation, classification,
and embedding calls would otherwise be embedded in `services/api` or `services/shadow-runtime`, and
the judged bars in `docs/Umbra/nfr.md` NFR-022 to NFR-025 would have no home independent of the
request path.

The phase plan settles both homes as `services/model-gateway/` and `services/evaluation-harness/`
under this decision. Their internal boundaries are C-004 (Model Gateway capability) and the Shadow
Runtime evaluation hook the harness runner calls; neither boundary exists yet, so this ADR records the
homes and the boundaries the later implementation tasks must honour.

## Decision

The two containers are separate uv workspace members.

**Model Gateway — `services/model-gateway/`, package `model_gateway`, FastAPI.**

- Responsibility: abstract Foundation Model Providers, route each capability to a pinned model, and
  enforce cost and rate limits.
- Provides: one generation, classification, and embedding interface; token accounting; retries;
  `modelVersion` on every response.
- Consumes: the foundation model providers and the model configuration store.
- Boundary: C-004, the internal HTTP/JSON capability contract consumed by the Shadow Runtime, Safety
  Service, and Memory Service. The gateway holds no prompt text, feature logic, domain record, or
  owner content.

**Evaluation Harness — `services/evaluation-harness/`, package `evaluation_harness`, Python CLI.**

- Responsibility: run the judged bars for memory, conversation, action planning, and safety before a
  model or prompt change ships.
- Provides: scenario suites, rubric judging, regression reports, and release gates.
- Consumes: pinned model versions, the scenario datasets, and recorded outputs without owner data.
- Boundary: the harness runner. It invokes `shadow_runtime.evaluation.run_scenario(...)`, which returns
  structured output and version stamps and reads no expected labels, and it replays the pinned models
  through the Model Gateway. Datasets, rubrics, judged thresholds, and pass/fail reports stay in the
  harness.

They are not part of `services/api` because that service owns domain records, authentication, the
request lifecycle, and the owner-facing contract; a provider adapter, credential, retry policy, cost
ledger, or model pin does not belong in a request-handling domain module. They are not part of
`services/shadow-runtime` because the runtime composes a turn from memory and policy and must call a
stable generation interface rather than a provider SDK, while the harness is an offline release gate
that needs pinned datasets, long runs, and isolation from the serving process. Keeping the gateway and
the harness separate lets the gateway scale and rotate credentials behind the runtime's typed client,
and lets the harness replay the exact gateway configuration the runtime uses.

Deployment follows the architecture's two regional deployments. The Model Gateway runs as a FastAPI
service in each production region, scaled horizontally behind the internal network and bounded by the
model provider rate limit. The Evaluation Harness is not a serving process; it runs as a controlled
job in development, staging, and the release pipeline, and it never receives owner data.

This decision establishes the homes, manifests, importable packages, and minimal entrypoints only.
C-004 is frozen before the Model Gateway implementation task starts, and the harness adds no provider
call, prompt, or dataset here.

## Consequences

- The root `pyproject.toml` workspace lists both members, and `uv sync --all-packages` installs both.
- The Model Gateway entrypoint serves its health check; the Evaluation Harness entrypoint prints its
  CLI help. These are the declared scaffold, not placeholder endpoints.
- The Model Gateway implementation task is blocked by the C-004 contract task; the harness's suite,
  judging, and dataset work arrives with its own tasks.
- Provider SDKs, API keys, prompt text, feature behavior, and owner content are absent from both
  scaffolds.
- A future change to either home, boundary, or deployment model supersedes this decision with a new
  ADR rather than rewriting it.
