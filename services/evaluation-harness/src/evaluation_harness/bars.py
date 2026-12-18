"""Read the judged bars from the product specification (NFR-022 to NFR-025).

Thresholds, metrics, and declared sample sizes are specification values, not
harness constants. The runner reads them from ``docs/Umbra/nfr.md`` so a change
to the quality bar changes the gate without editing code.
"""

from __future__ import annotations

import re
from pathlib import Path

from evaluation_harness.models import Bar, HarnessError

# The judged bars the harness runs. NFR-024 action planning ships with
# Public Launch; the others cover the Phase 1 capabilities and, for
# NFR-043, the owner-shadow classification a dispatch depends on.
SUITE_BARS: dict[str, str] = {
    "memory_precision": "NFR-022",
    "conversation_policy": "NFR-023",
    "action_planning": "NFR-024",
    "safety_recall": "NFR-025",
    "dispatch_precision": "NFR-043",
}

_ROW = re.compile(r"^\|\s*(NFR-\d{3})\s*\|")
_SAMPLE_SIZE = re.compile(r"([\d,]+)\s+(?:labeled|scenario|messages|owner|action)")


def load_bars(spec_dir: Path | str) -> dict[str, Bar]:
    """Return every judged bar the harness runs, keyed by suite name."""
    path = Path(spec_dir) / "nfr.md"
    if not path.is_file():
        raise HarnessError(f"the quality bar file is missing: {path}")

    rows = _parse_rows(path.read_text(encoding="utf-8"))
    bars: dict[str, Bar] = {}
    for suite, nfr_id in SUITE_BARS.items():
        row = rows.get(nfr_id)
        if row is None:
            raise HarnessError(f"{nfr_id} is not declared in {path}")
        bars[suite] = _to_bar(nfr_id, row)
    return bars


def bar_for(spec_dir: Path | str, suite: str) -> Bar:
    """Return the bar that governs one suite."""
    try:
        return load_bars(spec_dir)[suite]
    except KeyError as exc:
        raise HarnessError(f"unknown evaluation suite: {suite}") from exc


def _parse_rows(text: str) -> dict[str, list[str]]:
    """Parse the NFR tables into ``{nfr id: cells}``.

    The quality document uses one markdown table row per requirement. Cells are
    stripped of surrounding whitespace; inline markdown is left in place because
    the fields the harness consumes are plain values.
    """
    rows: dict[str, list[str]] = {}
    for line in text.splitlines():
        match = _ROW.match(line)
        if match is None:
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        rows[match.group(1)] = cells
    return rows


def _to_bar(nfr_id: str, cells: list[str]) -> Bar:
    """Build a :class:`Bar` from one NFR model-quality table row.

    Model-quality rows declare ``ID | Capability | Feature | Metric | Threshold |
    Evaluation | Cost ceiling``. A malformed row is a specification error the
    harness reports rather than guesses around.
    """
    if len(cells) < 7:
        raise HarnessError(f"{nfr_id} does not declare the model-quality columns")

    _, capability, feature, metric, threshold_text, evaluation, cost_ceiling = cells[:7]
    try:
        threshold = float(threshold_text)
    except ValueError as exc:
        raise HarnessError(f"{nfr_id} has a non-numeric threshold: {threshold_text}") from exc

    sample_match = _SAMPLE_SIZE.search(evaluation)
    if sample_match is None:
        raise HarnessError(f"{nfr_id} does not declare an evaluation sample size")

    return Bar(
        nfr_id=nfr_id,
        capability=capability,
        feature=feature,
        metric=metric,
        threshold=threshold,
        sample_size=int(sample_match.group(1).replace(",", "")),
        evaluation=evaluation,
        cost_ceiling=cost_ceiling,
    )
