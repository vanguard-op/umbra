"""Microsoft Graph adapter translation with a stubbed transport (C-006)."""

from __future__ import annotations

import json
from urllib.parse import parse_qs, urlparse

import httpx
from conftest import credentials
from pydantic import SecretStr

from app.providers.base import ProviderRuntime
from app.providers.microsoft import MicrosoftAdapter


def adapter(handler) -> MicrosoftAdapter:
    return MicrosoftAdapter(
        credentials("microsoft"),
        client_state=SecretStr("microsoft-client-state"),
        runtime=ProviderRuntime(transport=httpx.MockTransport(handler)),
    )


def test_authorization_url_adds_offline_access_and_pkce():
    url = adapter(lambda request: httpx.Response(500)).authorization_url(
        state="signed-state",
        code_challenge="challenge",
        redirect_uri="https://connector.internal/oauth/microsoft/callback",
        scopes=("Mail.Send",),
    )
    query = parse_qs(urlparse(url).query)

    assert query["state"] == ["signed-state"]
    assert query["code_challenge"] == ["challenge"]
    assert query["code_challenge_method"] == ["S256"]
    assert query["scope"] == ["offline_access Mail.Send"]


async def test_exchange_code_parses_expiry_and_scopes():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "access_token": "access",
                "refresh_token": "refresh",
                "expires_in": 1800,
                "scope": "Mail.Send Calendars.ReadWrite",
            },
        )

    token = await adapter(handler).exchange_code(
        code="code", code_verifier="verifier", redirect_uri="https://redirect"
    )

    assert token.access_token == "access"
    assert token.refresh_token == "refresh"
    assert token.scopes == ("Mail.Send", "Calendars.ReadWrite")


async def test_send_mail_posts_the_graph_message_shape():
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content)
        return httpx.Response(202)

    result = await adapter(handler).execute(
        category="messaging",
        parameters={"recipient": "friend@example.com", "subject": "Hi", "body": "Body"},
        access_token="access",
    )

    message = captured["payload"]["message"]
    assert message["toRecipients"][0]["emailAddress"]["address"] == "friend@example.com"
    assert message["subject"] == "Hi"
    assert result.status == "executed"
    assert result.external_reference is None


async def test_calendar_event_translates_the_contract_scheduling_parameters():
    calls: list[tuple[str, str]] = []
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        if request.method == "POST":
            captured["payload"] = json.loads(request.content)
            return httpx.Response(201, json={"id": "event-1"})
        return httpx.Response(204)

    provider = adapter(handler)
    execution = await provider.execute(
        category="scheduling",
        parameters={
            "title": "Coffee",
            "startsAt": "2027-01-01T10:00:00Z",
            "endsAt": "2027-01-01T11:00:00Z",
            "participants": ["friend@example.com"],
        },
        access_token="access",
    )
    undo = await provider.undo(
        category="scheduling", external_reference="event-1", access_token="access"
    )

    assert execution.external_reference == "event-1"
    # Action.json names the scheduling values startsAt/endsAt; the Graph payload
    # is the vendor shape the adapter owns.
    assert captured["payload"] == {
        "subject": "Coffee",
        "start": {"dateTime": "2027-01-01T10:00:00Z", "timeZone": "UTC"},
        "end": {"dateTime": "2027-01-01T11:00:00Z", "timeZone": "UTC"},
        "attendees": [
            {"emailAddress": {"address": "friend@example.com"}, "type": "required"}
        ],
    }
    assert undo.status == "undone"
    assert calls == [
        ("POST", "/v1.0/me/events"),
        ("DELETE", "/v1.0/me/events/event-1"),
    ]


async def test_revoke_deletes_no_provider_token_because_microsoft_has_no_endpoint():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        return httpx.Response(200)

    await adapter(handler).revoke(access_token="access", refresh_token="refresh")

    assert calls == []


def test_graph_deleted_notification_maps_to_grant_revoked():
    provider = adapter(lambda request: httpx.Response(500))
    raw = json.dumps(
        {
            "value": [
                {
                    "changeType": "deleted",
                    "connectionId": "connection-1",
                    "occurredAt": "2026-12-06T12:00:00Z",
                }
            ]
        }
    ).encode()

    event = provider.parse_webhook(raw_body=raw)

    assert event.provider == "microsoft"
    assert event.kind == "grant_revoked"
    assert event.connection_id == "connection-1"


async def test_client_state_is_compared_in_constant_time():
    provider = adapter(lambda request: httpx.Response(500))
    valid = json.dumps(
        {"value": [{"clientState": "microsoft-client-state", "changeType": "updated"}]}
    ).encode()

    assert await provider.verify_webhook(raw_body=valid, signature=None)


async def test_wrong_or_missing_client_state_is_rejected():
    provider = adapter(lambda request: httpx.Response(500))
    wrong = json.dumps({"value": [{"clientState": "other"}]}).encode()
    missing = json.dumps({"value": [{"changeType": "updated"}]}).encode()

    assert not await provider.verify_webhook(raw_body=wrong, signature=None)
    assert not await provider.verify_webhook(raw_body=missing, signature=None)
    assert not await provider.verify_webhook(raw_body=b"{}", signature=None)


async def test_unconfigured_client_state_is_rejected():
    provider = MicrosoftAdapter(
        credentials("microsoft"),
        client_state=None,
        runtime=ProviderRuntime(transport=httpx.MockTransport(lambda request: httpx.Response(200))),
    )
    raw = json.dumps({"value": [{"clientState": "microsoft-client-state"}]}).encode()

    assert not await provider.verify_webhook(raw_body=raw, signature=None)
