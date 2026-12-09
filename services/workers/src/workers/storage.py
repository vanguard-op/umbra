"""S3-compatible object storage for the account purge (NFR-038).

A deleted account's profile photo lives in the object store under the per-owner
key the identity service wrote, so removing the account means removing that
object as well as the row (NFR-031, NFR-038). The worker signs a single DELETE
with AWS Signature Version 4 over the HTTP client the worker already ships,
rather than adding a provider SDK. A missing object is success: the purge is
idempotent and a retry after a partial run must not fail because the first
attempt already removed the bytes.
"""

from __future__ import annotations

import hashlib
import hmac
from collections.abc import Callable
from datetime import UTC, datetime
from urllib.parse import quote, urlparse

import httpx

from workers.config import Settings

_ALGORITHM = "AWS4-HMAC-SHA256"
_SERVICE = "s3"


def _sha256_hex(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _hmac(key: bytes, message: str) -> bytes:
    return hmac.new(key, message.encode("utf-8"), hashlib.sha256).digest()


class S3PhotoStore:
    """Delete profile-photo objects from an S3-compatible endpoint."""

    def __init__(
        self,
        *,
        endpoint_url: str,
        region: str,
        bucket: str,
        access_key_id: str,
        secret_access_key: str,
        force_path_style: bool = True,
        clock: Callable[[], datetime] | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        parsed = urlparse(endpoint_url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("S3_ENDPOINT_URL must be an http or https URL with a host")
        self._endpoint = parsed
        self._region = region
        self._bucket = bucket
        self._access_key_id = access_key_id
        self._secret_access_key = secret_access_key
        self._force_path_style = force_path_style
        self._clock = clock or (lambda: datetime.now(UTC))
        self._transport = transport

    @classmethod
    def from_settings(cls, settings: Settings) -> S3PhotoStore | None:
        """Build the store when the deployment configured one, else ``None``."""
        if (
            settings.s3_endpoint_url is None
            or settings.s3_bucket is None
            or settings.s3_access_key_id is None
            or settings.s3_secret_access_key is None
        ):
            return None
        return cls(
            endpoint_url=settings.s3_endpoint_url,
            region=settings.s3_region,
            bucket=settings.s3_bucket,
            access_key_id=settings.s3_access_key_id.get_secret_value(),
            secret_access_key=settings.s3_secret_access_key.get_secret_value(),
            force_path_style=settings.s3_force_path_style,
        )

    async def delete(self, key: str) -> None:
        """Delete one object; a 404 means the purge already happened."""
        url, headers = self._signature_headers("DELETE", key)
        try:
            async with httpx.AsyncClient(timeout=10.0, transport=self._transport) as client:
                response = await client.delete(url, headers=headers)
        except httpx.HTTPError as exc:
            raise OSError("the object store did not answer") from exc
        if response.status_code == 404:
            return
        if response.status_code >= 400:
            raise OSError("the object store rejected the deletion")

    def _url_and_host(self, key: str) -> tuple[str, str]:
        encoded_key = quote(key, safe="/-_.~")
        scheme = self._endpoint.scheme
        host = self._endpoint.netloc
        if self._force_path_style:
            path = f"/{self._bucket}/{encoded_key}"
            return f"{scheme}://{host}{path}", host
        virtual_host = f"{self._bucket}.{self._endpoint.hostname}"
        port = f":{self._endpoint.port}" if self._endpoint.port else ""
        return f"{scheme}://{virtual_host}{port}/{encoded_key}", f"{virtual_host}{port}"

    def _signature_headers(self, method: str, key: str) -> tuple[str, dict[str, str]]:
        url, host = self._url_and_host(key)
        now = self._clock()
        amz_date = now.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = now.strftime("%Y%m%d")
        payload_hash = _sha256_hex(b"")

        headers = {
            "host": host,
            "x-amz-content-sha256": payload_hash,
            "x-amz-date": amz_date,
        }

        signed_headers = ";".join(sorted(headers))
        canonical_headers = "".join(f"{name}:{headers[name]}\n" for name in sorted(headers))
        canonical_request = "\n".join(
            [
                method,
                urlparse(url).path,
                "",
                canonical_headers,
                signed_headers,
                payload_hash,
            ]
        )
        credential_scope = f"{date_stamp}/{self._region}/{_SERVICE}/aws4_request"
        string_to_sign = "\n".join(
            [
                _ALGORITHM,
                amz_date,
                credential_scope,
                _sha256_hex(canonical_request.encode("utf-8")),
            ]
        )
        signing_key = self._signing_key(date_stamp)
        signature = hmac.new(
            signing_key, string_to_sign.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        headers["authorization"] = (
            f"{_ALGORITHM} Credential={self._access_key_id}/{credential_scope}, "
            f"SignedHeaders={signed_headers}, Signature={signature}"
        )
        return url, headers

    def _signing_key(self, date_stamp: str) -> bytes:
        date_key = _hmac(f"AWS4{self._secret_access_key}".encode(), date_stamp)
        region_key = _hmac(date_key, self._region)
        service_key = _hmac(region_key, _SERVICE)
        return _hmac(service_key, "aws4_request")


__all__ = ["S3PhotoStore"]
