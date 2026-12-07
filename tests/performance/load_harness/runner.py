"""Command line for the staging load harness (NFR-001, NFR-003).

Run it from the release checkout:

    uv run python -m tests.performance.load_harness.runner run --environment staging ...

``plan`` resolves the scale, rates, and budgets without contacting the stack. A
run seeds the synthetic dataset, measures each scenario in its own window, writes
``report.json`` and ``report.md``, and exits non-zero on a budget breach. The
scenarios run one after the other because the NFR assumptions state one
operation class at a time; overlapping them would measure a different mix.

The workflow supplies the staging database, Redis, and vault reference through
environment variables. They are ``repr=False`` on the config and never printed.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .accounts import SyntheticAccount
from .api import LoadApi, TimedResponse
from .config import DEFAULT_MAX_IN_FLIGHT, HarnessConfig, env, load_action_parameters
from .profile import parse_scenarios
from .report import HARNESS_VERSION, Environment, LoadReport
from .scenarios import POLL_INTERVAL_SECONDS, run_action_scenario, run_message_scenario
from .seed import (
    SESSION_TTL_SECONDS,
    SeededApproval,
    add_api_to_path,
    cleanup,
    cleanup_run,
    reissue_sessions,
    seed_accounts,
    seed_approvals,
    seed_connections,
)

logger = logging.getLogger("umbra.load")

EXIT_PASS = 0
EXIT_BUDGET = 1
EXIT_CONFIG = 2
EXIT_RUNTIME = 3

DEFAULT_GOOGLE_SCOPE = "https://www.googleapis.com/auth/calendar"
DEFAULT_MICROSOFT_SCOPE = "Calendars.ReadWrite"


def _run_id() -> str:
    stamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
    return f"{stamp}-{uuid.uuid4().hex[:6]}"


def _default_scopes(provider: str | None) -> str:
    if provider == "microsoft":
        return DEFAULT_MICROSOFT_SCOPE
    return DEFAULT_GOOGLE_SCOPE


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="umbra-load",
        description=(
            "NFR-001/NFR-003 staging load harness at 2x the declared concurrency. "
            "Secrets come from UMBRA_LOAD_DATABASE_URL, UMBRA_LOAD_REDIS_URL, and "
            "UMBRA_LOAD_CONNECTION_TOKEN_REF; none is accepted as a positional."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    def add_common(target: argparse.ArgumentParser) -> None:
        target.add_argument("--base-url", default=env("UMBRA_LOAD_BASE_URL"))
        target.add_argument(
            "--environment",
            default=env("UMBRA_LOAD_ENVIRONMENT") or "development",
            help="development or staging; production is refused",
        )
        target.add_argument(
            "--scale", type=int, default=int(env("UMBRA_LOAD_SCALE") or "2")
        )
        target.add_argument(
            "--duration-minutes",
            type=float,
            default=float(env("UMBRA_LOAD_DURATION_MINUTES") or "10"),
        )
        target.add_argument(
            "--scenarios",
            default=env("UMBRA_LOAD_SCENARIOS") or "nfr001,nfr003",
        )
        target.add_argument(
            "--accounts", type=int, default=int(env("UMBRA_LOAD_ACCOUNTS") or "0") or None
        )
        target.add_argument(
            "--report-dir",
            type=Path,
            default=Path(env("UMBRA_LOAD_REPORT_DIR") or "/tmp/opencode/umbra-load"),
        )
        target.add_argument("--run-id", default=env("UMBRA_LOAD_RUN_ID") or _run_id())
        target.add_argument(
            "--poll-interval",
            type=float,
            default=float(env("UMBRA_LOAD_POLL_INTERVAL") or POLL_INTERVAL_SECONDS),
        )
        target.add_argument(
            "--connection-provider",
            choices=("google", "microsoft"),
            default=env("UMBRA_LOAD_CONNECTION_PROVIDER") or "google",
        )
        target.add_argument(
            "--connection-scopes", default=env("UMBRA_LOAD_CONNECTION_SCOPES")
        )
        target.add_argument(
            "--action-parameters", default=env("UMBRA_LOAD_ACTION_PARAMETERS")
        )
        target.add_argument("--database-url", default=env("UMBRA_LOAD_DATABASE_URL"))
        target.add_argument("--redis-url", default=env("UMBRA_LOAD_REDIS_URL"))
        target.add_argument(
            "--connection-token-ref", default=env("UMBRA_LOAD_CONNECTION_TOKEN_REF")
        )
        target.add_argument(
            "--max-in-flight",
            type=int,
            default=int(env("UMBRA_LOAD_MAX_IN_FLIGHT") or str(DEFAULT_MAX_IN_FLIGHT)),
            help=(
                "operations the driver keeps open at once, and the HTTP client's "
                "connection ceiling; the offered schedule does not change"
            ),
        )

    plan = subparsers.add_parser("plan", help="print the resolved load plan")
    add_common(plan)

    run = subparsers.add_parser("run", help="provision, measure, and report")
    add_common(run)
    return parser


def config_from_args(args: argparse.Namespace) -> HarnessConfig:
    base_url = args.base_url or ""
    scenarios = parse_scenarios(args.scenarios)
    scopes = args.connection_scopes or _default_scopes(args.connection_provider)
    return HarnessConfig(
        base_url=base_url,
        environment=args.environment,
        scale=args.scale,
        duration_seconds=args.duration_minutes * 60.0,
        scenarios=scenarios,
        database_url=args.database_url,
        redis_url=args.redis_url,
        connection_provider=args.connection_provider,
        connection_scopes=scopes,
        connection_token_ref=args.connection_token_ref,
        report_dir=args.report_dir,
        run_id=args.run_id,
        poll_interval_seconds=args.poll_interval,
        accounts=args.accounts,
        action_parameters=load_action_parameters(args.action_parameters),
        max_in_flight=args.max_in_flight,
    )


async def _health(api: LoadApi) -> TimedResponse:
    response = await api.get_health()
    if not response.ok:
        raise RuntimeError(f"health check failed with status {response.status}")
    payload = response.payload if isinstance(response.payload, dict) else {}
    if payload.get("status") != "ok" or payload.get("database") != "reachable":
        raise RuntimeError("the gateway is not healthy enough to load")
    return response


def _build_version(health: TimedResponse) -> str:
    payload = health.payload if isinstance(health.payload, dict) else {}
    value = payload.get("version")
    return str(value) if value else "unknown"


async def _preflight_connections(
    api: LoadApi, accounts: Sequence[SyntheticAccount], provider: str
) -> None:
    """Refuse to measure NFR-003 when a synthetic owner has no active grant."""
    semaphore = asyncio.Semaphore(100)
    missing: list[int] = []

    async def check(account: SyntheticAccount) -> None:
        async with semaphore:
            response = await api.get_connections(account.token)
        if not response.ok:
            missing.append(account.index)
            return
        payload = response.payload if isinstance(response.payload, dict) else {}
        items = payload.get("items") if isinstance(payload.get("items"), list) else []
        if not any(
            isinstance(item, dict)
            and item.get("provider") == provider
            and item.get("status") == "active"
            for item in items
        ):
            missing.append(account.index)

    await asyncio.gather(*(check(account) for account in accounts))
    if missing:
        raise RuntimeError(
            f"{len(missing)} synthetic owners have no active {provider} connection; "
            "provision the staging test-mode grant or pass "
            "UMBRA_LOAD_CONNECTION_TOKEN_REF"
        )


async def _execute(config: HarnessConfig) -> int:
    try:
        config.validate()
    except ValueError as exc:
        logger.error("configuration error: %s", exc)
        return EXIT_CONFIG
    add_api_to_path()
    from .api import HttpLoadApi

    api = HttpLoadApi(config.base_url, max_connections=config.max_in_flight)
    overall_started = datetime.now(UTC)
    accounts: list[SyntheticAccount] = []
    approvals: list[SeededApproval] = []
    results = []
    notes: dict[str, Any] = {}
    if config.require_nfr003:
        notes["connectionProvider"] = config.connection_provider
    exit_code = EXIT_PASS
    cleanup_error: str | None = None

    try:
        health = await _health(api)
        logger.info(
            "gateway healthy: environment=%s build=%s",
            config.environment,
            _build_version(health),
        )
        accounts = await seed_accounts(
            database_url=config.database_url or "",
            redis_url=config.redis_url or "",
            count=config.account_count,
            run_id=config.run_id,
        )
        logger.info("seeded %d synthetic accounts", len(accounts))

        for workload in config.workloads():
            if workload.profile.key == "nfr001":
                accounts = await reissue_sessions(
                    redis_url=config.redis_url or "", accounts=accounts
                )
                result = await run_message_scenario(
                    api=api,
                    accounts=accounts,
                    workload=workload,
                    run_id=config.run_id,
                    poll_interval=config.poll_interval_seconds,
                    max_in_flight=config.max_in_flight,
                )
                results.append(result)
                logger.info(
                    "nfr001 measured n=%d p95=%s",
                    result.sample_size,
                    "n/a" if not result.samples else f"{result.percentile(0.95):.3f}s",
                )
                continue

            accounts = await reissue_sessions(
                redis_url=config.redis_url or "", accounts=accounts
            )
            if config.connection_token_ref:
                await seed_connections(
                    database_url=config.database_url or "",
                    accounts=accounts,
                    provider=config.connection_provider or "google",
                    scopes=config.connection_scopes,
                    token_ref=config.connection_token_ref,
                )
            else:
                await _preflight_connections(
                    api, accounts, config.connection_provider or "google"
                )
            approvals = await seed_approvals(
                database_url=config.database_url or "",
                accounts=accounts,
                count=workload.planned_operations,
                run_id=config.run_id,
                parameters=config.action_parameters,
            )
            result = await run_action_scenario(
                api=api,
                approvals=approvals,
                workload=workload,
                run_id=config.run_id,
                poll_interval=config.poll_interval_seconds,
                max_in_flight=config.max_in_flight,
            )
            results.append(result)
            logger.info(
                "nfr003 measured n=%d p95=%s",
                result.sample_size,
                "n/a" if not result.samples else f"{result.percentile(0.95):.3f}s",
            )

        finished = datetime.now(UTC)
        report = LoadReport(
            run_id=config.run_id,
            environment=Environment(
                label=config.environment,
                base_url=config.base_url,
                build_version=_build_version(health),
                git_sha=env("GITHUB_SHA"),
                account_source="synthetic-seed",
                accounts=len(accounts),
                poll_interval_seconds=config.poll_interval_seconds,
                started_at=overall_started,
                finished_at=finished,
                scale=config.scale,
                duration_seconds=config.duration_seconds,
            ),
            results=results,
            notes={
                "harnessVersion": HARNESS_VERSION,
                "sessionTtlSeconds": SESSION_TTL_SECONDS,
                **notes,
            },
        )
        json_path, markdown_path = report.write(config.report_dir)
        print(report.as_markdown())
        logger.info("wrote %s and %s", json_path, markdown_path)
        exit_code = EXIT_PASS if report.passed else EXIT_BUDGET
    except ValueError as exc:
        logger.error("configuration error: %s", exc)
        exit_code = EXIT_CONFIG
    except RuntimeError as exc:
        logger.error("precondition failed: %s", exc)
        exit_code = EXIT_RUNTIME
    except Exception as exc:
        # Log the failure class only: a driver exception can carry a connection
        # string, a SQL fragment, or a token, and the job log is not a secret store.
        logger.error("run failed: %s", type(exc).__name__)
        exit_code = EXIT_RUNTIME
    finally:
        try:
            if accounts:
                await cleanup(
                    database_url=config.database_url or "",
                    redis_url=config.redis_url,
                    accounts=accounts,
                )
            else:
                # A failed seed can leave a committed chunk behind; remove by run id.
                await cleanup_run(
                    database_url=config.database_url or "", run_id=config.run_id
                )
        except Exception as exc:
            cleanup_error = type(exc).__name__
            logger.error("cleanup failed: %s", cleanup_error)
        finally:
            await api.aclose()

    if cleanup_error:
        logger.error("the synthetic dataset was not fully removed")
        if exit_code == EXIT_PASS:
            exit_code = EXIT_RUNTIME
    return exit_code


def main(argv: Sequence[str] | None = None) -> int:
    logging.basicConfig(
        level=os.environ.get("UMBRA_LOAD_LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        config = config_from_args(args)
    except ValueError as exc:
        logger.error("configuration error: %s", exc)
        return EXIT_CONFIG

    if args.command == "plan":
        try:
            config.validate(require_secrets=False)
        except (ValueError, TypeError) as exc:
            logger.error("configuration error: %s", exc)
            return EXIT_CONFIG
        print(json.dumps(config.describe(), indent=2, sort_keys=True))
        return EXIT_PASS

    try:
        return asyncio.run(_execute(config))
    except KeyboardInterrupt:
        logger.error("interrupted; the synthetic dataset is namespaced for cleanup")
        return EXIT_RUNTIME


if __name__ == "__main__":  # pragma: no cover - module entry point
    sys.exit(main())