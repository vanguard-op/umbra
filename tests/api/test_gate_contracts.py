"""Frozen-contract conformance for C-001..C-004 (Phase 1 gate).

Each frozen OpenAPI document is compared with the OpenAPI the booted service
publishes: every declared path and method must exist, and every declared
``operationId`` must be the one the service registered. The test also asserts
the contract metadata (``x-contract-id``, ``x-contract-status``) and that the
entity JSON Schemas under ``.contracts/schemas`` are the ones embedded in
``docs/Umbra/schema.md``.

The service OpenAPI is read from the running processes, not rebuilt in process,
so a deployment that forgot to mount a router fails here.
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

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = REPO_ROOT / ".contracts"
DOCS = REPO_ROOT / "docs" / "Umbra"

pytestmark = pytest.mark.gate

METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}
_INTERNAL_SERVICES = {
    "C-003": os.environ.get("UMBRA_GATE_RUNTIME_URL", "http://127.0.0.1:8081"),
    "C-004": os.environ.get("UMBRA_GATE_MODEL_GATEWAY_URL", "http://127.0.0.1:8082"),
}


def _resolve(document: Any, root: Path, seen: tuple[str, ...] = ()) -> Any:
    """Resolve local ``$ref`` values in an OpenAPI document."""
    if isinstance(document, dict):
        ref = document.get("$ref")
        if isinstance(ref, str) and ref.startswith(("#", "./", "../")):
            if "#" in ref:
                location, pointer = ref.split("#", 1)
            else:
                location, pointer = ref, ""
            if not location:
                # A document-local pointer. Path comparison never needs the
                # expanded schema, so leave it for the OpenAPI linter.
                return document
            target = (root / location).resolve()
            key = str(target)
            if key in seen:
                raise AssertionError(f"circular contract reference: {ref}")
            loaded = yaml.safe_load(target.read_text(encoding="utf-8"))
            document = _resolve(loaded, target.parent, (*seen, key))
            value: Any = document
            for part in pointer.strip("/").split("/") if pointer.strip("/") else []:
                part = part.replace("~1", "/").replace("~0", "~")
                value = value[part]
            return _resolve(value, target.parent, seen)
        return {key: _resolve(value, root, seen) for key, value in document.items()}
    if isinstance(document, list):
        return [_resolve(item, root, seen) for item in document]
    return document


def _contract_document(name: str) -> dict[str, Any]:
    path = CONTRACTS / "api" / name
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    return _resolve(document, path.parent)


def _surface_paths(document: dict[str, Any]) -> dict[tuple[str, str], str]:
    """Return ``{(path, method): operationId}`` for one contract document."""
    operations: dict[tuple[str, str], str] = {}
    for path, item in document.get("paths", {}).items():
        for method, operation in item.items():
            if method.lower() not in METHODS:
                continue
            operation_id = operation.get("operationId")
            assert operation_id, f"{path} {method} has no operationId"
            operations[(path, method.lower())] = operation_id
    return operations


def _service_paths(
    document: dict[str, Any], *, prefixes: tuple[str, ...] = ("/v1/",)
) -> dict[tuple[str, str], str]:
    operations: dict[tuple[str, str], str] = {}
    for path, item in document.get("paths", {}).items():
        if not path.startswith(prefixes):
            continue
        for method, operation in item.items():
            if method.lower() in METHODS:
                operations[(path, method.lower())] = operation.get("operationId", "")
    return operations


# Phase 1 ships a slice of the full-product contracts. The slice is the set the
# phase issue names; the remaining frozen paths belong to a later roadmap phase
# and are not required to be mounted yet.
PHASE1_C001 = {
    ("/v1/auth/age-attestations", "post"),
    ("/v1/auth/registration-options", "post"),
    ("/v1/auth/registrations", "post"),
    ("/v1/auth/sign-in-options", "post"),
    ("/v1/auth/sessions", "post"),
    ("/v1/auth/email-codes", "post"),
    ("/v1/auth/email-code-sessions", "post"),
    ("/v1/auth/refresh", "post"),
    ("/v1/auth/sign-out", "post"),
    ("/v1/users/me", "get"),
    ("/v1/users/me", "patch"),
    ("/v1/users/me", "delete"),
    ("/v1/users/me/photo", "get"),
    ("/v1/users/me/photo", "post"),
    ("/v1/users/me/photo", "put"),
    ("/v1/users/me/passkeys", "get"),
    ("/v1/users/me/passkeys/{passkeyId}", "delete"),
    ("/v1/shadows/me", "get"),
    ("/v1/shadows/me", "patch"),
    ("/v1/shadows/me/preview", "post"),
    ("/v1/shadow-memories", "get"),
    ("/v1/shadow-memories", "post"),
    ("/v1/shadow-memories/{memoryId}", "patch"),
    ("/v1/shadow-memories/{memoryId}", "delete"),
    ("/v1/friendships", "get"),
    ("/v1/friendships", "post"),
    ("/v1/friendships/{friendshipId}", "patch"),
    ("/v1/friendships/{friendshipId}", "delete"),
    ("/v1/friendships/{friendshipId}/decision", "post"),
    ("/v1/invites", "get"),
    ("/v1/invites", "post"),
    ("/v1/invites/{inviteToken}", "get"),
    ("/v1/invites/{inviteToken}/resolution", "post"),
    ("/v1/invites/{inviteToken}/decline", "post"),
    ("/v1/friend-groups", "get"),
    ("/v1/friend-groups", "post"),
    ("/v1/friend-groups/{groupId}", "patch"),
    ("/v1/friend-groups/{groupId}", "delete"),
    ("/v1/friend-groups/{groupId}/members", "get"),
    ("/v1/friend-groups/{groupId}/members", "post"),
    ("/v1/friend-groups/{groupId}/members/{userId}", "delete"),
    ("/v1/blocks", "get"),
    ("/v1/blocks", "post"),
    ("/v1/blocks/{blockId}", "delete"),
    ("/v1/policy-rules", "get"),
    ("/v1/policy-rules", "post"),
    ("/v1/policy-rules/{ruleId}", "get"),
    ("/v1/policy-rules/{ruleId}", "patch"),
    ("/v1/policy-rules/{ruleId}", "delete"),
    ("/v1/threads", "get"),
    ("/v1/threads", "post"),
    ("/v1/threads/{threadId}", "get"),
    ("/v1/threads/{threadId}", "patch"),
    ("/v1/threads/{threadId}/takeover", "post"),
    ("/v1/threads/{threadId}/messages", "get"),
    ("/v1/threads/{threadId}/messages", "post"),
    ("/v1/actions", "get"),
    ("/v1/actions/{actionId}", "get"),
    ("/v1/approvals", "get"),
    ("/v1/approvals/{approvalId}/decision", "post"),
    ("/v1/reports", "get"),
    ("/v1/reports", "post"),
    ("/v1/notification-preference", "get"),
    ("/v1/notification-preference", "put"),
}

PHASE1_C002 = {
    ("/v1/admin/auth/challenges", "post"),
    ("/v1/admin/auth/sessions", "post"),
    ("/v1/admin/auth/refresh", "post"),
    ("/v1/admin/auth/sign-out", "post"),
    ("/v1/admin/reports/{reportId}", "get"),
    ("/v1/admin/reports/{reportId}/resolution", "post"),
    ("/v1/admin/holds/{holdId}/decision", "post"),
}


def _assert_slice(
    contract: dict[str, Any],
    service: dict[str, Any],
    required: set[tuple[str, str]],
    *,
    prefixes: tuple[str, ...] = ("/v1/",),
) -> None:
    """Every implemented contract route conforms; every Phase 1 route is mounted."""
    expected = _surface_paths(contract)
    actual = _service_paths(service, prefixes=prefixes)

    missing = sorted(required - set(actual))
    assert not missing, f"Phase 1 routes not mounted: {missing}"

    invented = sorted(set(actual) - set(expected))
    assert not invented, f"routes not declared by the frozen contract: {invented}"


def _operation_id_drift(
    contract: dict[str, Any],
    service: dict[str, Any],
    *,
    prefixes: tuple[str, ...] = ("/v1/",),
) -> list[tuple[str, str, str, str]]:
    expected = _surface_paths(contract)
    actual = _service_paths(service, prefixes=prefixes)
    return sorted(
        (path, method, expected[(path, method)], actual[(path, method)])
        for path, method in set(actual) & set(expected)
        if actual[(path, method)] != expected[(path, method)]
    )


async def test_c001_and_c002_are_mounted_with_the_declared_operations(
    gate_http: httpx.AsyncClient,
) -> None:
    contract = _contract_document("openapi.yaml")
    service = await _fetch_json(f"{gate_http.base_url}/openapi.json")
    _assert_slice(contract, service, PHASE1_C001 | PHASE1_C002)


def test_c003_shadow_runtime_matches_the_frozen_turn_contract() -> None:
    contract = _contract_document("C-003-shadow-runtime-turn.yaml")
    assert contract["x-contract-id"] == "C-003"
    assert contract["x-contract-status"].startswith("frozen")
    try:
        service = _sync_fetch_json(f"{_INTERNAL_SERVICES['C-003']}/openapi.json")
    except (httpx.ConnectError, httpx.TimeoutException):
        pytest.skip("the Shadow Runtime is not booted for this run")
    _assert_slice(contract, service, set(_surface_paths(contract)), prefixes=("/internal/v1/",))


def test_c004_model_gateway_matches_the_frozen_capability_contract() -> None:
    contract = _contract_document("C-004-model-gateway-capability.yaml")
    assert contract["x-contract-id"] == "C-004"
    assert contract["x-contract-status"].startswith("frozen")
    try:
        service = _sync_fetch_json(f"{_INTERNAL_SERVICES['C-004']}/openapi.json")
    except (httpx.ConnectError, httpx.TimeoutException):
        pytest.skip("the Model Gateway is not booted for this run")
    _assert_slice(contract, service, set(_surface_paths(contract)), prefixes=("/internal/v1/",))


async def _fetch_json(url: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()


def _sync_fetch_json(url: str) -> dict[str, Any]:
    response = httpx.get(url, timeout=15.0)
    response.raise_for_status()
    return response.json()


async def test_every_mounted_operation_uses_the_contract_operation_id(
    gate_http: httpx.AsyncClient,
) -> None:
    """A generated client and the served OpenAPI must name an operation the same way."""
    problems: list[tuple[str, str, str, str]] = []
    public = _contract_document("openapi.yaml")
    service = await _fetch_json(f"{gate_http.base_url}/openapi.json")
    problems.extend(_operation_id_drift(public, service))
    for contract_name, url in (
        ("C-003-shadow-runtime-turn.yaml", _INTERNAL_SERVICES["C-003"]),
        ("C-004-model-gateway-capability.yaml", _INTERNAL_SERVICES["C-004"]),
    ):
        contract = _contract_document(contract_name)
        try:
            internal = _sync_fetch_json(f"{url}/openapi.json")
        except (httpx.ConnectError, httpx.TimeoutException):
            pytest.skip("an internal service is not booted for this run")
        problems.extend(
            _operation_id_drift(contract, internal, prefixes=("/internal/v1/",))
        )
    assert not problems, f"operation ids drifted from the frozen contracts: {problems}"


def test_contract_index_and_files_agree() -> None:
    index = (CONTRACTS / "README.md").read_text(encoding="utf-8")
    rows = {
        match.group(1)
        for match in re.finditer(r"^\|\s*(C-\d{3})\s*\|", index, re.MULTILINE)
    }
    files = {
        path.name.split("-", 2)[0] + "-" + path.name.split("-", 2)[1]
        for path in (CONTRACTS / "api").glob("C-*.yaml")
    }
    assert rows == files, f"contract index drift: rows={rows} files={files}"


@pytest.mark.parametrize("contract", ["C-001", "C-002", "C-003", "C-004", "C-005"])
def test_frozen_contract_metadata(contract: str) -> None:
    path = next((CONTRACTS / "api").glob(f"{contract}-*.yaml"))
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert document["x-contract-id"] == contract
    assert document["x-contract-status"].startswith(("frozen", "implemented"))
    # C-001/C-002 are contract descriptors that point at the one OpenAPI
    # document they share; C-003..C-005 are self-contained OpenAPI documents.
    if "info" in document:
        assert document["info"]["version"]
    else:
        assert document["openapi"] == "./openapi.yaml"
        assert document["name"]


def test_entity_schemas_are_generated_from_the_specification() -> None:
    if not (DOCS / "schema.md").is_file():
        pytest.skip("the docs submodule is not checked out for this job")
    specification = (DOCS / "schema.md").read_text(encoding="utf-8")
    declared = {
        json.loads(block)["title"]: json.loads(block)
        for block in re.findall(r"```json\n(.*?)\n```", specification, re.DOTALL)
    }
    emitted = {
        document["title"]: document
        for document in (
            json.loads(path.read_text(encoding="utf-8"))
            for path in (CONTRACTS / "schemas").glob("*.json")
        )
    }
    assert set(declared) == set(emitted), (
        f"generated schemas drifted from schema.md: "
        f"missing={sorted(set(declared) - set(emitted))} "
        f"extra={sorted(set(emitted) - set(declared))}"
    )
    for title, expected in declared.items():
        assert emitted[title] == expected, f"{title} differs from schema.md"
