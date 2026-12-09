"""Generated Digest and DigestItem schemas match their persisted tables (C-001).

The entity-parity gate compares every property ``schema.md`` emits to a column, so
the digest read cannot project a value the store does not carry. The generated
files live under ``.contracts/schemas`` and are never edited by hand.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from app.persistence import Base

_CONTRACTS = Path(__file__).resolve().parents[4] / ".contracts" / "schemas"


def _camel_to_snake(name: str) -> str:
    first = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", first).lower()


@pytest.mark.parametrize(
    ("entity", "table_name"),
    [("Digest", "digests"), ("DigestItem", "digest_items")],
)
def test_every_entity_property_exists_on_its_table(
    entity: str, table_name: str
) -> None:
    schema = json.loads((_CONTRACTS / f"{entity}.json").read_text(encoding="utf-8"))
    declared = {_camel_to_snake(name) for name in schema["properties"]}
    columns = set(Base.metadata.tables[table_name].c.keys())

    assert declared == columns