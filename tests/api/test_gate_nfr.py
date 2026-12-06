"""Quantitative NFR evidence the gate can measure in the booted stack.

The formal NFR-001/002/003/004 measurement is a staging load test at 2x the
stated concurrency (`docs/Umbra/nfr.md` -> Measurement & Verification). The gate
cannot reproduce staging concurrency, so it measures the response-time budget on
the booted stack and reports the sample size, p50, and p95. A budget miss in this
run is evidence to investigate, not the load test the NFR names.

The security checks that are structural (no password column, schema validation
before writes, contrast tokens) are asserted directly.
"""

from __future__ import annotations

import json
import statistics
import time
import uuid
from pathlib import Path

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from tests.support import gate

pytestmark = pytest.mark.gate

REPO_ROOT = Path(__file__).resolve().parents[2]
TOKENS = REPO_ROOT / "packages" / "design" / "dist" / "tokens.json"


def _p95(samples: list[float]) -> float:
    ordered = sorted(samples)
    index = max(int(len(ordered) * 0.95) - 1, 0)
    return ordered[index]


async def _seed_approvals(owner_id: str, shadow_id: str, thread_id: str, count: int) -> None:
    engine = create_async_engine(gate.database_url())
    try:
        async with engine.begin() as connection:
            for _ in range(count):
                action_id = str(uuid.uuid4())
                await connection.execute(
                    text(
                        "INSERT INTO actions "
                        "(id, thread_id, actor_shadow_id, owner_user_id, category, "
                        "target_service, description, parameters, versions, risk_level, "
                        "status, reversible, cost_cents, idempotency_key, created_at) "
                        "VALUES (:id, :thread, :shadow, :owner, 'purchase', 'stripe', "
                        "'Book the room', CAST(:parameters AS json), CAST(:versions AS json), "
                        "'medium', 'proposed', true, 6500, :key, CURRENT_TIMESTAMP)"
                    ),
                    {
                        "id": action_id,
                        "thread": thread_id,
                        "shadow": shadow_id,
                        "owner": owner_id,
                        "key": f"nfr-{action_id}",
                        "parameters": json.dumps(
                            {
                                "merchant": "Gate Test",
                                "amountCents": 6500,
                                "currency": "USD",
                                "description": "Book the room",
                            }
                        ),
                        "versions": json.dumps(
                            [
                                {
                                    "versionNumber": 1,
                                    "source": "proposed",
                                    "description": "Book the room",
                                    "parameters": {
                                        "merchant": "Gate Test",
                                        "amountCents": 6500,
                                        "currency": "USD",
                                        "description": "Book the room",
                                    },
                                    "costCents": 6500,
                                    "createdAt": "2026-12-06T00:00:00Z",
                                }
                            ]
                        ),
                    },
                )
                await connection.execute(
                    text(
                        "INSERT INTO approvals "
                        "(id, action_id, owner_user_id, status, expires_at, created_at) "
                        "VALUES (:id, :action, :owner, 'pending', "
                        "CURRENT_TIMESTAMP + INTERVAL '1 day', CURRENT_TIMESTAMP)"
                    ),
                    {"id": str(uuid.uuid4()), "action": action_id, "owner": owner_id},
                )
    finally:
        await engine.dispose()


async def test_nfr_004_approval_prompts_load_within_the_budget(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    owner = await gate.create_owner(gate_http, gate_redis, label="nfr004")
    owned_emails.append(owner.email)
    shadow = (await gate_http.get("/v1/shadows/me", headers=owner.headers)).json()
    thread = (
        await gate_http.post(
            "/v1/threads", json={"kind": "owner_shadow"}, headers=owner.headers
        )
    ).json()["thread"]
    await _seed_approvals(owner.user["id"], shadow["id"], thread["id"], 5)

    samples: list[float] = []
    for _ in range(20):
        started = time.perf_counter()
        response = await gate_http.get("/v1/approvals", headers=owner.headers)
        samples.append(time.perf_counter() - started)
        assert response.status_code == 200, response.text
        assert len(response.json()["items"]) >= 5

    median = statistics.median(samples)
    p95 = _p95(samples)
    assert median < 0.5, f"NFR-004 p50 was {median:.3f}s"
    assert p95 < 1.0, f"NFR-004 p95 was {p95:.3f}s (n={len(samples)})"


async def test_nfr_018_unknown_or_privileged_fields_are_rejected(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    """OWASP/ASVS: a write is schema-validated and role is server-owned."""
    owner = await gate.create_owner(gate_http, gate_redis, label="nfr018")
    owned_emails.append(owner.email)

    escalated = await gate_http.patch(
        "/v1/users/me",
        json={"displayName": "Dana", "role": "trust_safety_lead"},
        headers=owner.headers,
    )
    assert escalated.status_code == 422, escalated.text

    me = await gate_http.get("/v1/users/me", headers=owner.headers)
    assert me.json()["role"] == "user"

    script = "<script>alert('x')</script>"
    memory = await gate_http.post(
        "/v1/shadow-memories",
        json={"kind": "fact", "content": script},
        headers=owner.headers,
    )
    assert memory.status_code == 201, memory.text
    assert memory.json()["content"] == script


async def test_nfr_014_no_password_column_exists() -> None:
    """Passwords are not stored; a password-looking column is a gate failure."""
    async def columns() -> list[tuple[str, str]]:
        engine = create_async_engine(gate.database_url())
        try:
            async with engine.connect() as connection:
                result = await connection.execute(
                    text(
                        "SELECT table_name, column_name FROM information_schema.columns "
                        "WHERE table_schema = 'public' "
                        "AND (column_name ILIKE '%password%' "
                        "OR column_name ILIKE '%recovery_code%')"
                    )
                )
                return [(row[0], row[1]) for row in result]
        finally:
            await engine.dispose()

    assert await columns() == []


def test_nfr_030_contrast_tokens_meet_wcag_aa() -> None:
    """The design build emits every colour pair with its measured ratio."""
    if not TOKENS.exists():
        pytest.skip("run the design-token build to verify NFR-030 in this job")
    tokens = json.loads(TOKENS.read_text(encoding="utf-8"))
    pairs = tokens["contrast"]
    assert len(pairs) >= 40
    failures = [
        pair
        for pair in pairs
        if pair["status"] == "fail"
        or (not pair["exempt"] and pair["ratio"] < pair["target"])
    ]
    assert not failures, failures
    targets = tokens["contrastTargets"]
    assert targets == {"normal": 4.5, "large": 3, "nonText": 3}
