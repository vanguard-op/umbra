"""WebAuthn payload construction for the gate's passkey acceptance test (NFR-013).

The test must send a real attestation and a real assertion: the server verifies
the RP hash, origin, challenge, COSE key, and ES256 signature. These helpers
build the same structures a browser authenticator produces; they never bypass
the verifier.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

RP_ID = "localhost"
ORIGIN = "http://localhost:3000"


def cbor(value):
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
        return header(0, value) if value >= 0 else header(1, -1 - value)
    if isinstance(value, bytes):
        return header(2, len(value)) + value
    if isinstance(value, str):
        encoded = value.encode("utf-8")
        return header(3, len(encoded)) + encoded
    if isinstance(value, list):
        return header(4, len(value)) + b"".join(cbor(item) for item in value)
    if isinstance(value, dict):
        return header(5, len(value)) + b"".join(
            cbor(key) + cbor(item) for key, item in value.items()
        )
    raise TypeError(f"cannot encode {type(value)!r}")


def b64url(value: bytes) -> str:
    import base64

    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def client_data(kind: str, challenge: str, *, origin: str = ORIGIN) -> bytes:
    return json.dumps(
        {"type": kind, "challenge": challenge, "origin": origin, "crossOrigin": False},
        separators=(",", ":"),
    ).encode("utf-8")


def cose_key(key: ec.EllipticCurvePrivateKey) -> dict:
    numbers = key.public_key().public_numbers()
    return {
        1: 2,
        3: -7,
        -1: 1,
        -2: numbers.x.to_bytes(32, "big"),
        -3: numbers.y.to_bytes(32, "big"),
    }


def auth_data(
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


@dataclass
class RegistrationPayload:
    key: ec.EllipticCurvePrivateKey
    credential_id: bytes
    credential: dict


def registration_payload(
    challenge: str, *, credential_id: bytes | None = None
) -> RegistrationPayload:
    key = ec.generate_private_key(ec.SECP256R1())
    if credential_id is None:
        import secrets

        credential_id = b"gate-" + secrets.token_hex(12).encode("ascii")
    attested = cbor(
        {
            "fmt": "none",
            "attStmt": {},
            "authData": auth_data(
                credential_id=credential_id,
                cose=cbor(cose_key(key)),
                flags=0x41,
                sign_count=0,
            ),
        }
    )
    return RegistrationPayload(
        key=key,
        credential_id=credential_id,
        credential={
            "id": b64url(credential_id),
            "rawId": b64url(credential_id),
            "type": "public-key",
            "transports": ["internal"],
            "response": {
                "clientDataJSON": b64url(client_data("webauthn.create", challenge)),
                "attestationObject": b64url(attested),
            },
        },
    )


def assertion_payload(
    *,
    challenge: str,
    key: ec.EllipticCurvePrivateKey,
    credential_id: bytes,
    sign_count: int,
    origin: str = ORIGIN,
    rp_id: str = RP_ID,
) -> dict:
    data = auth_data(credential_id=None, cose=None, flags=0x01, sign_count=sign_count, rp_id=rp_id)
    challenge_bytes = client_data("webauthn.get", challenge, origin=origin)
    signature = key.sign(
        data + hashlib.sha256(challenge_bytes).digest(), ec.ECDSA(hashes.SHA256())
    )
    return {
        "id": b64url(credential_id),
        "rawId": b64url(credential_id),
        "type": "public-key",
        "response": {
            "clientDataJSON": b64url(challenge_bytes),
            "authenticatorData": b64url(data),
            "signature": b64url(signature),
        },
    }
