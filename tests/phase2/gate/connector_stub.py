"""Loopback C-006 connector stub for the Phase 2 gate (issue #311).

The gate boots the real gateway with `CONNECTOR_SERVICE_URL` pointed here, so
the action executor, the connector-backed consent, grant listing and revocation,
the authentication handoff, and the provider-webhook relay run their real code
while the provider edge stays local (tests/AGENTS.md: no test reaches a live
provider). The stub answers only the C-006 operations the gateway calls and
records what it was asked to do.

Behavior is selected by the test through `POST /__control__`:

```json
{"execute": "executed", "undo": "undone", "event": null, "grants": []}
```

`execute` is executed, failed, or authenticating; `undo` is undone or
not_refundable; `event` (when set) is the normalized lifecycle event a relayed
provider webhook returns; `grants` replaces the connector's grant list and
`grant` appends one. This module is a test harness, never product code.
"""

from __future__ import annotations

import threading
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode

from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse, Response

app = FastAPI(title="Umbra C-006 gate stub")

_lock = threading.Lock()
_state: dict[str, Any] = {"execute": "executed", "undo": "undone", "event": None}
_calls: list[dict[str, Any]] = []
_charges: list[dict[str, Any]] = []
_refunds: list[dict[str, Any]] = []
_grants: list[dict[str, Any]] = []


def _now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _expiry() -> str:
    return (datetime.now(UTC) + timedelta(minutes=10)).isoformat().replace("+00:00", "Z")


def _authentication_url(reference: str) -> str:
    return f"https://hooks.stripe.com/3ds/authenticate/{reference}"


def _record(kind: str, payload: dict[str, Any]) -> None:
    with _lock:
        _calls.append({"kind": kind, "payload": payload, "at": _now()})


def _grant_view(grant: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": grant["id"],
        "userId": grant["userId"],
        "provider": grant["provider"],
        "scopes": grant["scopes"],
        "status": grant["status"],
        "connectedAt": grant["connectedAt"],
        **({"revokedAt": grant["revokedAt"]} if grant.get("revokedAt") else {}),
    }


@app.get("/health")
async def health() -> JSONResponse:
    return JSONResponse({"status": "ok", "database": "reachable", "redis": "reachable"})


@app.post("/__control__")
async def control(request: Request) -> JSONResponse:
    body = await request.json()
    with _lock:
        _state.update({key: body[key] for key in ("execute", "undo", "event") if key in body})
        if "grants" in body:
            _grants.clear()
            _grants.extend(body["grants"] or [])
        if "grant" in body and body["grant"] is not None:
            _grants.append(body["grant"])
        if body.get("reset"):
            _calls.clear()
            _charges.clear()
            _refunds.clear()
            _grants.clear()
        return JSONResponse({"state": dict(_state), "calls": len(_calls)})


@app.get("/__state__")
async def state() -> JSONResponse:
    with _lock:
        return JSONResponse(
            {
                "state": dict(_state),
                "calls": list(_calls),
                "charges": len(_charges),
                "refunds": len(_refunds),
                "grants": [_grant_view(grant) for grant in _grants],
            }
        )


@app.post("/internal/v1/connections/authorizations")
async def create_connection_authorization(request: Request) -> JSONResponse:
    payload = await request.json()
    _record("authorize", payload)
    provider = payload.get("provider")
    if provider not in {"google", "microsoft", "stripe"}:
        return JSONResponse(
            {"code": "invalid_provider", "detail": "The provider is not supported."},
            status_code=422,
        )
    callback = str(payload.get("callbackUrl", ""))
    state = f"stub-state-{uuid.uuid4().hex[:12]}"
    url = (
        f"https://{provider}.example.test/oauth/authorize?"
        + urlencode(
            {
                "state": state,
                "redirect_uri": callback,
                "client_id": "stub-client",
                "response_type": "code",
            }
        )
    )
    return JSONResponse(
        {"authorizationUrl": url, "expiresAt": _expiry()},
        status_code=201,
    )


@app.get("/internal/v1/connections")
async def list_connections(userId: str = Query(alias="userId")) -> JSONResponse:
    with _lock:
        items = [
            _grant_view(grant)
            for grant in _grants
            if grant.get("userId") == userId
        ]
    return JSONResponse({"items": items})


@app.delete("/internal/v1/connections/{connection_id}")
async def revoke_connection(connection_id: str) -> Response:
    with _lock:
        grant = next(
            (item for item in _grants if item["id"] == connection_id), None
        )
        if grant is None:
            return JSONResponse(
                {"code": "not_found", "detail": "The connection was not found."},
                status_code=404,
            )
        grant["status"] = "revoked"
        grant["revokedAt"] = _now()
    _record("revoke", {"connectionId": connection_id})
    return Response(status_code=204)


@app.post("/internal/v1/executions")
async def execute(request: Request) -> JSONResponse:
    payload = await request.json()
    _record("execute", payload)
    behaviour = _state["execute"]
    reference = f"stub-payment-{uuid.uuid4().hex[:12]}"
    if behaviour == "failed":
        return JSONResponse(
            {
                "status": "failed",
                "reversible": False,
                "failureCode": "declined",
                "failureReason": "The payment was declined.",
            }
        )
    amount = (payload.get("parameters") or {}).get("amountCents")
    with _lock:
        _charges.append(
            {
                "reference": reference,
                "amount": amount,
                "captured": behaviour != "authenticating",
            }
        )
    if behaviour == "authenticating":
        return JSONResponse(
            {
                "status": "authenticating",
                "externalReference": reference,
                "reversible": False,
                "authentication": {
                    "authenticationUrl": _authentication_url(reference),
                    "expiresAt": _expiry(),
                },
            }
        )
    return JSONResponse(
        {
            "status": "executed",
            "externalReference": reference,
            "reversible": True,
        }
    )


@app.post("/internal/v1/executions/{action_id}/undo")
async def undo(action_id: str, request: Request) -> JSONResponse:
    payload = await request.json()
    _record("undo", {**payload, "actionId": action_id})
    if _state["undo"] == "not_refundable":
        return JSONResponse(
            {
                "status": "failed",
                "failureCode": "not_refundable",
                "failureReason": "The provider will not refund this payment.",
            }
        )
    with _lock:
        _refunds.append(
            {"actionId": action_id, "reference": payload.get("externalReference")}
        )
    return JSONResponse(
        {"status": "undone", "undoReference": f"stub-refund-{uuid.uuid4().hex[:12]}"}
    )


@app.post("/internal/v1/executions/{action_id}/authentication")
async def authentication(action_id: str, request: Request) -> JSONResponse:
    payload = await request.json()
    _record("authentication", {**payload, "actionId": action_id})
    reference = payload.get("externalReference", "stub-payment")
    return JSONResponse(
        {"authenticationUrl": _authentication_url(reference), "expiresAt": _expiry()}
    )


@app.post("/internal/v1/provider-webhooks/{provider}")
async def webhook(provider: str, request: Request) -> JSONResponse:
    payload = await request.json()
    _record("webhook", {**payload, "provider": provider})
    event = _state.get("event")
    if event is None:
        return JSONResponse({"accepted": True, "duplicate": False})
    normalized = {
        "provider": provider,
        "kind": event["kind"],
        "occurredAt": _now(),
        **{key: value for key, value in event.items() if key != "kind"},
    }
    return JSONResponse({"accepted": True, "duplicate": False, "event": normalized})


__all__ = ["app"]
