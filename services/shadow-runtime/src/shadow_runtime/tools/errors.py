"""Typed rejections for a tool call that the catalog does not admit.

A rejected call names only the tool and the reason class, never an argument
value, so a malformed or injected plan cannot leak content into a log or an
error payload (FEAT-004, R-008).
"""

from __future__ import annotations

from enum import StrEnum


class ToolRejection(StrEnum):
    """Why the runtime refused one tool call."""

    UNKNOWN_TOOL = "unknown_tool"
    SCHEMA_VERSION_MISMATCH = "schema_version_mismatch"
    INVALID_ARGUMENTS = "invalid_arguments"


class ToolSchemaError(ValueError):
    """An argument object does not match its tool's declared JSON Schema."""


class ToolCallRejected(ValueError):
    """A tool call names an unadmitted tool, version, or argument shape."""

    def __init__(self, reason: ToolRejection, tool: str) -> None:
        self.reason = reason
        self.tool = tool
        super().__init__(f"the tool call was rejected: {reason.value}")
