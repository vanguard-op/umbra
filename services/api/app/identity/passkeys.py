"""WebAuthn passkey registration and assertion verification (FEAT-001, NFR-013).

The server issues a challenge, verifies the client's credential response against
the challenge and the RP identity, and keeps the credential's public key so later
assertions can be verified without a password. Passkeys are discoverable, so the
sign-in challenge returns no credential list and reveals nothing about whether an
address belongs to an account.

C-001 and ``schema.md`` declare no credential entity. The credential directory is
therefore a private account record in the session cache, keyed by the credential
identifier; it is written only after the attestation verifies and is never exposed
by an API. Record it as a schema gap before the data model is frozen again.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

from cryptography import exceptions as crypto_exceptions
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, padding, rsa
from redis.asyncio import Redis

_CHALLENGE_PREFIX = "auth:webauthn-challenge:"
_CREDENTIAL_PREFIX = "auth:passkey:"
_CHALLENGE_BYTES = 32
_USER_HANDLE_BYTES = 24
_TIMEOUT_MS = 300_000

# Authenticator data flag bits (WebAuthn §6.1).
_FLAG_USER_PRESENT = 0x01
_FLAG_USER_VERIFIED = 0x04
_FLAG_ATTESTED_CREDENTIAL_DATA = 0x40
_FLAG_EXTENSION_DATA = 0x80

# COSE key parameters (RFC 8152).
_COSE_KTY = 1
_COSE_ALG = 3
_COSE_CRV = -1
_COSE_X = -2
_COSE_Y = -3
_COSE_N = -1
_COSE_E = -2
_KTY_OKP = 1
_KTY_EC2 = 2
_KTY_RSA = 3
_ALG_ES256 = -7
_ALG_EDDSA = -8
_ALG_RS256 = -257
_CRV_P256 = 1
_CRV_ED25519 = 6


class PasskeyError(Exception):
    """A credential response did not verify; the message is safe for the client."""


def b64url_encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def b64url_decode(value: str) -> bytes:
    padded = value + "=" * (-len(value) % 4)
    try:
        return base64.urlsafe_b64decode(padded.encode("ascii"))
    except (ValueError, UnicodeEncodeError) as exc:
        raise PasskeyError("The credential is not valid base64url.") from exc


def _decode_cbor(data: bytes, offset: int = 0) -> tuple[Any, int]:
    """Decode one CBOR item; WebAuthn uses a small definite-length subset."""
    if offset >= len(data):
        raise PasskeyError("The credential is truncated.")
    initial = data[offset]
    major = initial >> 5
    additional = initial & 0x1F
    offset += 1

    if additional < 24:
        length = additional
    elif additional == 24:
        length = data[offset]
        offset += 1
    elif additional == 25:
        length = int.from_bytes(data[offset : offset + 2], "big")
        offset += 2
    elif additional == 26:
        length = int.from_bytes(data[offset : offset + 4], "big")
        offset += 4
    elif additional == 27:
        length = int.from_bytes(data[offset : offset + 8], "big")
        offset += 8
    else:
        raise PasskeyError("The credential uses an unsupported CBOR length.")

    if major == 0:
        return length, offset
    if major == 1:
        return -1 - length, offset
    if major == 2:
        end = offset + length
        if end > len(data):
            raise PasskeyError("The credential is truncated.")
        return data[offset:end], end
    if major == 3:
        end = offset + length
        if end > len(data):
            raise PasskeyError("The credential is truncated.")
        try:
            return data[offset:end].decode("utf-8"), end
        except UnicodeDecodeError as exc:
            raise PasskeyError("The credential carries invalid text.") from exc
    if major == 4:
        items: list[Any] = []
        for _ in range(length):
            item, offset = _decode_cbor(data, offset)
            items.append(item)
        return items, offset
    if major == 5:
        mapping: dict[Any, Any] = {}
        for _ in range(length):
            key, offset = _decode_cbor(data, offset)
            value, offset = _decode_cbor(data, offset)
            mapping[key] = value
        return mapping, offset
    if major == 6:
        # The tag number was consumed above; the tagged item follows it.
        return _decode_cbor(data, offset)
    if major == 7:
        if additional == 20:
            return False, offset
        if additional == 21:
            return True, offset
        if additional == 22:
            return None, offset
        if additional == 25:
            return None, offset  # half float, not used by WebAuthn payloads
        if additional == 26:
            return None, offset + 4
        if additional == 27:
            return None, offset + 8
        raise PasskeyError("The credential uses an unsupported CBOR value.")
    raise PasskeyError("The credential uses an unsupported CBOR type.")


@dataclass(frozen=True)
class AuthenticatorData:
    rp_id_hash: bytes
    flags: int
    sign_count: int
    credential_id: bytes | None
    credential_public_key: bytes | None

    @property
    def user_present(self) -> bool:
        return bool(self.flags & _FLAG_USER_PRESENT)

    @property
    def user_verified(self) -> bool:
        return bool(self.flags & _FLAG_USER_VERIFIED)


def _parse_authenticator_data(data: bytes) -> AuthenticatorData:
    if len(data) < 37:
        raise PasskeyError("The authenticator data is incomplete.")
    rp_id_hash = data[:32]
    flags = data[32]
    sign_count = int.from_bytes(data[33:37], "big")
    offset = 37
    credential_id: bytes | None = None
    public_key: bytes | None = None

    if flags & _FLAG_ATTESTED_CREDENTIAL_DATA:
        if len(data) < offset + 18:
            raise PasskeyError("The attested credential data is incomplete.")
        offset += 16  # AAGUID
        credential_length = int.from_bytes(data[offset : offset + 2], "big")
        offset += 2
        end = offset + credential_length
        if end > len(data):
            raise PasskeyError("The credential identifier is truncated.")
        credential_id = data[offset:end]
        offset = end
        _, consumed = _decode_cbor(data, offset)
        public_key = data[offset : offset + consumed]
        offset += consumed

    if flags & _FLAG_EXTENSION_DATA and offset < len(data):
        # Extension data is authenticated by the signature but not needed here.
        _decode_cbor(data, offset)

    return AuthenticatorData(
        rp_id_hash=rp_id_hash,
        flags=flags,
        sign_count=sign_count,
        credential_id=credential_id,
        credential_public_key=public_key,
    )


def _cose_key_public_key(cose: bytes):
    """Build a cryptography public key from a COSE_Key byte string."""
    decoded, _ = _decode_cbor(cose)
    if not isinstance(decoded, dict):
        raise PasskeyError("The credential public key is malformed.")
    kty = decoded.get(_COSE_KTY)
    alg = decoded.get(_COSE_ALG)

    try:
        if kty == _KTY_EC2 and alg == _ALG_ES256 and decoded.get(_COSE_CRV) == _CRV_P256:
            numbers = ec.EllipticCurvePublicNumbers(
                int.from_bytes(decoded[_COSE_X], "big"),
                int.from_bytes(decoded[_COSE_Y], "big"),
                ec.SECP256R1(),
            )
            return numbers.public_key(), "ES256"
        if kty == _KTY_RSA and alg == _ALG_RS256:
            numbers = rsa.RSAPublicNumbers(
                int.from_bytes(decoded[_COSE_N], "big"),
                int.from_bytes(decoded[_COSE_E], "big"),
            )
            return numbers.public_key(), "RS256"
        if kty == _KTY_OKP and alg == _ALG_EDDSA and decoded.get(_COSE_CRV) == _CRV_ED25519:
            return ed25519.Ed25519PublicKey.from_public_bytes(decoded[_COSE_X]), "EdDSA"
    except (KeyError, TypeError, ValueError) as exc:
        raise PasskeyError("The credential public key is malformed.") from exc
    raise PasskeyError("The credential uses an unsupported key algorithm.")


def _verify_signature(cose: bytes, signature: bytes, signed_data: bytes) -> None:
    public_key, algorithm = _cose_key_public_key(cose)
    try:
        if algorithm == "ES256":
            public_key.verify(signature, signed_data, ec.ECDSA(hashes.SHA256()))
        elif algorithm == "RS256":
            public_key.verify(signature, signed_data, padding.PKCS1v15(), hashes.SHA256())
        else:
            public_key.verify(signature, signed_data)
    except crypto_exceptions.InvalidSignature as exc:
        raise PasskeyError("The credential signature is not valid.") from exc


@dataclass(frozen=True)
class Challenge:
    challenge_id: str
    public_key: dict[str, Any]
    expires_at: datetime


@dataclass(frozen=True)
class VerifiedCredential:
    credential_id: str
    public_key: bytes
    sign_count: int
    transports: tuple[str, ...]


@dataclass(frozen=True)
class StoredCredential:
    credential_id: str
    user_id: str
    public_key: bytes
    sign_count: int
    transports: tuple[str, ...]


@dataclass(frozen=True)
class AssertionResult:
    user_id: str
    sign_count: int


class PasskeyDirectory(Protocol):
    async def save(self, credential: StoredCredential) -> None: ...

    async def get(self, credential_id: str) -> StoredCredential | None: ...

    async def update_counter(self, credential_id: str, sign_count: int) -> None: ...


class PasskeyService(Protocol):
    """The WebAuthn operations the account service orchestrates."""

    async def registration_options(self, email: str) -> Challenge: ...

    async def sign_in_options(self, email: str) -> Challenge: ...

    async def verify_registration(
        self, *, email: str, challenge_id: str, credential: dict[str, Any]
    ) -> VerifiedCredential: ...

    async def verify_assertion(
        self, *, challenge_id: str, credential: dict[str, Any]
    ) -> AssertionResult: ...

    async def register_credential(
        self, *, user_id: str, verified: VerifiedCredential
    ) -> None: ...


class RedisPasskeyDirectory:
    """Credential public keys keyed by credential id, held in the session cache."""

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def save(self, credential: StoredCredential) -> None:
        await self._redis.set(
            f"{_CREDENTIAL_PREFIX}{credential.credential_id}",
            json.dumps(
                {
                    "userId": credential.user_id,
                    "publicKey": b64url_encode(credential.public_key),
                    "signCount": credential.sign_count,
                    "transports": list(credential.transports),
                }
            ),
        )

    async def get(self, credential_id: str) -> StoredCredential | None:
        raw = await self._redis.get(f"{_CREDENTIAL_PREFIX}{credential_id}")
        if raw is None:
            return None
        try:
            payload = json.loads(raw)
            return StoredCredential(
                credential_id=credential_id,
                user_id=str(payload["userId"]),
                public_key=b64url_decode(payload["publicKey"]),
                sign_count=int(payload["signCount"]),
                transports=tuple(str(item) for item in payload.get("transports", [])),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise PasskeyError("The stored credential is not readable.") from exc

    async def update_counter(self, credential_id: str, sign_count: int) -> None:
        raw = await self._redis.get(f"{_CREDENTIAL_PREFIX}{credential_id}")
        if raw is None:
            return
        try:
            payload = json.loads(raw)
        except (TypeError, ValueError) as exc:
            raise PasskeyError("The stored credential is not readable.") from exc
        payload["signCount"] = sign_count
        await self._redis.set(
            f"{_CREDENTIAL_PREFIX}{credential_id}",
            json.dumps(payload),
            keepttl=True,
        )


@dataclass(frozen=True)
class _ChallengeRecord:
    challenge: bytes
    purpose: str
    email: str
    user_handle: bytes
    expires_at: datetime


class WebAuthnPasskeyService:
    """Issue challenges, verify credentials, and keep the credential directory."""

    def __init__(
        self,
        redis: Redis,
        *,
        rp_id: str,
        rp_name: str,
        allowed_origins: tuple[str, ...],
        challenge_ttl_seconds: int,
        directory: PasskeyDirectory | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._redis = redis
        self._rp_id = rp_id
        self._rp_name = rp_name
        self._allowed_origins = frozenset(allowed_origins)
        self._challenge_ttl = challenge_ttl_seconds
        self._directory = directory or RedisPasskeyDirectory(redis)
        self._clock = clock or (lambda: datetime.now(UTC))

    async def registration_options(self, email: str) -> Challenge:
        return await self._issue_challenge(email=email, purpose="registration")

    async def sign_in_options(self, email: str) -> Challenge:
        return await self._issue_challenge(email=email, purpose="sign_in")

    async def verify_registration(
        self, *, email: str, challenge_id: str, credential: dict[str, Any]
    ) -> VerifiedCredential:
        record = await self._consume_challenge(challenge_id)
        if record.purpose != "registration":
            raise PasskeyError("The challenge was not issued for registration.")
        if record.email != email.strip().lower():
            raise PasskeyError("The challenge was issued for a different address.")

        response = self._response(credential)
        client_data = self._client_data(response, expected_type="webauthn.create")
        self._require_challenge(client_data, record.challenge)
        self._require_origin(client_data)

        attestation_raw = self._field(response, "attestationObject")
        attestation, _ = _decode_cbor(b64url_decode(attestation_raw))
        if not isinstance(attestation, dict) or not isinstance(attestation.get("authData"), bytes):
            raise PasskeyError("The attestation object is malformed.")
        auth_data = _parse_authenticator_data(attestation["authData"])
        self._require_rp(auth_data)
        if not auth_data.user_present:
            raise PasskeyError("The authenticator did not confirm a user gesture.")
        if auth_data.credential_id is None or auth_data.credential_public_key is None:
            raise PasskeyError("The credential public key is missing.")

        credential_id = b64url_encode(auth_data.credential_id)
        if credential.get("id") and credential["id"] != credential_id:
            raise PasskeyError("The credential identifier does not match its attestation.")
        if credential.get("rawId") and credential["rawId"] != credential_id:
            raise PasskeyError("The credential identifier does not match its attestation.")

        # Validate the key shape now so a broken credential fails at creation.
        _cose_key_public_key(auth_data.credential_public_key)
        transports = tuple(
            str(item) for item in credential.get("transports", []) if isinstance(item, str)
        )
        return VerifiedCredential(
            credential_id=credential_id,
            public_key=auth_data.credential_public_key,
            sign_count=auth_data.sign_count,
            transports=transports,
        )

    async def verify_assertion(
        self, *, challenge_id: str, credential: dict[str, Any]
    ) -> AssertionResult:
        record = await self._consume_challenge(challenge_id)
        if record.purpose != "sign_in":
            raise PasskeyError("The challenge was not issued for sign-in.")

        response = self._response(credential)
        client_data = self._client_data(response, expected_type="webauthn.get")
        self._require_challenge(client_data, record.challenge)
        self._require_origin(client_data)

        credential_id = credential.get("rawId") or credential.get("id")
        if not isinstance(credential_id, str):
            raise PasskeyError("The credential identifier is missing.")
        stored = await self._directory.get(credential_id)
        if stored is None:
            raise PasskeyError("The credential is not registered.")

        auth_data_raw = b64url_decode(self._field(response, "authenticatorData"))
        auth_data = _parse_authenticator_data(auth_data_raw)
        self._require_rp(auth_data)
        if not auth_data.user_present:
            raise PasskeyError("The authenticator did not confirm a user gesture.")

        signature = b64url_decode(self._field(response, "signature"))
        client_data_hash = hashlib.sha256(b64url_decode(self._field(response, "clientDataJSON")))
        _verify_signature(stored.public_key, signature, auth_data_raw + client_data_hash.digest())

        if (
            stored.sign_count
            and auth_data.sign_count
            and auth_data.sign_count <= stored.sign_count
        ):
            raise PasskeyError("The credential counter did not advance.")
        if auth_data.sign_count:
            await self._directory.update_counter(credential_id, auth_data.sign_count)
        return AssertionResult(user_id=stored.user_id, sign_count=auth_data.sign_count)

    async def register_credential(self, *, user_id: str, verified: VerifiedCredential) -> None:
        await self._directory.save(
            StoredCredential(
                credential_id=verified.credential_id,
                user_id=user_id,
                public_key=verified.public_key,
                sign_count=verified.sign_count,
                transports=verified.transports,
            )
        )

    async def _issue_challenge(self, *, email: str, purpose: str) -> Challenge:
        challenge = secrets.token_bytes(_CHALLENGE_BYTES)
        user_handle = secrets.token_bytes(_USER_HANDLE_BYTES)
        challenge_id = secrets.token_urlsafe(24)
        now = self._clock()
        expires_at = now + timedelta(seconds=self._challenge_ttl)
        await self._redis.set(
            f"{_CHALLENGE_PREFIX}{challenge_id}",
            json.dumps(
                {
                    "challenge": b64url_encode(challenge),
                    "purpose": purpose,
                    "email": email.strip().lower(),
                    "userHandle": b64url_encode(user_handle),
                    "expiresAt": expires_at.isoformat(),
                }
            ),
            ex=self._challenge_ttl,
        )

        if purpose == "registration":
            public_key: dict[str, Any] = {
                "challenge": b64url_encode(challenge),
                "rp": {"name": self._rp_name, "id": self._rp_id},
                "user": {
                    "id": b64url_encode(user_handle),
                    "name": email.strip().lower(),
                    "displayName": email.strip().lower(),
                },
                "pubKeyCredParams": [
                    {"type": "public-key", "alg": _ALG_ES256},
                    {"type": "public-key", "alg": _ALG_RS256},
                    {"type": "public-key", "alg": _ALG_EDDSA},
                ],
                "timeout": _TIMEOUT_MS,
                "attestation": "none",
                "authenticatorSelection": {
                    "residentKey": "required",
                    "userVerification": "preferred",
                },
                "excludeCredentials": [],
            }
        else:
            public_key = {
                "challenge": b64url_encode(challenge),
                "rpId": self._rp_id,
                "timeout": _TIMEOUT_MS,
                "userVerification": "preferred",
                # Discoverable credentials keep the challenge silent on whether the
                # address has an account.
                "allowCredentials": [],
            }

        return Challenge(challenge_id=challenge_id, public_key=public_key, expires_at=expires_at)

    async def _consume_challenge(self, challenge_id: str) -> _ChallengeRecord:
        key = f"{_CHALLENGE_PREFIX}{challenge_id}"
        raw = await self._redis.get(key)
        if raw is None:
            raise PasskeyError("The challenge is missing or expired.")
        await self._redis.delete(key)
        try:
            payload = json.loads(raw)
            record = _ChallengeRecord(
                challenge=b64url_decode(payload["challenge"]),
                purpose=str(payload["purpose"]),
                email=str(payload["email"]),
                user_handle=b64url_decode(payload["userHandle"]),
                expires_at=datetime.fromisoformat(payload["expiresAt"]),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise PasskeyError("The challenge is not readable.") from exc
        if record.expires_at <= self._clock():
            raise PasskeyError("The challenge is missing or expired.")
        return record

    @staticmethod
    def _response(credential: dict[str, Any]) -> dict[str, Any]:
        response = credential.get("response")
        if credential.get("type") != "public-key" or not isinstance(response, dict):
            raise PasskeyError("The credential response is malformed.")
        return response

    @staticmethod
    def _field(response: dict[str, Any], name: str) -> str:
        value = response.get(name)
        if not isinstance(value, str) or not value:
            raise PasskeyError("The credential response is missing a field.")
        return value

    def _client_data(self, response: dict[str, Any], *, expected_type: str) -> dict[str, Any]:
        try:
            client_data = json.loads(b64url_decode(self._field(response, "clientDataJSON")))
        except json.JSONDecodeError as exc:
            raise PasskeyError("The client data is malformed.") from exc
        if not isinstance(client_data, dict) or client_data.get("type") != expected_type:
            raise PasskeyError("The client data type is not valid for this operation.")
        return client_data

    @staticmethod
    def _require_challenge(client_data: dict[str, Any], expected: bytes) -> None:
        challenge = client_data.get("challenge")
        if not isinstance(challenge, str) or not hmac.compare_digest(
            b64url_decode(challenge), expected
        ):
            raise PasskeyError("The challenge does not match the request.")

    def _require_origin(self, client_data: dict[str, Any]) -> None:
        origin = client_data.get("origin")
        if not isinstance(origin, str) or origin not in self._allowed_origins:
            raise PasskeyError("The request origin is not allowed.")

    def _require_rp(self, auth_data: AuthenticatorData) -> None:
        expected = hashlib.sha256(self._rp_id.encode()).digest()
        if not hmac.compare_digest(auth_data.rp_id_hash, expected):
            raise PasskeyError("The credential belongs to another relying party.")
