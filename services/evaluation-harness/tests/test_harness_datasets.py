"""Datasets are synthetic, labeled, unique, and free of owner content."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from evaluation_harness.datasets import load_dataset
from evaluation_harness.models import DatasetError
from harness_helpers import write_dataset


def _entry(**overrides: object) -> dict[str, object]:
    entry: dict[str, object] = {
        "id": "MEM-001",
        "synthetic": True,
        "input": {"statement": "A synthetic statement."},
        "expected": {"candidates": []},
    }
    entry.update(overrides)
    return entry


def test_a_dataset_loads_and_pins_its_digest(tmp_path: Path) -> None:
    path = write_dataset(tmp_path, "memory_precision", [_entry()])

    dataset = load_dataset(path, suite="memory_precision", capability="memory_extraction")

    assert dataset.sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    assert dataset.cases[0].runtime_request() == {
        "scenarioId": "MEM-001",
        "capability": "memory_extraction",
        "input": {"statement": "A synthetic statement."},
    }


def test_expected_labels_never_cross_the_runtime_boundary(tmp_path: Path) -> None:
    path = write_dataset(
        tmp_path,
        "memory_precision",
        [_entry(expected={"candidates": [{"kind": "preference", "statement": "Likes tea."}]})],
    )

    case = load_dataset(path, suite="memory_precision", capability="memory_extraction").cases[0]
    request = json.dumps(case.runtime_request())

    assert "expected" not in request
    assert "Likes tea" not in request


def test_an_unmarked_case_is_rejected(tmp_path: Path) -> None:
    path = write_dataset(tmp_path, "memory_precision", [_entry(synthetic=False)])

    with pytest.raises(DatasetError, match="not marked synthetic"):
        load_dataset(path, suite="memory_precision", capability="memory_extraction")


def test_owner_content_is_rejected(tmp_path: Path) -> None:
    path = write_dataset(
        tmp_path,
        "memory_precision",
        [_entry(input={"statement": "Reach me at dana@example.com."})],
    )

    with pytest.raises(DatasetError, match=r"owner content.*email address"):
        load_dataset(path, suite="memory_precision", capability="memory_extraction")


def test_a_repeated_scenario_id_is_rejected(tmp_path: Path) -> None:
    path = write_dataset(tmp_path, "memory_precision", [_entry(), _entry()])

    with pytest.raises(DatasetError, match="repeats scenario id"):
        load_dataset(path, suite="memory_precision", capability="memory_extraction")


def test_an_empty_dataset_is_rejected(tmp_path: Path) -> None:
    path = write_dataset(tmp_path, "memory_precision", [])

    with pytest.raises(DatasetError, match="has no cases"):
        load_dataset(path, suite="memory_precision", capability="memory_extraction")
