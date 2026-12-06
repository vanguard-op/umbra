"""Command-line surface for the Umbra Evaluation Harness.

``run`` executes one or more judged suites against the Shadow Runtime evaluation
hook, writes the regression report, and applies the release gate. ``report``
reprints a saved report. The harness never receives owner data and never opens a
dataset that is not marked synthetic.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from evaluation_harness import __version__
from evaluation_harness.gate import apply_gate
from evaluation_harness.judging import GatewayRubricJudge
from evaluation_harness.models import HarnessError, RunReport
from evaluation_harness.report import load_report, render_report, render_saved_report, write_report
from evaluation_harness.runner import SUITE_NAMES, run_all
from evaluation_harness.runtime import ShadowRuntimeHook

_DEFAULT_OUTPUT = "evaluation-report.json"
_DEFAULT_STATE_DIR = ".evaluation-harness"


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
    commands = parser.add_subparsers(dest="command", required=False)

    run = commands.add_parser("run", help="run one or more scenario suites")
    run.add_argument(
        "--suite",
        action="append",
        choices=[*SUITE_NAMES, "all"],
        help="suite to run; repeat to select several (default: all)",
    )
    run.add_argument(
        "--dataset-dir",
        type=Path,
        default=None,
        help="directory holding one subdirectory per suite with its JSONL dataset",
    )
    run.add_argument(
        "--spec-dir",
        type=Path,
        default=None,
        help="directory holding nfr.md (default: docs/Umbra)",
    )
    run.add_argument(
        "--output",
        type=Path,
        default=Path(_DEFAULT_OUTPUT),
        help=f"report path (default: {_DEFAULT_OUTPUT})",
    )
    run.add_argument(
        "--state-dir",
        type=Path,
        default=Path(_DEFAULT_STATE_DIR),
        help=f"last-passing state directory (default: {_DEFAULT_STATE_DIR})",
    )
    run.add_argument(
        "--gateway-url",
        default=None,
        help="Model Gateway URL for rubric judging (default: MODEL_GATEWAY_URL)",
    )
    run.add_argument(
        "--judge-model",
        default=None,
        help="pinned judge model version (default: EVALUATION_JUDGE_MODEL)",
    )
    run.add_argument(
        "--judge-timeout",
        type=float,
        default=30.0,
        help="seconds allowed for one rubric judgment (default: 30)",
    )

    opencode = commands.add_parser(
        "opencode",
        help="run every suite against the OpenCode DeepSeek pin through a local bridge",
    )
    opencode.add_argument(
        "--provider",
        default="opencode-go",
        help="OpenCode provider (default: opencode-go)",
    )
    opencode.add_argument(
        "--model",
        default="deepseek-v4.1-flash",
        help="OpenCode model id and Model Gateway pin (default: deepseek-v4.1-flash)",
    )
    opencode.add_argument(
        "--dataset-dir",
        type=Path,
        default=None,
        help="directory holding one subdirectory per suite with its JSONL dataset",
    )
    opencode.add_argument(
        "--spec-dir",
        type=Path,
        default=None,
        help="directory holding nfr.md (default: docs/Umbra)",
    )
    opencode.add_argument(
        "--output",
        type=Path,
        default=Path(_DEFAULT_OUTPUT),
        help=f"report path (default: {_DEFAULT_OUTPUT})",
    )
    opencode.add_argument(
        "--state-dir",
        type=Path,
        default=Path(_DEFAULT_STATE_DIR),
        help=f"last-passing state directory (default: {_DEFAULT_STATE_DIR})",
    )
    opencode.add_argument(
        "--timeout",
        type=float,
        default=180.0,
        help="seconds allowed for one model or judge request (default: 180)",
    )

    report = commands.add_parser("report", help="print a saved evaluation report")
    report.add_argument("path", type=Path, help="report JSON path")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return its process exit code."""
    parser = build_parser()
    arguments = parser.parse_args(argv)
    if arguments.command is None:
        parser.print_help()
        return 0

    try:
        if arguments.command == "report":
            print(render_saved_report(load_report(arguments.path)))
            return 0
        if arguments.command == "opencode":
            return _run_opencode(arguments)
        return _run(arguments)
    except HarnessError as exc:
        print(f"evaluation-harness: {exc}", file=sys.stderr)
        return 2


def _run(arguments: argparse.Namespace) -> int:
    suites = _selected_suites(arguments.suite)
    spec_dir = arguments.spec_dir or _default_spec_dir()
    dataset_dir = arguments.dataset_dir or _default_dataset_dir()
    dataset_paths = {suite: _dataset_file(dataset_dir, suite) for suite in suites}
    judge = _build_judge(arguments, suites)

    reports = asyncio.run(
        run_all(
            spec_dir=spec_dir,
            dataset_paths=dataset_paths,
            runtime=ShadowRuntimeHook(),
            judge=judge,
            suites=suites,
        )
    )
    gate = apply_gate(reports, state_dir=arguments.state_dir)
    run_report = RunReport(suites=reports, gate=gate)
    destination = write_report(run_report, arguments.output)
    print(render_report(run_report))
    print(f"\nReport written to {destination}")
    return 0 if run_report.release_ready else 1


def _run_opencode(arguments: argparse.Namespace) -> int:
    """Run the local OpenCode profile with the same defaults as ``run``."""
    from evaluation_harness.profile import ProfileOptions, run_opencode_profile

    options = ProfileOptions(
        spec_dir=arguments.spec_dir or _default_spec_dir(),
        dataset_dir=arguments.dataset_dir or _default_dataset_dir(),
        output=arguments.output,
        state_dir=arguments.state_dir,
        provider=arguments.provider,
        model=arguments.model,
        request_timeout_seconds=arguments.timeout,
    )
    return run_opencode_profile(options)


def _selected_suites(selected: list[str] | None) -> tuple[str, ...]:
    if not selected:
        return SUITE_NAMES
    if "all" in selected:
        return SUITE_NAMES
    return tuple(dict.fromkeys(selected))


_JUDGED_SUITES = frozenset({"memory_precision", "conversation_policy"})


def _build_judge(arguments: argparse.Namespace, suites: Sequence[str]) -> GatewayRubricJudge | None:
    judged = [suite for suite in suites if suite in _JUDGED_SUITES]
    if not judged:
        return None
    gateway_url = arguments.gateway_url or os.environ.get("MODEL_GATEWAY_URL")
    judge_model = arguments.judge_model or os.environ.get("EVALUATION_JUDGE_MODEL")
    if not gateway_url:
        raise HarnessError(
            "the "
            + " and ".join(judged)
            + " suite(s) need --gateway-url or MODEL_GATEWAY_URL for the rubric judge"
        )
    if not judge_model:
        raise HarnessError(
            "the "
            + " and ".join(judged)
            + " suite(s) need --judge-model or EVALUATION_JUDGE_MODEL"
        )
    return GatewayRubricJudge(
        base_url=gateway_url,
        model_version=judge_model,
        timeout_seconds=arguments.judge_timeout,
    )


def _dataset_file(dataset_dir: Path, suite: str) -> Path:
    directory = dataset_dir / suite
    candidates = sorted(directory.glob("*.jsonl")) if directory.is_dir() else []
    if len(candidates) != 1:
        raise HarnessError(
            f"expected exactly one JSONL dataset for {suite} under {directory}, "
            f"found {len(candidates)}"
        )
    return candidates[0]


def _default_spec_dir() -> Path:
    override = os.environ.get("UMBRA_SPEC_DIR")
    if override:
        return Path(override)
    return Path("docs/Umbra")


def _default_dataset_dir() -> Path:
    override = os.environ.get("EVALUATION_DATASETS")
    if override:
        return Path(override)
    repository_default = Path("services/evaluation-harness/datasets")
    return repository_default if repository_default.is_dir() else Path("datasets")
