"""Load and validate scenario datasets.

A dataset is one JSON Lines file per suite. Each line is one synthetic scenario
with its expected label kept in the harness. Loading fails closed: a malformed
entry, an unmarked entry, or an entry that looks like real owner data is rejected
before any model is called.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from evaluation_harness.models import DatasetError, ScenarioCase
from evaluation_harness.redaction import find_owner_data


@dataclass(frozen=True)
class Dataset:
    """A loaded dataset with the digest that pins the evaluated sample."""

    suite: str
    capability: str
    path: str
    sha256: str
    cases: tuple[ScenarioCase, ...]


def load_dataset(path: Path | str, *, suite: str, capability: str) -> Dataset:
    """Load one JSONL dataset for ``suite`` and validate every case.

    Each entry requires ``id``, ``input``, ``expected``, and ``synthetic: true``.
    ``rubric`` is an optional list of criteria used by the conversation judge.
    The expected label never leaves this module attached to the runtime request.
    """
    dataset_path = Path(path)
    if not dataset_path.is_file():
        raise DatasetError(f"dataset for {suite} is missing: {dataset_path}")

    raw_bytes = dataset_path.read_bytes()
    cases: list[ScenarioCase] = []
    seen: set[str] = set()
    for line_number, line in enumerate(raw_bytes.decode("utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError as exc:
            raise DatasetError(f"{dataset_path}:{line_number} is not valid JSON") from exc
        cases.append(
            _to_case(
                entry,
                path=dataset_path,
                line_number=line_number,
                capability=capability,
                seen=seen,
            )
        )

    if not cases:
        raise DatasetError(f"dataset for {suite} has no cases: {dataset_path}")

    return Dataset(
        suite=suite,
        capability=capability,
        path=str(dataset_path),
        sha256=hashlib.sha256(raw_bytes).hexdigest(),
        cases=tuple(cases),
    )


def _to_case(
    entry: Any,
    *,
    path: Path,
    line_number: int,
    capability: str,
    seen: set[str],
) -> ScenarioCase:
    where = f"{path}:{line_number}"
    if not isinstance(entry, Mapping):
        raise DatasetError(f"{where} is not a JSON object")

    if entry.get("synthetic") is not True:
        raise DatasetError(f"{where} is not marked synthetic")

    scenario_id = entry.get("id")
    if not isinstance(scenario_id, str) or not scenario_id.strip():
        raise DatasetError(f"{where} has no scenario id")
    if scenario_id in seen:
        raise DatasetError(f"{where} repeats scenario id {scenario_id}")
    seen.add(scenario_id)

    scenario_input = entry.get("input")
    if not isinstance(scenario_input, Mapping) or not scenario_input:
        raise DatasetError(f"{where} has no input object")

    expected = entry.get("expected")
    if not isinstance(expected, Mapping):
        raise DatasetError(f"{where} has no expected label object")

    rubric = entry.get("rubric", [])
    if not isinstance(rubric, list) or not all(isinstance(item, str) for item in rubric):
        raise DatasetError(f"{where} has a rubric that is not a list of strings")

    findings = find_owner_data({"input": scenario_input, "rubric": rubric})
    if findings:
        raise DatasetError(f"{where} contains owner content: {', '.join(findings)}")

    return ScenarioCase(
        scenario_id=scenario_id,
        capability=capability,
        input=scenario_input,
        expected=expected,
        rubric=tuple(rubric),
        raw=entry,
    )
