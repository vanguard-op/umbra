"""Identity acceptance over the booted gateway (FEAT-001; NFR-013, NFR-019).

Each scenario drives the real routes: the age attestation issues a single-use
token, registration creates the account and its shadow, the passkey verifier
checks a real P-256 attestation and assertion, and the session cache holds the
30-minute access and 30-day refresh credentials. The pending-account gate is
exercised from the routes FEAT-001 names.
"""

from __future__ import annotations

import hashlib

import httpx
import pytest
from tests.support import gate, webauthn

pytestmark = pytest.mark.gate

DEFAULT_DECISIONS = {
    "messaging": "allow",
    "scheduling": "allow",
    "purchases": "ask",
    "data_sharing": "block",
}


async def _register(http: httpx.AsyncClient, redis, email: str, *, attested: bool = True):
    response = await http.post("/v1/auth/age-attestations", json={"isAdult": True})
    assert response.status_code == 201, response.text
    token = response.json()["attestationToken"]
    code = await gate.issue_email_code(redis, email, "registration")
    return await http.post(
        "/v1/auth/email-code-sessions",
        json={
            "email": email,
            "code": code,
            "attestationToken": token if attested else None,
        },
    )


async def test_registration_creates_an_active_owner_shadow_and_default_policy(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    email = gate.unique_email("identity")
    owned_emails.append(email)

    response = await _register(gate_http, gate_redis, email)
    assert response.status_code == 201, response.text
    session = response.json()
    owner = gate.Owner(email=email, session=session)
    assert session["tokenType"] == "Bearer"
    assert session["expiresIn"] == 1800
    assert owner.user["status"] == "active"
    assert owner.user["ageAttestedAt"]
    assert owner.user["timeZone"] == "Etc/UTC"

    user = await gate_http.get("/v1/users/me", headers=owner.headers)
    assert user.status_code == 200
    assert user.json()["email"] == email

    shadow = await gate_http.get("/v1/shadows/me", headers=owner.headers)
    assert shadow.status_code == 200, shadow.text
    assert shadow.json()["userId"] == owner.user["id"]
    assert shadow.json()["tone"] == "plain"

    rules = await gate_http.get("/v1/policy-rules", headers=owner.headers)
    assert rules.status_code == 200, rules.text
    decisions = {
        item["actionCategory"]: item["decision"] for item in rules.json()["items"]
    }
    assert decisions == DEFAULT_DECISIONS
    assert all(item["approvalWindowMinutes"] == 1440 for item in rules.json()["items"])


async def test_profiling_and_time_zone_persist(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    owner = await gate.create_owner(gate_http, gate_redis, label="profile")
    owned_emails.append(owner.email)

    response = await gate_http.patch(
        "/v1/users/me",
        json={"displayName": "Dana Whitfield", "locale": "en-GB", "timeZone": "Europe/Berlin"},
        headers=owner.headers,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["displayName"] == "Dana Whitfield"
    assert body["locale"] == "en-GB"
    assert body["timeZone"] == "Europe/Berlin"

    shadow = await gate_http.patch(
        "/v1/shadows/me", json={"name": "Mira", "tone": "warm"}, headers=owner.headers
    )
    assert shadow.status_code == 200, shadow.text
    assert shadow.json()["name"] == "Mira"
    assert shadow.json()["tone"] == "warm"


async def test_an_underage_statement_creates_no_account(
    gate_http: httpx.AsyncClient,
) -> None:
    response = await gate_http.post("/v1/auth/age-attestations", json={"isAdult": False})
    assert response.status_code == 403
    assert "18" in response.json()["detail"]


async def test_a_pending_account_is_blocked_until_attestation(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    email = gate.unique_email("pending")
    owned_emails.append(email)
    response = await _register(gate_http, gate_redis, email, attested=False)
    assert response.status_code == 201, response.text
    owner = gate.Owner(email=email, session=response.json())
    assert owner.user["status"] == "pending"

    blocked_invite = await gate_http.post("/v1/invites", json={}, headers=owner.headers)
    blocked_friend = await gate_http.post(
        "/v1/friendships", json={"addresseeId": "someone"}, headers=owner.headers
    )
    blocked_thread = await gate_http.post(
        "/v1/threads", json={"kind": "owner_shadow"}, headers=owner.headers
    )
    for response in (blocked_invite, blocked_friend, blocked_thread):
        assert response.status_code == 403, response.text
        assert "18" in response.json()["detail"]

    attested = await gate_http.post(
        "/v1/auth/age-attestations", json={"isAdult": True}, headers=owner.headers
    )
    assert attested.status_code == 201, attested.text
    me = await gate_http.get("/v1/users/me", headers=owner.headers)
    assert me.json()["status"] == "active"

    # The same session can now use the blocked surface.
    invite = await gate_http.post("/v1/invites", json={}, headers=owner.headers)
    assert invite.status_code == 201, invite.text


async def test_duplicate_registration_resumes_sign_in(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    owner = await gate.create_owner(gate_http, gate_redis, label="duplicate")
    owned_emails.append(owner.email)

    duplicate = await _register(gate_http, gate_redis, owner.email)
    assert duplicate.status_code == 409
    assert duplicate.headers["content-type"] == "application/problem+json"


async def test_a_real_passkey_registers_and_signs_in(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    """FEAT-001, NFR-013: a P-256 credential validates and the counter advances."""
    email = gate.unique_email("passkey")
    owned_emails.append(email)

    options = await gate_http.post(
        "/v1/auth/registration-options", json={"email": email}
    )
    assert options.status_code == 200, options.text
    challenge = options.json()
    payload = webauthn.registration_payload(challenge["publicKey"]["challenge"])

    attestation = await gate_http.post("/v1/auth/age-attestations", json={"isAdult": True})
    token = attestation.json()["attestationToken"]
    registered = await gate_http.post(
        "/v1/auth/registrations",
        json={
            "email": email,
            "attestationToken": token,
            "challengeId": challenge["challengeId"],
            "credential": payload.credential,
        },
    )
    assert registered.status_code == 201, registered.text
    session = registered.json()
    headers = {"Authorization": f"Bearer {session['accessToken']}"}

    devices = await gate_http.get("/v1/users/me/passkeys", headers=headers)
    assert devices.status_code == 200, devices.text
    items = devices.json()["items"]
    assert len(items) == 1
    assert items[0]["transports"] == "internal"
    assert items[0]["lastUsedAt"] == items[0]["createdAt"]

    sign_in = await gate_http.post(
        "/v1/auth/sign-in-options", json={"email": email}
    )
    assert sign_in.status_code == 200, sign_in.text
    sign_in_challenge = sign_in.json()
    assertion = webauthn.assertion_payload(
        challenge=sign_in_challenge["publicKey"]["challenge"],
        key=payload.key,
        credential_id=payload.credential_id,
        sign_count=1,
    )
    signed_in = await gate_http.post(
        "/v1/auth/sessions",
        json={
            "challengeId": sign_in_challenge["challengeId"],
            "credential": assertion,
        },
    )
    assert signed_in.status_code == 201, signed_in.text
    new_headers = {"Authorization": f"Bearer {signed_in.json()['accessToken']}"}

    devices = await gate_http.get("/v1/users/me/passkeys", headers=new_headers)
    credential = devices.json()["items"][0]
    # C-001 keeps credentialId, publicKey, and signatureCounter server-side; the
    # owner-visible proof of the assertion is the advanced last-used time.
    assert credential["lastUsedAt"] > items[0]["createdAt"]

    # The counter is monotonic; a replayed assertion cannot reuse it.
    replay_challenge = (await gate_http.post(
        "/v1/auth/sign-in-options", json={"email": email}
    )).json()
    replay = webauthn.assertion_payload(
        challenge=replay_challenge["publicKey"]["challenge"],
        key=payload.key,
        credential_id=payload.credential_id,
        sign_count=1,
    )
    rejected = await gate_http.post(
        "/v1/auth/sessions",
        json={"challengeId": replay_challenge["challengeId"], "credential": replay},
    )
    assert rejected.status_code == 401


async def test_sessions_follow_the_declared_lifetimes(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    """NFR-019: 30-minute access and 30-day refresh, rotated on refresh."""
    owner = await gate.create_owner(gate_http, gate_redis, label="session")
    owned_emails.append(owner.email)
    access_digest = hashlib.sha256(owner.token.encode()).hexdigest()
    access_ttl = await gate_redis.ttl(f"session:{access_digest}")
    assert 1_700 <= access_ttl <= 1_800

    refresh_digest = hashlib.sha256(owner.session["refreshToken"].encode()).hexdigest()
    refresh_ttl = await gate_redis.ttl(f"auth:refresh:{refresh_digest}")
    assert 30 * 86_400 - 60 <= refresh_ttl <= 30 * 86_400

    rotated = await gate_http.post(
        "/v1/auth/refresh", json={"refreshToken": owner.session["refreshToken"]}
    )
    assert rotated.status_code == 200, rotated.text
    assert rotated.json()["accessToken"] != owner.token

    replay = await gate_http.post(
        "/v1/auth/refresh", json={"refreshToken": owner.session["refreshToken"]}
    )
    assert replay.status_code == 401

    headers = {"Authorization": f"Bearer {rotated.json()['accessToken']}"}
    signed_out = await gate_http.post("/v1/auth/sign-out", headers=headers)
    assert signed_out.status_code == 204, signed_out.text
    after = await gate_http.get("/v1/users/me", headers=headers)
    assert after.status_code == 401


async def test_public_auth_routes_are_rate_limited(
    gate_http: httpx.AsyncClient, gate_redis
) -> None:
    """NFR-018/019: the public routes throttle per address before lookup."""
    email = gate.unique_email("ratelimit")
    statuses = []
    for _ in range(6):
        response = await gate_http.post(
            "/v1/auth/email-codes", json={"email": email, "purpose": "sign_in"}
        )
        statuses.append(response.status_code)
        if response.status_code == 429:
            assert int(response.headers["retry-after"]) >= 1
    # The route throttles before it reaches the mail transport. With SMTP
    # configured the first five answer 202; in the Compose CI job without SMTP
    # they answer 503 and the sixth still answers 429.
    assert all(status in {202, 503} for status in statuses[:5])
    assert statuses[-1] == 429
