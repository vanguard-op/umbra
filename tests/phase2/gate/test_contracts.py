"""Frozen-contract conformance for the Public Launch slice (C-001, C-002, C-003, C-006).

The booted gateway publishes its OpenAPI. Every contract path the phase declares
must be mounted there, with the contract's own `operationId`, and the gateway
must not invent a client route the contract does not declare. The internal
connector boundary is checked the same way when the connector is booted for the
run; a run without it reports the contract metadata and skips the live parity
check rather than guessing.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import httpx
import pytest
import yaml
from conftest import CLIENT_SCHEMA, REPO_ROOT

pytestmark = pytest.mark.phase2_gate

CONTRACTS = REPO_ROOT / ".contracts"
DOCS = REPO_ROOT / "docs" / "Umbra"
METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}
CONNECTOR_URL = os.environ.get("UMBRA_GATE_CONNECTOR_URL", "http://127.0.0.1:8083")


def _contract_path(identifier: str) -> Path:
    return next((CONTRACTS / "api").glob(f"{identifier}-*.yaml"))


def _status_revision(path: Path) -> tuple[str, int]:
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    status = str(document["x-contract-status"])
    match = re.search(r"revision-(\d+)", status)
    return status, int(match.group(1)) if match else 0


def _public_operations() -> dict[tuple[str, str], str]:
    """Resolve the public contract's path files into `{(path, method): operationId}`."""
    document = yaml.safe_load((CONTRACTS / "api" / "openapi.yaml").read_text(encoding="utf-8"))
    operations: dict[tuple[str, str], str] = {}
    for path, item in document["paths"].items():
        reference = item.get("$ref") if isinstance(item, dict) else None
        if isinstance(reference, str):
            target = (CONTRACTS / "api" / reference).resolve()
            item = yaml.safe_load(target.read_text(encoding="utf-8"))
        for method, operation in item.items():
            if method.lower() not in METHODS:
                continue
            operation_id = operation.get("operationId")
            assert operation_id, f"{path} {method} has no operationId"
            operations[(path, method.lower())] = operation_id
    return operations


def _service_operations(
    document: dict[str, Any], *, prefixes: tuple[str, ...], exclude: tuple[str, ...] = ()
) -> dict[tuple[str, str], str]:
    operations: dict[tuple[str, str], str] = {}
    for path, item in document.get("paths", {}).items():
        if not path.startswith(prefixes) or any(path.startswith(prefix) for prefix in exclude):
            continue
        for method, operation in item.items():
            if method.lower() in METHODS:
                operations[(path, method.lower())] = operation.get("operationId", "")
    return operations


async def _fetch_openapi(url: str) -> dict[str, Any] | None:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{url}/openapi.json")
            response.raise_for_status()
            return response.json()
    except (httpx.ConnectError, httpx.TimeoutException, httpx.HTTPError):
        return None


async def test_c001_revision_declares_the_public_launch_guarantees() -> None:
    status, revision = _status_revision(_contract_path("C-001"))
    assert status.startswith("frozen") or status.startswith("implemented"), status
    assert revision >= 10, f"C-001 is {status}; the phase requires revision 10 or later"

    text = _contract_path("C-001").read_text(encoding="utf-8")
    for phrase in (
        "Action.parameters",
        "Action.versions",
        "authenticating",
        "Action.failureReason",
        "Stripe",
        "single-use",
    ):
        assert phrase in text, f"C-001 does not declare {phrase}"


async def test_every_public_contract_operation_is_mounted_with_its_identifier(
    live_stack,
) -> None:
    service = await _fetch_openapi(live_stack.api_url)
    assert service is not None, "the gateway did not publish its OpenAPI"

    expected = _public_operations()
    actual = _service_operations(
        service,
        prefixes=("/v1/",),
        exclude=("/v1/provider-webhooks/",),
    )

    missing = sorted(set(expected) - set(actual))
    assert not missing, f"contract operations not mounted: {missing}"
    invented = sorted(set(actual) - set(expected))
    assert not invented, f"routes not declared by the frozen contract: {invented}"

    drift = sorted(
        (path, method, expected[(path, method)], actual[(path, method)])
        for path, method in expected
        if expected[(path, method)] != actual[(path, method)]
    )
    assert not drift, f"operation ids drifted from the contract: {drift}"


async def test_phase_two_routes_are_mounted(live_stack) -> None:
    service = await _fetch_openapi(live_stack.api_url)
    assert service is not None
    actual = _service_operations(service, prefixes=("/v1/",))
    required = {
        ("/v1/actions", "get"),
        ("/v1/actions/{actionId}", "get"),
        ("/v1/actions/{actionId}/execution", "post"),
        ("/v1/actions/{actionId}/undo", "post"),
        ("/v1/actions/{actionId}/authentication", "post"),
        ("/v1/approvals", "get"),
        ("/v1/approvals/{approvalId}/decision", "post"),
        ("/v1/connections", "get"),
        ("/v1/connections/authorizations", "post"),
        ("/v1/connections/{connectionId}", "delete"),
        ("/v1/reports", "get"),
        ("/v1/admin/reports", "get"),
        ("/v1/admin/reports/{reportId}", "get"),
        ("/v1/admin/reports/{reportId}/resolution", "post"),
        ("/v1/admin/holds/{holdId}/decision", "post"),
        ("/v1/admin/shadows/{shadowId}/suspension", "post"),
        ("/v1/admin/users/{userId}/suspension", "post"),
        ("/v1/admin/users/{userId}/warnings", "post"),
        ("/v1/admin/audit-events", "get"),
        ("/v1/admin/audit-events/export", "get"),
        ("/v1/admin/metrics", "get"),
    }
    missing = sorted(required - set(actual))
    assert not missing, f"Public Launch routes are not mounted: {missing}"


def test_internal_contracts_carry_the_phase_two_revisions() -> None:
    c003_status, c003_revision = _status_revision(_contract_path("C-003"))
    assert c003_status.startswith("frozen") or c003_status.startswith("implemented")
    assert c003_revision >= 2, f"C-003 is {c003_status}; the phase requires revision 2"

    c006_path = _contract_path("C-006")
    c006_status, c006_revision = _status_revision(c006_path)
    assert c006_status.startswith("frozen") or c006_status.startswith("implemented")
    assert c006_revision >= 1
    document = yaml.safe_load(c006_path.read_text(encoding="utf-8"))
    assert document["x-contract-id"] == "C-006"
    assert set(document["x-contract-entities"]) == {"User", "Connection", "Action"}

    paths = {
        (path, method)
        for path, item in document["paths"].items()
        for method in item
        if method.lower() in METHODS
    }
    assert {
        ("/internal/v1/executions", "post"),
        ("/internal/v1/executions/{actionId}/undo", "post"),
        ("/internal/v1/executions/{actionId}/authentication", "post"),
        ("/internal/v1/provider-webhooks/{provider}", "post"),
        ("/internal/v1/connections", "get"),
        ("/internal/v1/connections/{connectionId}", "delete"),
    } <= paths


async def test_c006_is_served_by_the_connector_when_booted() -> None:
    document = yaml.safe_load(_contract_path("C-006").read_text(encoding="utf-8"))
    service = await _fetch_openapi(CONNECTOR_URL)
    if service is None:
        pytest.skip("the connector service is not booted for this run")
    expected = {
        (path, method): operation["operationId"]
        for path, item in document["paths"].items()
        for method, operation in item.items()
        if method.lower() in METHODS
    }
    actual = _service_operations(service, prefixes=("/internal/v1/",))
    assert set(expected) == set(actual), (
        f"connector surface drift: missing={sorted(set(expected) - set(actual))} "
        f"extra={sorted(set(actual) - set(expected))}"
    )
    drift = [
        (path, method, expected[(path, method)], actual[(path, method)])
        for path, method in expected
        if expected[(path, method)] != actual[(path, method)]
    ]
    assert not drift, f"connector operation ids drifted: {drift}"


def test_contract_index_lists_every_contract_file() -> None:
    index = (CONTRACTS / "README.md").read_text(encoding="utf-8")
    rows = {
        match.group(1)
        for match in re.finditer(r"^\|\s*(C-\d{3})\s*\|", index, re.MULTILINE)
    }
    files = {
        "-".join(path.name.split("-")[:2]) for path in (CONTRACTS / "api").glob("C-*.yaml")
    }
    assert rows == files, f"contract index drift: rows={rows} files={files}"


@pytest.mark.parametrize(
    "title",
    [
        "Action",
        "Approval",
        "Connection",
        "MessageHold",
        "Report",
        "Friendship",
        "AuditEvent",
        "NotificationPreference",
        "PasskeyCredential",
    ],
)
def test_phase_two_entity_schemas_are_generated_from_the_specification(title: str) -> None:
    if not (DOCS / "schema.md").is_file():
        pytest.skip("the docs submodule is not checked out for this job")
    specification = (DOCS / "schema.md").read_text(encoding="utf-8")
    declared = {
        json.loads(block)["title"]: json.loads(block)
        for block in re.findall(r"```json\n(.*?)\n```", specification, re.DOTALL)
    }
    emitted = json.loads((CONTRACTS / "schemas" / f"{title}.json").read_text(encoding="utf-8"))
    assert title in declared, f"schema.md does not declare {title}"
    assert emitted == declared[title], f"{title} differs from schema.md"


def test_the_client_telemetry_schema_is_valid_and_names_the_public_launch_events() -> None:
    schema = json.loads(CLIENT_SCHEMA.read_text(encoding="utf-8"))
    names = schema["properties"]["name"]["enum"]
    for name in (
        "action_proposed",
        "action_approved",
        "action_denied",
        "action_executed",
        "action_failed",
        "action_undone",
        "connection_linked",
        "connection_revoked",
        "consent_withdrawn",
        "report_submitted",
        "report_resolved",
        "admin_case_opened",
    ):
        assert name in names, f"the shared telemetry schema omits {name}"
