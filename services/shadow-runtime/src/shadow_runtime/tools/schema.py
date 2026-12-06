"""Validation of a tool call's arguments against its versioned JSON Schema.

The shipped schemas use a small, fixed subset of JSON Schema: an object with
declared properties, ``required``, ``additionalProperties: false``, primitive
and array types, ``enum``, length limits, numeric bounds, and a string pattern.
This validator implements exactly that subset so the runtime needs no schema
library at the boundary, and it reports the offending field path without ever
echoing the argument value.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from shadow_runtime.tools.errors import ToolSchemaError

_OBJECT = "object"
_PRIMITIVES = frozenset({"string", "integer", "number", "boolean"})


def validate_arguments(schema: Mapping[str, Any], arguments: Mapping[str, Any]) -> None:
    """Raise ``ToolSchemaError`` when ``arguments`` violates ``schema``."""
    _validate(schema, arguments, "arguments")


def _validate(schema: Mapping[str, Any], value: Any, path: str) -> None:
    expected = schema.get("type")
    if expected is not None:
        _check_type(expected, value, path)

    if "enum" in schema and value not in schema["enum"]:
        raise ToolSchemaError(f"{path} is not one of the declared values")

    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            raise ToolSchemaError(f"{path} is shorter than declared")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            raise ToolSchemaError(f"{path} is longer than declared")
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            raise ToolSchemaError(f"{path} does not match the declared pattern")
        return

    if isinstance(value, list) and schema.get("type") == "array":
        if "minItems" in schema and len(value) < schema["minItems"]:
            raise ToolSchemaError(f"{path} has fewer items than declared")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            raise ToolSchemaError(f"{path} has more items than declared")
        items = schema.get("items")
        if items is not None:
            for index, item in enumerate(value):
                _validate(items, item, f"{path}[{index}]")
        return

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            raise ToolSchemaError(f"{path} is below the declared minimum")
        if "maximum" in schema and value > schema["maximum"]:
            raise ToolSchemaError(f"{path} is above the declared maximum")
        return

    if isinstance(value, Mapping):
        _validate_object(schema, value, path)


def _check_type(expected: str, value: Any, path: str) -> None:
    if expected == _OBJECT:
        if not isinstance(value, Mapping):
            raise ToolSchemaError(f"{path} must be an object")
        return
    if expected == "string":
        if not isinstance(value, str):
            raise ToolSchemaError(f"{path} must be a string")
        return
    if expected == "boolean":
        if not isinstance(value, bool):
            raise ToolSchemaError(f"{path} must be a boolean")
        return
    if expected == "integer":
        if isinstance(value, bool) or not isinstance(value, int):
            raise ToolSchemaError(f"{path} must be an integer")
        return
    if expected == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ToolSchemaError(f"{path} must be a number")
        return
    if expected == "array":
        if not isinstance(value, list):
            raise ToolSchemaError(f"{path} must be an array")
        return
    if expected not in _PRIMITIVES:
        raise ToolSchemaError(f"{path} uses an unsupported schema type")


def _validate_object(schema: Mapping[str, Any], value: Mapping[str, Any], path: str) -> None:
    properties = schema.get("properties", {})
    for name in schema.get("required", ()):
        if name not in value:
            raise ToolSchemaError(f"{path}.{name} is required")
    if schema.get("additionalProperties", True) is False:
        unknown = set(value) - set(properties)
        if unknown:
            raise ToolSchemaError(f"{path} carries an undeclared field")
    for name, subschema in properties.items():
        if name in value:
            _validate(subschema, value[name], f"{path}.{name}")
