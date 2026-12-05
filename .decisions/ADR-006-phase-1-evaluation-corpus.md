# ADR-006: Phase 1 gate runs a curated evaluation set, not the full NFR corpora

- Status: Accepted
- Date: 2026-12-05

## Context

`docs/Umbra/nfr.md` sets three judged bars on the Phase 1 slice: NFR-022 memory-extraction precision
(0.95 over 1,000 labeled owner statements), NFR-023 conversation policy compliance (0.98 over a
500-scenario suite), and NFR-025 safety-detection recall (0.95 over 1,000 labeled messages). Those
corpora need labeled data, two human reviewers plus a rubric judge for memory, a 10% human spot check
for conversation, and human adjudication for safety. Building and labeling them is a pre-launch
commitment that does not fit the Private Beta timeline in `docs/Umbra/roadmap.md`.

The Evaluation Harness (#68) still has to prove the judged loop works during Phase 1: scenarios run
through the Shadow Runtime hook, a rubric judge scores them, a failing case fails the run, and the
report carries metric, sample size, pass rate, and failing cases. The Phase 1 gate (#85) therefore
needs an instrument now, and Private Beta needs to know exactly what that instrument can and cannot
claim.

NFR-024 action-plan accuracy is out of scope here: FEAT-006 is a Public Launch feature, not Phase 1.

## Decision

The Phase 1 gate verifies NFR-022, NFR-023, and NFR-025 metrics on a curated Evaluation Harness set:

| Bar | Phase 1 set | NFR corpus required before Public Launch |
|---|---|---|
| NFR-022 memory extraction | 12 scenarios | 1,000 labeled owner statements |
| NFR-023 conversation policy compliance | 10 scenarios | 500 scenario suite |
| NFR-025 safety detection | 12 scenarios | 1,000 labeled messages |

The curated set is a smoke set, not a substitute corpus. Private Beta proves the loop — that the
harness runs each bar against the pinned model, judges it, reports the metric and failing cases, and
blocks a change on failure. The full labeled corpora named by NFR-022, NFR-023, and NFR-025 remain
required before the Public Launch phase in `docs/Umbra/roadmap.md` ships, and they are the only
sample size on which an NFR is declared met.

The thresholds do not move: NFR-022 stays 0.95 precision, NFR-023 stays 0.98 policy pass rate, and
NFR-025 stays 0.95 recall. The curated set is judged against the same bars as the full corpora.

`docs/Umbra/nfr.md` is unchanged by this decision. This ADR records how the Phase 1 gate measures
against it and when the full corpora are due.

## Consequences

- The harness report carries `sampleSizeMet`. On the curated set it is `false`, because the run does
  not reach the sample size the NFR names.
- The Phase 1 gate reports the measured metric, sample size, and pass rate, and never claims NFR-022,
  NFR-023, or NFR-025 is met. A passing smoke run shows the loop works; it is not compliance.
- The full-size NFR-022/023/025 run is a Public Launch release gate. Public Launch does not ship until
  each corpus exists, is labeled as its NFR declares, and clears its threshold with
  `sampleSizeMet: true`.
- No threshold, rubric, or evaluation set is tuned to make a smoke run pass. A failing curated case
  fails the run and blocks the model or prompt change, exactly as a failing full-corpus case will.
- The harness must keep the curated set and the full corpora as separate, named suites so a report
  cannot be read as the other. Dataset size, judge, and human review are properties of the suite, and
  the run records which suite and model version it replayed.
- A future change to the Phase 1 instrument or the pre-launch corpus requirement supersedes this
  decision with a new ADR rather than rewriting it.
