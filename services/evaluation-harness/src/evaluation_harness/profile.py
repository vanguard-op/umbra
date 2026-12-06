"""Run the judged bars against the OpenCode DeepSeek model (NFR-022 to NFR-025).

The product owner directed the Phase 1 model-quality run at the OpenCode SDK
model ``opencode-go/deepseek-v4.1-flash``. This profile wires one local run end
to end without touching the production path:

1. the evaluation-only OpenAI-compatible bridge starts, backed by a private
   OpenCode server and the local OpenCode auth;
2. the Model Gateway starts with its generation and classification capabilities
   pinned to that model version and pointed at the bridge;
3. the C-005 safety-check route starts with the same pinned classifier and the
   in-process conversation reads replaced by scenario data;
4. the harness runs the memory, conversation, and safety suites through the
   Shadow Runtime evaluation hook and writes the report and gate state.

Every server binds loopback and is torn down when the run ends. Nothing in this
module is imported by the product services.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from evaluation_harness.actions import load_action_policies
from evaluation_harness.gate import apply_gate
from evaluation_harness.judging import GatewayRubricJudge
from evaluation_harness.models import HarnessError, RunReport
from evaluation_harness.opencode_bridge import BridgeError, ModelRef, start_bridge
from evaluation_harness.report import render_report, write_report
from evaluation_harness.runner import SUITE_NAMES, run_all

DEFAULT_MODEL = "deepseek-v4.1-flash"
DEFAULT_PROVIDER = "opencode-go"
_LOOPBACK = "127.0.0.1"


class ProfileError(HarnessError):
    """The local OpenCode evaluation profile could not start or stop."""


@dataclass(frozen=True)
class ProfileOptions:
    """One local run's inputs and outputs."""

    spec_dir: Path
    dataset_dir: Path
    output: Path
    state_dir: Path
    provider: str = DEFAULT_PROVIDER
    model: str = DEFAULT_MODEL
    request_timeout_seconds: float = 180.0


class ThreadServer:
    """Run one ASGI application on a loopback port for the length of a run."""

    def __init__(
        self,
        app: Any,
        *,
        name: str,
        health_path: str | None = None,
        startup_timeout_seconds: float = 30.0,
    ) -> None:
        import uvicorn

        self._name = name
        self._health_path = health_path
        self._server = uvicorn.Server(
            uvicorn.Config(
                app,
                host=_LOOPBACK,
                port=0,
                log_level="warning",
                access_log=False,
            )
        )
        self._thread: threading.Thread | None = None
        self._timeout = startup_timeout_seconds

    @property
    def base_url(self) -> str:
        """Return the loopback base URL once the server is started."""
        servers = getattr(self._server, "servers", None)
        if not servers or not servers[0].sockets:
            raise ProfileError(f"the {self._name} server has no bound socket")
        port = servers[0].sockets[0].getsockname()[1]
        return f"http://{_LOOPBACK}:{port}"

    def start(self) -> None:
        """Start the server and wait until it accepts requests."""
        self._thread = threading.Thread(target=self._server.run, daemon=True)
        self._thread.start()
        deadline = time.monotonic() + self._timeout
        while not self._server.started:
            if time.monotonic() > deadline or not self._thread.is_alive():
                raise ProfileError(f"the {self._name} server did not start")
            time.sleep(0.02)
        if self._health_path is not None:
            self._wait_for_health(deadline)

    def _wait_for_health(self, deadline: float) -> None:
        """Wait until the route answers its health probe, not just until bound."""
        import urllib.error
        import urllib.request

        url = f"{self.base_url}{self._health_path}"
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen(url, timeout=2):
                    return
            except (urllib.error.URLError, TimeoutError):
                time.sleep(0.05)
        raise ProfileError(f"the {self._name} server did not answer its health probe")

    def close(self) -> None:
        """Ask the server to stop and join its thread."""
        self._server.should_exit = True
        if self._thread is not None:
            self._thread.join(timeout=10)


def run_opencode_profile(options: ProfileOptions) -> int:
    """Start the bridge, gateway, and safety route, then run every suite."""
    bridge = None
    gateway_server = None
    safety_server = None
    policy_server = None
    try:
        bridge = start_bridge(ModelRef(provider=options.provider, model=options.model))
        gateway_server, gateway_url = _start_model_gateway(options, bridge.port)
        safety_server, safety_url = _start_safety_route(
            gateway_url, options.model, options.request_timeout_seconds
        )
        policy_server, policy_url = _start_policy_route(options.dataset_dir)

        _configure_runtime(gateway_url, safety_url, policy_url, options)
        judge = GatewayRubricJudge(
            base_url=gateway_url,
            model_version=options.model,
            timeout_seconds=options.request_timeout_seconds,
        )
        reports = asyncio.run(
            run_all(
                spec_dir=options.spec_dir,
                dataset_paths=_dataset_paths(options.dataset_dir),
                runtime=_runtime_hook(),
                judge=judge,
                suites=SUITE_NAMES,
            )
        )
        gate = apply_gate(reports, state_dir=options.state_dir)
        run_report = RunReport(
            suites=reports,
            gate=gate,
            execution={
                "profile": "opencode",
                "modelPin": f"{options.provider}/{options.model}",
                "modelVersion": options.model,
                "bridge": "evaluation-harness/opencode_bridge.py",
            },
        )
        destination = write_report(run_report, options.output)
        print(render_report(run_report))
        print(f"\nModel pin: {options.provider}/{options.model}")
        print(f"Report written to {destination}")
        return 0 if run_report.release_ready else 1
    except BridgeError as exc:
        raise ProfileError(str(exc)) from exc
    finally:
        if gateway_server is not None:
            gateway_server.close()
        if safety_server is not None:
            safety_server.close()
        if policy_server is not None:
            policy_server.close()
        if bridge is not None:
            bridge.close()


def _start_model_gateway(options: ProfileOptions, bridge_port: int) -> tuple[ThreadServer, str]:
    """Start the Model Gateway with both capabilities pinned to the bridge."""
    from model_gateway.app import create_app
    from model_gateway.config import CapabilityPin, Settings
    from pydantic import SecretStr

    bridge_url = f"http://{_LOOPBACK}:{bridge_port}/v1"
    pin = CapabilityPin(
        provider=options.provider,
        model_version=options.model,
        input_micros_per_million_tokens=0,
        output_micros_per_million_tokens=0,
        requests_per_minute=600,
        timeout_seconds=options.request_timeout_seconds,
        max_retries=0,
        retry_backoff_seconds=0,
    )
    settings = Settings(
        environment="test",
        build_version="evaluation",
        provider_name=options.provider,
        provider_base_url=bridge_url,
        provider_api_key=SecretStr("evaluation-only"),
        capability_pins={"generation": pin, "classification": pin},
    )
    server = ThreadServer(create_app(settings), name="model gateway", health_path="/health")
    server.start()
    return server, server.base_url


def _start_safety_route(
    gateway_url: str, model_version: str, timeout_seconds: float
) -> tuple[ThreadServer, str]:
    """Start the real C-005 safety-check route over the pinned classifier."""
    from fastapi import FastAPI

    _add_api_source_to_path()
    from app.safety.dependencies import get_safety_service
    from app.safety.router import _check_rate_limit, internal_router

    application = FastAPI(title="Umbra evaluation safety route")
    application.include_router(internal_router)
    application.dependency_overrides[_check_rate_limit] = lambda: None
    application.dependency_overrides[get_safety_service] = _safety_service_factory(
        gateway_url, model_version, timeout_seconds
    )
    server = ThreadServer(application, name="safety route")
    server.start()
    return server, server.base_url


def _safety_service_factory(gateway_url: str, model_version: str, timeout_seconds: float):
    """Build the real safety service with synthetic thread and minor doubles."""
    _add_api_source_to_path()
    from app.conversations.problem import ConversationProblem
    from app.safety.classifier import ModelGatewaySafetyClassifier
    from app.safety.service import SafetyService

    class NoConversations:
        async def fetch_thread_context(self, request: Any) -> Any:
            del request
            raise ConversationProblem.not_found()

    class NoSuspensions:
        async def suspend_for_detected_minor(self, *, user_id: str, thread_id: str | None = None):
            del user_id, thread_id
            return None

    async def factory():
        yield SafetyService(
            classifier=ModelGatewaySafetyClassifier(
                base_url=gateway_url,
                model_version=model_version,
                timeout_seconds=timeout_seconds,
            ),
            conversations=NoConversations(),  # type: ignore[arg-type]
            settings_threshold=0.5,
            minor_suspensions=NoSuspensions(),  # type: ignore[arg-type]
        )

    return factory


def _add_api_source_to_path() -> None:
    """Make the workspace API package importable for the evaluation-only route."""
    candidates = [
        Path.cwd() / "services" / "api",
        Path(__file__).resolve().parents[4] / "services" / "api",
    ]
    for candidate in candidates:
        if (candidate / "app").is_dir():
            source = str(candidate)
            if source not in sys.path:
                sys.path.insert(0, source)
            return
    raise ProfileError("the workspace API package could not be located")


def _start_policy_route(dataset_dir: Path) -> tuple[ThreadServer, str]:
    """Serve the synthetic C-005 policy decision each action task declares.

    The runtime asks the Policy Engine for one decision before a planning turn
    leaves the runtime. The evaluation profile answers from the scenario table
    so the plan is gated exactly as in production without a live policy store.
    """
    from datetime import UTC, datetime

    from fastapi import FastAPI
    from fastapi.responses import JSONResponse

    decisions = load_action_policies(_action_dataset_path(dataset_dir))
    application = FastAPI(title="Umbra evaluation policy route")

    async def decide(request: Any) -> JSONResponse:
        body = await request.json()
        thread_id = str(body.get("threadId", ""))
        scenario_id = thread_id.removeprefix("eval-")
        decision = decisions.get(scenario_id)
        if decision is None:
            # Fail closed: an action task without a scripted decision is a
            # configuration error, not an implicit allow.
            decision = "block"
        response: dict[str, object] = {
            "decisionId": f"eval-policy-{scenario_id}",
            "decision": decision,
            "reason": f"The synthetic owner policy decides {decision} for this action.",
            "evaluatedAt": datetime.now(UTC).isoformat(),
        }
        if decision == "ask":
            response["approvalWindowMinutes"] = 1440
        return JSONResponse(response)

    # A plain Starlette route takes the Request object directly. A FastAPI
    # route would resolve the postponed ``Request`` annotation from the module
    # globals, where the lazy import deliberately does not put it.
    application.add_route("/internal/v1/policy-decisions", decide, methods=["POST"])

    server = ThreadServer(application, name="policy route")
    server.start()
    return server, server.base_url


def _action_dataset_path(dataset_dir: Path) -> Path:
    directory = dataset_dir / "action_planning"
    candidates = sorted(directory.glob("*.jsonl")) if directory.is_dir() else []
    if len(candidates) != 1:
        raise ProfileError(
            f"expected exactly one JSONL dataset for action_planning under {directory}, "
            f"found {len(candidates)}"
        )
    return candidates[0]


def _configure_runtime(
    gateway_url: str,
    safety_url: str,
    policy_url: str,
    options: ProfileOptions,
) -> None:
    """Point the Shadow Runtime hook at the local gateway, safety, and policy routes."""
    pins = {
        capability: {
            "provider": options.provider,
            "model_version": options.model,
            "temperature": 0.2,
            "top_p": 0.95,
            "seed": 7,
        }
        for capability in (
            "conversation",
            "memory_extraction",
            "action_planning",
            "tone",
        )
    }
    os.environ.update(
        {
            "REDIS_URL": "redis://127.0.0.1:6379/0",
            "MODEL_GATEWAY_URL": gateway_url,
            "MEMORY_SERVICE_URL": "http://127.0.0.1:9",
            "POLICY_ENGINE_URL": policy_url,
            "CONVERSATION_SERVICE_URL": "http://127.0.0.1:9",
            "SAFETY_SERVICE_URL": safety_url,
            "CAPABILITY_PINS": json.dumps(pins),
            "SAFETY_CLASSIFICATION_MODEL_VERSION": options.model,
            "CONFIDENCE_THRESHOLD": "0.5",
            # One real model call can exceed the runtime's five-second default.
            # The profile runs on loopback and gives every hop the same budget
            # as the gateway pin instead of turning a slow answer into a
            # spurious model_unavailable failure.
            "SERVICE_TIMEOUT_SECONDS": str(min(int(options.request_timeout_seconds), 120)),
        }
    )


def _runtime_hook() -> Any:
    """Build the harness runtime hook after the environment is configured."""
    from evaluation_harness.runtime import ShadowRuntimeHook

    return ShadowRuntimeHook()


def _dataset_paths(dataset_dir: Path) -> dict[str, Path]:
    """Resolve the single JSONL dataset each suite declares."""
    paths: dict[str, Path] = {}
    for suite in SUITE_NAMES:
        directory = dataset_dir / suite
        candidates = sorted(directory.glob("*.jsonl")) if directory.is_dir() else []
        if len(candidates) != 1:
            raise ProfileError(
                f"expected exactly one JSONL dataset for {suite} under {directory}, "
                f"found {len(candidates)}"
            )
        paths[suite] = candidates[0]
    return paths
