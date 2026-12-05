"""Command-line surface for the Umbra Evaluation Harness.

Only the top-level help and version are implemented in this scaffold. Scenario
selection, dataset loading, judging, and release-gate reporting arrive with the
harness implementation tasks.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from evaluation_harness import __version__


def build_parser() -> argparse.ArgumentParser:
    """Build the harness argument parser."""
    parser = argparse.ArgumentParser(
        prog="evaluation-harness",
        description=(
            "Run Umbra's judged regression bars for memory, conversation, action "
            "planning, and safety before a model or prompt change ships."
        ),
    )
    parser.add_argument("--version", action="version", version=__version__)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Print the harness help when invoked without a scenario selection."""
    parser = build_parser()
    parser.parse_args(argv)
    parser.print_help()
    return 0
