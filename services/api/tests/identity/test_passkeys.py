"""WebAuthn credential verification (NFR-013, FEAT-001).

The tests craft real attestation and assertion payloads with a P-256 key, so the
verifier is exercised end to end: CBOR decoding, RP and origin checks, the
challenge, the signature, and the signature counter.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

from app.identity.passkeys import (
    PasskeyError,
    StoredCredential,
    WebAuthnPasskeyService,
    b64url_encode,
)


class MemoryPasskeyDirectory:
    """The stored-credential boundary, in memory for the verifier tests."""

    def __init__(self) -> None:
        self.rows: dict[str, StoredCredential] = {}

    async def save(self, credential: StoredCredential) -> None:
        self.rows[credential.credential_id] = credential

    async def get(self, credential_id: str) -> StoredCredential | None:
        return self.rows.get(credential_id)

    async def record_assertion(
        self, credential_id: str, *, sign_count: int, used_at: datetime
    ) -> None:
        credential = self.rows.get(credential_id)
        if credential is not None:
            self.rows[credential_id] = replace(
                credential, sign_count=sign_count, last_used_at=used_at
            )

    async def delete_for_user(self, user_id: str) -> None:
        self.rows = {
            key: value
            for key, value in self.rows.items()
            if value.user_id != user_id
        }

RP_ID = "localhost"
ORIGIN = "https://app.example"


def _cbor(value):
    """Encode the definite-length CBOR subset WebAuthn payloads use."""

    def header(major: int, length: int) -> bytes:
        if length < 24:
            return bytes([(major << 5) | length])
        if length < 256:
            return bytes([(major << 5) | 24, length])
        if length < 65536:
            return bytes([(major << 5) | 25]) + length.to_bytes(2, "big")
        return bytes([(major << 5) | 26]) + length.to_bytes(4, "big")

    if isinstance(value, bool):
        return b"\xf5" if value else b"\xf4"
    if isinstance(value, int):
        if value >= 0:
            return header(0, value)
        return header(1, -1 - value)
    if isinstance(value, bytes):
        return header(2, len(value)) + value
    if isinstance(value, str):
        encoded = value.encode("utf-8")
        return header(3, len(encoded)) + encoded
    if isinstance(value, list):
        return header(4, len(value)) + b"".join(_cbor(item) for item in value)
    if isinstance(value, dict):
        return header(5, len(value)) + b"".join(
            _cbor(key) + _cbor(item) for key, item in value.items()
        )
    raise TypeError(f"cannot encode {type(value)!r}")


def _client_data(kind: str, challenge: str, *, origin: str = ORIGIN) -> bytes:
    return json.dumps(
        {"type": kind, "challenge": challenge, "origin": origin, "crossOrigin": False}
    ).encode()


def _cose_key(private_key: ec.EllipticCurvePrivateKey) -> dict:
    numbers = private_key.public_key().public_numbers()
    return {
        1: 2,
        3: -7,
        -1: 1,
        -2: numbers.x.to_bytes(32, "big"),
        -3: numbers.y.to_bytes(32, "big"),
    }


def _auth_data(
    *,
    credential_id: bytes | None,
    cose: bytes | None,
    flags: int,
    sign_count: int,
    rp_id: str = RP_ID,
) -> bytes:
    data = (
        hashlib.sha256(rp_id.encode()).digest()
        + bytes([flags])
        + sign_count.to_bytes(4, "big")
    )
    if credential_id is not None and cose is not None:
        data += b"\x00" * 16 + len(credential_id).to_bytes(2, "big") + credential_id + cose
    return data


@pytest.fixture
def directory():
    return MemoryPasskeyDirectory()


@pytest.fixture
def service(fake_redis, directory):
    return WebAuthnPasskeyService(
        fake_redis,
        rp_id=RP_ID,
        rp_name="Umbra",
        allowed_origins=(ORIGIN,),
        challenge_ttl_seconds=300,
        directory=directory,
    )


def _register(service, email: str = "dana@example.com"):
    key = ec.generate_private_key(ec.SECP256R1())
    challenge = asyncio.run(service.registration_options(email))
    credential_id = b"credential-1234567890"
    cose = _cbor(_cose_key(key))
    attestation = _cbor(
        {
            "fmt": "none",
            "attStmt": {},
            "authData": _auth_data(
                credential_id=credential_id,
                cose=cose,
                flags=0x41,
                sign_count=0,
            ),
        }
    )
    client_data = _client_data("webauthn.create", challenge.public_key["challenge"])
    credential = {
        "id": b64url_encode(credential_id),
        "rawId": b64url_encode(credential_id),
        "type": "public-key",
        "response": {
            "clientDataJSON": b64url_encode(client_data),
            "attestationObject": b64url_encode(attestation),
        },
    }
    return key, credential_id, challenge, credential


def _verify_registration(service, challenge, credential, email: str = "dana@example.com"):
    return asyncio.run(
        service.verify_registration(
            email=email,
            challenge_id=challenge.challenge_id,
            credential=credential,
        )
    )


def _assertion(
    service,
    key,
    credential_id,
    user_id: str = "user-1",
    *,
    origin: str = ORIGIN,
    sign_count: int = 1,
    rp_id: str = RP_ID,
):
    challenge = asyncio.run(service.sign_in_options("dana@example.com"))
    auth_data = _auth_data(
        credential_id=None,
        cose=None,
        flags=0x01,
        sign_count=sign_count,
        rp_id=rp_id,
    )
    client_data = _client_data("webauthn.get", challenge.public_key["challenge"], origin=origin)
    signature = key.sign(
        auth_data + hashlib.sha256(client_data).digest(), ec.ECDSA(hashes.SHA256())
    )
    credential = {
        "id": b64url_encode(credential_id),
        "rawId": b64url_encode(credential_id),
        "type": "public-key",
        "response": {
            "clientDataJSON": b64url_encode(client_data),
            "authenticatorData": b64url_encode(auth_data),
            "signature": b64url_encode(signature),
        },
    }
    return asyncio.run(
        service.verify_assertion(challenge_id=challenge.challenge_id, credential=credential)
    )


def test_registration_options_declare_a_discoverable_credential(service):
    challenge = asyncio.run(service.registration_options("Dana@Example.com"))

    assert challenge.public_key["rp"] == {"name": "Umbra", "id": RP_ID}
    assert challenge.public_key["user"]["name"] == "dana@example.com"
    assert challenge.public_key["attestation"] == "none"
    assert challenge.public_key["authenticatorSelection"]["residentKey"] == "required"
    algorithms = {item["alg"] for item in challenge.public_key["pubKeyCredParams"]}
    assert {-7, -257, -8} <= algorithms
    assert challenge.expires_at > datetime.now(UTC)


def test_sign_in_options_are_silent_about_the_account(service):
    challenge = asyncio.run(service.sign_in_options("nobody@example.com"))

    assert challenge.public_key["allowCredentials"] == []
    assert challenge.public_key["rpId"] == RP_ID


def test_registration_stores_a_verifiable_credential(service, directory):
    key, credential_id, challenge, credential = _register(service)

    verified = _verify_registration(service, challenge, credential)
    asyncio.run(service.register_credential(user_id="user-1", verified=verified))

    assert verified.credential_id == b64url_encode(credential_id)
    stored = asyncio.run(directory.get(verified.credential_id))
    assert stored is not None
    assert stored.user_id == "user-1"

    result = _assertion(service, key, credential_id)
    assert result.user_id == "user-1"
    assert result.sign_count == 1


def test_a_challenge_is_single_use(service):
    _key, _credential_id, challenge, credential = _register(service)
    _verify_registration(service, challenge, credential)

    with pytest.raises(PasskeyError):
        _verify_registration(service, challenge, credential)


def test_wrong_origin_is_refused(service):
    _key, _credential_id, challenge, credential = _register(service)
    client_data = _client_data(
        "webauthn.create",
        challenge.public_key["challenge"],
        origin="https://evil.example",
    )
    credential["response"]["clientDataJSON"] = b64url_encode(client_data)

    with pytest.raises(PasskeyError):
        _verify_registration(service, challenge, credential)


def test_wrong_challenge_is_refused(service):
    _key, _credential_id, challenge, credential = _register(service)
    client_data = _client_data("webauthn.create", b64url_encode(b"different"))
    credential["response"]["clientDataJSON"] = b64url_encode(client_data)

    with pytest.raises(PasskeyError):
        _verify_registration(service, challenge, credential)


def test_expired_challenge_is_refused(fake_redis, directory):
    now = [datetime(2026, 1, 1, tzinfo=UTC)]
    service = WebAuthnPasskeyService(
        fake_redis,
        rp_id=RP_ID,
        rp_name="Umbra",
        allowed_origins=(ORIGIN,),
        challenge_ttl_seconds=60,
        directory=directory,
        clock=lambda: now[0],
    )
    _key, _credential_id, challenge, credential = _register(service)
    now[0] = now[0] + timedelta(seconds=61)

    with pytest.raises(PasskeyError):
        _verify_registration(service, challenge, credential)


def test_assertion_from_another_relying_party_is_refused(service, directory):
    key, credential_id, challenge, credential = _register(service)
    verified = _verify_registration(service, challenge, credential)
    asyncio.run(service.register_credential(user_id="user-1", verified=verified))

    with pytest.raises(PasskeyError):
        _assertion(service, key, credential_id, rp_id="other.example")


def test_bad_signature_is_refused(service):
    _key, credential_id, challenge, credential = _register(service)
    verified = _verify_registration(service, challenge, credential)
    asyncio.run(service.register_credential(user_id="user-1", verified=verified))

    sign_in = asyncio.run(service.sign_in_options("dana@example.com"))
    auth_data = _auth_data(credential_id=None, cose=None, flags=0x01, sign_count=1)
    client_data = _client_data("webauthn.get", sign_in.public_key["challenge"])
    forged = {
        "id": b64url_encode(credential_id),
        "rawId": b64url_encode(credential_id),
        "type": "public-key",
        "response": {
            "clientDataJSON": b64url_encode(client_data),
            "authenticatorData": b64url_encode(auth_data),
            "signature": b64url_encode(b"not-a-signature"),
        },
    }

    with pytest.raises(PasskeyError):
        asyncio.run(
            service.verify_assertion(
                challenge_id=sign_in.challenge_id, credential=forged
            )
        )


def test_unknown_credential_is_refused(service):
    challenge = asyncio.run(service.sign_in_options("dana@example.com"))
    credential = {
        "id": "unknown",
        "rawId": "unknown",
        "type": "public-key",
        "response": {},
    }

    with pytest.raises(PasskeyError):
        asyncio.run(
            service.verify_assertion(
                challenge_id=challenge.challenge_id, credential=credential
            )
        )


def test_counter_regression_is_refused(service, directory):
    key, credential_id, challenge, credential = _register(service)
    verified = _verify_registration(service, challenge, credential)
    asyncio.run(service.register_credential(user_id="user-1", verified=verified))
    asyncio.run(
        directory.record_assertion(
            b64url_encode(credential_id),
            sign_count=5,
            used_at=datetime.now(UTC),
        )
    )

    with pytest.raises(PasskeyError):
        _assertion(service, key, credential_id, sign_count=2)


def test_sign_in_advances_the_counter_and_last_used_time(service, directory):
    key, credential_id, challenge, credential = _register(service)
    verified = _verify_registration(service, challenge, credential)
    asyncio.run(service.register_credential(user_id="user-1", verified=verified))
    stored_id = b64url_encode(credential_id)
    registered_at = asyncio.run(directory.get(stored_id)).last_used_at

    _assertion(service, key, credential_id, sign_count=7)

    stored = asyncio.run(directory.get(stored_id))
    assert stored is not None
    assert stored.sign_count == 7
    assert stored.last_used_at >= registered_at


def test_directory_round_trips_a_credential(directory):
    created_at = datetime(2026, 1, 1, tzinfo=UTC)
    stored = StoredCredential(
        credential_id="credential-1",
        user_id="user-1",
        public_key=b"\x01\x02",
        sign_count=0,
        transports=("internal",),
        created_at=created_at,
        last_used_at=created_at,
    )
    asyncio.run(directory.save(stored))

    assert asyncio.run(directory.get("credential-1")) == stored
    used_at = created_at + timedelta(minutes=5)
    asyncio.run(
        directory.record_assertion("credential-1", sign_count=4, used_at=used_at)
    )
    updated = asyncio.run(directory.get("credential-1"))
    assert updated is not None
    assert updated.sign_count == 4
    assert updated.last_used_at == used_at
    assert updated.user_id == "user-1"
