"""Structured logging keeps content and credentials out of every record."""

from __future__ import annotations

import json
import logging

from model_gateway.telemetry import (
    JsonFormatter,
    reset_request_context,
    set_request_context,
)


def _record() -> logging.LogRecord:
    return logging.LogRecord(
        name="model_gateway.usage",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="model call completed",
        args=(),
        exc_info=None,
    )


def test_disallowed_extras_are_dropped_from_the_json_record() -> None:
    record = _record()
    record.capability = "generation"
    record.modelVersion = "pin-v1"
    record.inputTokens = 10
    record.costMicros = 20
    # These fields must never reach a log sink even if a caller adds them.
    record.text = "owner message content"
    record.content = "memory content"
    record.vector = [0.1, 0.2]
    record.prompt = "prompt text"
    record.api_key = "secret"

    payload = json.loads(JsonFormatter().format(record))

    assert payload["capability"] == "generation"
    assert payload["modelVersion"] == "pin-v1"
    assert payload["inputTokens"] == 10
    assert payload["costMicros"] == 20
    for forbidden in ("text", "content", "vector", "prompt", "api_key"):
        assert forbidden not in payload


def test_request_context_is_attached_to_the_record() -> None:
    tokens = set_request_context("request-1", "correlation-1")
    try:
        payload = json.loads(JsonFormatter().format(_record()))
    finally:
        reset_request_context(tokens)

    assert payload["requestId"] == "request-1"
    assert payload["correlationId"] == "correlation-1"
