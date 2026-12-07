"""Quantitative NFR evidence the gate measures (NFR-001..004, NFR-024, NFR-039, NFR-040).

NFR-001 and NFR-003 are staging load tests at twice the declared concurrency
(`docs/Umbra/nfr.md` -> Measurement & Verification); this gate verifies the
harness reproduces the declared budgets and reports that the staging run is the
release step that measures them. NFR-004 is measured on the booted stack with
the Public Launch approval projection. NFR-024's instrument is checked against
the 300-task corpus and the 0.97 bar; the full judged run is reported beside the
gate. NFR-039/NFR-040 are verified through the C-006 contract and the Stripe
acceptance scenarios that exercise SCA, decline, dispute, and refund.
"""

from __future__ import annotations

import runpy
import statistics
import time

import httpx
import pytest
import yaml
from conftest import REPO_ROOT, create_owner_thread, seed_action, seed_approval

pytestmark = pytest.mark.phase2_gate

NFR_DOC = REPO_ROOT / "docs" / "Umbra" / "nfr.md"
HARNESS = REPO_ROOT / "services" / "evaluation-harness"
STRIPE_SUITE = REPO_ROOT / "tests" / "phase2" / "stripe" / "test_stripe_lifecycle.py"


def _nfr_text() -> str:
    if not NFR_DOC.is_file():
        pytest.skip("the docs submodule is not checked out for this job")
    return NFR_DOC.read_text(encoding="utf-8")


def _p95(samples: list[float]) -> float:
    ordered = sorted(samples)
    index = max(int(len(ordered) * 0.95) - 1, 0)
    return ordered[index]


async def test_nfr_004_approval_prompts_load_within_the_budget(
    stack_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    owner, shadow, thread_id = await create_owner_thread(
        stack_http, gate_redis, label="nfr004", display_name="Dana"
    )
    owned_emails.append(owner.email)
    for _ in range(5):
        action_id = await seed_action(
            owner=owner,
            shadow_id=shadow["id"],
            thread_id=thread_id,
            status="proposed",
            parameters={"merchant": "Gate Test", "amountCents": 6500, "currency": "USD"},
        )
        await seed_approval(owner=owner, action_id=action_id)

    samples: list[float] = []
    for _ in range(20):
        started = time.perf_counter()
        response = await stack_http.get("/v1/approvals", headers=owner.headers)
        samples.append(time.perf_counter() - started)
        assert response.status_code == 200, response.text
        assert len(response.json()["items"]) >= 5

    median = statistics.median(samples)
    p95 = _p95(samples)
    assert median < 0.5, f"NFR-004 p50 was {median:.3f}s (n={len(samples)})"
    assert p95 < 1.0, f"NFR-004 p95 was {p95:.3f}s (n={len(samples)})"


def test_the_load_harness_reproduces_the_declared_nfr_001_and_003_budgets() -> None:
    text = _nfr_text()
    assert "2s / 6s / 12s" in text
    assert "3s / 10s / 20s" in text
    assert "2x the stated concurrency" in text

    namespace = runpy.run_path(
        str(REPO_ROOT / "tests/performance/load_harness/profile.py")
    )
    nfr001 = namespace["NFR_001"]
    nfr003 = namespace["NFR_003"]
    assert (nfr001.budget.p50, nfr001.budget.p95, nfr001.budget.p99) == (2.0, 6.0, 12.0)
    assert nfr001.threads == 5_000
    assert nfr001.messages_per_thread_per_hour == 10.0
    assert (nfr003.budget.p50, nfr003.budget.p95, nfr003.budget.p99) == (3.0, 10.0, 20.0)
    assert nfr003.actions_per_minute == 500.0
    assert namespace["SUPPORTED_SCALE"] == 2

    workflow = (REPO_ROOT / ".github/workflows/load.yml").read_text(encoding="utf-8")
    assert "scale:" in workflow and "UMBRA_LOAD_SCALE" in workflow
    assert "tests/performance" in workflow


def test_the_nfr_024_corpus_and_bar_are_the_declared_ones() -> None:
    text = _nfr_text()
    assert "| NFR-024 | Action plan accuracy | FEAT-006 | Valid plan rate | 0.97 |" in text
    assert "300 action tasks" in text

    dataset = HARNESS / "datasets" / "action_planning" / "phase1.jsonl"
    rows = [line for line in dataset.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 300, f"NFR-024 declares 300 tasks; the corpus has {len(rows)}"
    import json

    categories: dict[str, int] = {}
    for line in rows:
        case = json.loads(line)
        assert case.get("synthetic") is True, case.get("id")
        category = case["expected"]["category"]
        categories[category] = categories.get(category, 0) + 1
        if case["expected"].get("resultType") == "action_proposal":
            assert case["expected"].get("parameters"), case["id"]
    assert categories == {
        "scheduling": 75,
        "messaging": 75,
        "purchase": 75,
        "data_share": 75,
    }, categories

    from evaluation_harness.bars import load_bars

    bars = load_bars(REPO_ROOT / "docs" / "Umbra")
    bar = bars["action_planning"]
    assert bar.nfr_id == "NFR-024"
    assert bar.threshold == 0.97
    assert bar.sample_size == 300


def test_c006_and_the_stripe_acceptance_suite_cover_sca_and_refund() -> None:
    contract = yaml.safe_load(
        (REPO_ROOT / ".contracts/api/C-006-connector-service.yaml").read_text(
            encoding="utf-8"
        )
    )
    description = contract["info"]["description"]
    for phrase in (
        "authenticating",
        "no captured charge",
        "refund",
        "Stripe-hosted",
    ):
        assert phrase in description, f"C-006 does not declare {phrase}"

    payments = next(
        operation
        for path, item in contract["paths"].items()
        if path == "/internal/v1/executions"
        for method, operation in item.items()
        if method == "post"
    )
    assert payments["operationId"] == "executeAction"

    scenarios = STRIPE_SUITE.read_text(encoding="utf-8")
    for scenario in (
        "test_a_successful_card_charges_once",
        "test_a_declined_card_fails_once_and_is_not_retried",
        "test_strong_customer_authentication_completes_and_captures_once",
        "test_an_abandoned_challenge_leaves_no_charge",
        "test_a_full_refund_returns_the_whole_charge_once",
        "test_a_disputed_charge_is_not_refundable",
        "test_a_duplicate_idempotency_key_creates_one_charge",
    ):
        assert scenario in scenarios, f"the Stripe acceptance suite omits {scenario}"


def test_the_connector_stores_no_token_or_card_column() -> None:
    """NFR-039: card data stays with Stripe; NFR-035: tokens live in the vault."""
    source = (REPO_ROOT / "services/connectors/app/db/models.py").read_text(
        encoding="utf-8"
    )
    forbidden = ("access_token", "refresh_token", "card_number", "cvc", "cvv", "pan")
    lowered = source.lower()
    for name in forbidden:
        assert name not in lowered, f"the connector model stores {name}"
    assert "token_ref" in lowered
