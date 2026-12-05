"""C-004 embedding client for the memory service (FEAT-002).

The Model Gateway resolves the pinned provider; the caller composes the typed
content and names the capability and model version (C-004). The remembered
statement and the retrieval query are sensitive content: they are sent only to
the private model gateway and never logged or telemetered.

A typed failure becomes :class:`EmbeddingUnavailable`. The memory service keeps
the memory in the relational store and falls back to recent confirmed memories
for retrieval; a failed embedding never fails an owner's write.
"""

from __future__ import annotations

import math
from typing import Protocol

import httpx


class EmbeddingUnavailable(Exception):
    """The C-004 embedding capability could not answer."""


class Embedder(Protocol):
    """The one embedding operation the memory service needs."""

    async def embed(self, text: str) -> list[float]: ...


class ModelGatewayEmbeddingClient:
    """Embedding calls against the frozen C-004 capability boundary."""

    def __init__(
        self,
        *,
        base_url: str | None,
        model_version: str,
        timeout_seconds: float,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/") if base_url else None
        self._model_version = model_version
        self._timeout = timeout_seconds
        self._transport = transport

    async def embed(self, text: str) -> list[float]:
        """Return the embedding vector for one piece of text.

        Raises:
            EmbeddingUnavailable: the gateway is not configured or the call
                failed, refused, timed out, or returned a shape C-004 does not
                declare.
        """
        if not self._base_url or self._model_version == "unset":
            raise EmbeddingUnavailable("The embedding capability is not configured.")

        payload = {
            "capability": "embedding",
            "modelVersion": self._model_version,
            "input": [{"role": "user", "kind": "text", "text": text}],
        }
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout,
                transport=self._transport,
            ) as client:
                response = await client.post(
                    f"{self._base_url}/internal/v1/capabilities",
                    json=payload,
                )
        except httpx.HTTPError as exc:
            raise EmbeddingUnavailable("The embedding capability did not answer.") from exc

        if response.status_code != 200:
            raise EmbeddingUnavailable("The embedding capability failed.")
        try:
            body = response.json()
            output = body["output"]
            if body.get("capability") != "embedding" or output.get("kind") != "embedding":
                raise ValueError("unexpected capability output")
            dimensions = int(output["dimensions"])
            vector = output["vector"]
        except (KeyError, TypeError, ValueError) as exc:
            raise EmbeddingUnavailable(
                "The embedding capability returned an invalid shape."
            ) from exc
        if (
            not isinstance(vector, list)
            or dimensions < 1
            or len(vector) != dimensions
            or not all(isinstance(value, (int, float)) for value in vector)
        ):
            raise EmbeddingUnavailable("The embedding capability returned an invalid vector.")
        values = [float(value) for value in vector]
        if not all(math.isfinite(value) for value in values):
            raise EmbeddingUnavailable("The embedding capability returned an invalid vector.")
        return values
