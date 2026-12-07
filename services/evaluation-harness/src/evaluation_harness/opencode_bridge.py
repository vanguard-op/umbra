"""Evaluation-only OpenAI-compatible bridge onto the OpenCode DeepSeek model.

The harness pins its Model Gateway to a foundation model. For the Phase 1
quality run the product owner directed that pin at the OpenCode SDK model
``opencode-go/deepseek-v4.1-flash`` rather than the deterministic smoke
provider. This module is that bridge: it accepts the chat-completions shape the
Model Gateway's OpenAI adapter speaks and forwards each call to the OpenCode
server's stateless text-generation route (``/api/experimental/generate/text``).

The bridge is evaluation-only. It never runs on the product path, never commits
or logs a credential, and reads the local OpenCode auth at run time. The OpenCode
server owns authentication; the bridge only refuses to start when the provider
entry the run names is absent, so a missing credential is a clear failure rather
than a silent fallback.

A long run outlives occasional trouble in the private server: when the
``opencode serve`` process exits without being asked, the client restarts it
before the next model call. The restart budget is bounded, so a server that keeps
dying surfaces as a typed model-unavailable failure instead of an endless loop.

No product module imports this file. The harness profile starts it, points the
Model Gateway at it, and stops it when the run ends.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import secrets
import select
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

DEFAULT_PROVIDER = "opencode-go"
DEFAULT_MODEL = "deepseek-v4.1-flash"
DEFAULT_AUTH_PATH = "~/.local/share/opencode/auth.json"
AUTH_PATH_ENV = "OPENCODE_AUTH_PATH"
EXECUTABLE_ENV = "OPENCODE_EXECUTABLE"
OPENCODE_PASSWORD_ENV = "OPENCODE_PASSWORD"

# A 300-case run lasts long enough for the private server to exit mid-run. A
# handful of restarts keeps a run alive without hiding a server that is broken.
DEFAULT_RESTART_LIMIT = 3

GENERATE_PATH = "/api/experimental/generate/text"
CHAT_COMPLETIONS_PATH = "/v1/chat/completions"
_JSON_INSTRUCTION = (
    'Respond with only one JSON object, with no markdown fences and no prose, '
    'in the form {"label": "<label>", "score": <number from 0 to 1>}.'
)
_LISTENING = re.compile(r"server listening on (http://\S+)")


class BridgeError(RuntimeError):
    """The bridge could not start or the OpenCode call failed."""


@dataclass(frozen=True)
class ModelRef:
    """The OpenCode provider and model the bridge forwards to."""

    provider: str = DEFAULT_PROVIDER
    model: str = DEFAULT_MODEL

    @property
    def qualified(self) -> str:
        """Return the ``provider/model`` pin the run names."""
        return f"{self.provider}/{self.model}"

    def accepts(self, requested: str) -> bool:
        """Return whether a Model Gateway pin names this model."""
        if requested == self.model:
            return True
        provider, separator, model = requested.partition("/")
        return bool(separator) and provider == self.provider and model == self.model


def read_local_auth(provider: str = DEFAULT_PROVIDER) -> None:
    """Verify the local OpenCode auth names the provider without exposing it.

    The OpenCode server reads the credential itself. This check turns a missing
    or malformed auth file into one operator-facing sentence before a run rather
    than one provider failure per scenario.
    """
    path = Path(os.environ.get(AUTH_PATH_ENV, DEFAULT_AUTH_PATH)).expanduser()
    if not path.is_file():
        raise BridgeError(
            f"the local OpenCode auth is missing at {path}; sign in with the OpenCode CLI first"
        )
    try:
        decoded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BridgeError(f"the local OpenCode auth is unreadable at {path}") from exc
    entry = decoded.get(provider) if isinstance(decoded, Mapping) else None
    if not isinstance(entry, Mapping):
        raise BridgeError(f"the local OpenCode auth has no {provider!r} provider entry")
    key = entry.get("key")
    if not isinstance(key, str) or not key.strip():
        raise BridgeError(f"the local OpenCode auth entry for {provider!r} has no credential")


def flatten_messages(messages: Sequence[Mapping[str, Any]]) -> str:
    """Turn OpenAI chat messages into the single prompt OpenCode accepts.

    The OpenCode stateless route takes one prompt, not a message list. Role
    labels keep the system instruction distinguishable from scenario data. An
    empty message list is rejected before any provider call.
    """
    sections: list[str] = []
    for message in messages:
        role = message.get("role")
        content = message.get("content")
        if not isinstance(role, str) or not isinstance(content, str):
            raise BridgeError("every chat message needs a string role and content")
        if not content.strip():
            continue
        sections.append(f"{role.strip().capitalize()}:\n{content}")
    if not sections:
        raise BridgeError("the chat request carries no message content")
    return "\n\n".join(sections)


def extract_json_object(text: str) -> str:
    """Return the JSON object a classification answer carries.

    Providers sometimes wrap JSON in a markdown fence or add a sentence. The
    Model Gateway's classification adapter requires a bare object, so the bridge
    narrows the answer to the first decodable object and leaves the text
    untouched otherwise.
    """
    stripped = text.strip()
    if stripped.startswith("```"):
        first_newline = stripped.find("\n")
        if first_newline >= 0:
            stripped = stripped[first_newline + 1 :]
        if stripped.endswith("```"):
            stripped = stripped[:-3]
        stripped = stripped.strip()
    try:
        decoded = json.loads(stripped)
    except json.JSONDecodeError:
        decoded = None
    if isinstance(decoded, Mapping):
        return json.dumps(decoded, ensure_ascii=False)

    start = stripped.find("{")
    while start >= 0:
        decoder = json.JSONDecoder()
        try:
            value, _ = decoder.raw_decode(stripped[start:])
        except json.JSONDecodeError:
            start = stripped.find("{", start + 1)
            continue
        if isinstance(value, Mapping):
            return json.dumps(value, ensure_ascii=False)
        start = stripped.find("{", start + 1)
    return text


class OpenCodeClient:
    """A private local OpenCode server used for stateless text generation."""

    def __init__(
        self,
        model: ModelRef,
        *,
        executable: str | None = None,
        startup_timeout_seconds: float = 30.0,
        request_timeout_seconds: float = 180.0,
        restart_limit: int = DEFAULT_RESTART_LIMIT,
    ) -> None:
        if restart_limit < 0:
            raise ValueError("the restart limit cannot be negative")
        self.model = model
        self._executable = executable or os.environ.get(EXECUTABLE_ENV) or "opencode"
        self._startup_timeout = startup_timeout_seconds
        self._request_timeout = request_timeout_seconds
        self._process: subprocess.Popen[str] | None = None
        self._password = secrets.token_urlsafe(32)
        self._base_url: str | None = None
        self._restart_limit = restart_limit
        self._restarts = 0
        self._restart_streak = 0
        self._lifecycle_lock = threading.RLock()
        self._authorization = "Basic " + base64.b64encode(
            f"opencode:{self._password}".encode()
        ).decode()

    @property
    def base_url(self) -> str:
        """Return the server URL, starting the process on first use."""
        if self._base_url is None:
            self._start()
        assert self._base_url is not None
        return self._base_url

    def generate(self, prompt: str) -> str:
        """Return the assistant text for one prompt.

        A long evaluation run meets the occasional transient provider or
        server failure. The bridge retries the stateless call twice before it
        reports the failure to the gateway, so one hiccup does not turn a
        scenario into a model_unavailable case.

        The private server can also exit mid-run. Before each model call, and
        again after a call fails against a process that has exited, the client
        restarts the same pinned transport. A server that exits a second time
        without a healthy call in between is not restarted again.
        """
        payload = {
            "prompt": prompt,
            "model": {"providerID": self.model.provider, "id": self.model.model},
        }
        last_error: BridgeError | None = None
        for attempt in range(3):
            self._restart_exited_server()
            try:
                body = self._post(GENERATE_PATH, payload)
            except BridgeError as exc:
                last_error = exc
                if self._server_exited():
                    # The call hit the URL of a process that has just exited.
                    # Retry on the restarted server rather than the dead URL.
                    self._restart_exited_server()
                    continue
                if attempt < 2:
                    time.sleep(1.0 * (attempt + 1))
                    continue
                raise
            data = body.get("data") if isinstance(body, Mapping) else None
            text = data.get("text") if isinstance(data, Mapping) else None
            if not isinstance(text, str):
                last_error = BridgeError("the OpenCode text route returned no assistant text")
                if attempt < 2:
                    time.sleep(1.0 * (attempt + 1))
                    continue
                raise last_error
            # A healthy answer ends the failure streak, so a later exit may use
            # the remaining restart budget.
            self._restart_streak = 0
            return text
        raise last_error or BridgeError("the OpenCode text route returned no assistant text")

    def close(self) -> None:
        """Stop the private OpenCode server."""
        with self._lifecycle_lock:
            process = self._process
            self._process = None
            self._base_url = None
            if process is None or process.poll() is not None:
                return
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)

    def _server_exited(self) -> bool:
        """Return whether the private server has exited without being asked."""
        process = self._process
        return process is not None and process.poll() is not None

    def _restart_exited_server(self) -> None:
        """Replace an exited server before the next model call.

        One restart is allowed per consecutive failure streak, and at most
        ``restart_limit`` restarts over the run. When the budget is spent the
        call fails as a BridgeError; the bridge answers HTTP 502 and the Model
        Gateway reports it as model_unavailable (C-004), so a flapping server
        becomes one typed failure rather than an endless loop.
        """
        with self._lifecycle_lock:
            if not self._server_exited():
                return
            if self._restart_streak >= 1 or self._restarts >= self._restart_limit:
                raise BridgeError(
                    "the OpenCode server exited and the restart budget is exhausted"
                )
            self._restarts += 1
            self._restart_streak += 1
            self._base_url = None
            self._start()

    def _start(self) -> None:
        executable = shutil.which(self._executable)
        if executable is None:
            raise BridgeError(
                f"the OpenCode CLI {self._executable!r} is not installed or not on PATH"
            )
        environment = dict(os.environ)
        environment[OPENCODE_PASSWORD_ENV] = self._password
        self._process = subprocess.Popen(
            [executable, "serve", "--port", "0"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            env=environment,
        )
        assert self._process.stdout is not None
        deadline = time.monotonic() + self._startup_timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            ready, _, _ = select.select([self._process.stdout], [], [], remaining)
            if not ready:
                break
            line = self._process.stdout.readline()
            if not line:
                break
            match = _LISTENING.search(line)
            if match:
                self._base_url = match.group(1).rstrip("/")
                return
        self.close()
        raise BridgeError("the OpenCode server did not report a listening URL")

    def _post(self, path: str, payload: Mapping[str, Any]) -> Mapping[str, Any]:
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Authorization": self._authorization,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self._request_timeout) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            raise BridgeError(f"the OpenCode server returned HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise BridgeError("the OpenCode server could not be reached") from exc
        try:
            decoded = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise BridgeError("the OpenCode server returned a malformed response") from exc
        if not isinstance(decoded, Mapping):
            raise BridgeError("the OpenCode server returned a non-object response")
        return decoded


class _BridgeHandler(BaseHTTPRequestHandler):
    """Serve the two OpenAI shapes the Model Gateway adapter uses."""

    server_version = "UmbraEvaluationBridge/1"

    def do_GET(self) -> None:
        if self.path.rstrip("/") == "/health":
            self._write(200, {"status": "ok"})
            return
        self._write(404, {"error": {"message": "not found"}})

    def do_POST(self) -> None:
        if self.path.rstrip("/") != CHAT_COMPLETIONS_PATH:
            self._write(404, {"error": {"message": "not found"}})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(payload, Mapping):
                raise BridgeError("the request body must be a JSON object")
            body = _completion(self.server.bridge, payload)  # type: ignore[attr-defined]
        except (BridgeError, ValueError, json.JSONDecodeError):
            # Provider text, prompt content, and credentials never enter the
            # response. The Model Gateway turns this into a typed failure.
            self._write(502, {"error": {"message": "the evaluation bridge could not answer"}})
            return
        self._write(200, body)

    def log_message(self, format: str, *args: object) -> None:
        """Keep provider and prompt content out of the run log."""
        del format, args

    def _write(self, status: int, payload: Mapping[str, Any]) -> None:
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


class BridgeServer:
    """Run the bridge on a loopback port for the length of one evaluation run."""

    def __init__(self, client: OpenCodeClient, *, port: int = 0) -> None:
        self._client = client
        self._http = ThreadingHTTPServer(("127.0.0.1", port), _BridgeHandler)
        self._http.bridge = client  # type: ignore[attr-defined]
        self._thread: threading.Thread | None = None

    @property
    def port(self) -> int:
        """Return the bound loopback port."""
        return int(self._http.server_address[1])

    @property
    def base_url(self) -> str:
        """Return the OpenAI-compatible base URL the gateway should use."""
        return f"http://127.0.0.1:{self.port}/v1"

    def start(self) -> None:
        """Serve requests on a daemon thread."""
        self._thread = threading.Thread(target=self._http.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        """Stop the HTTP listener and the OpenCode server it owns."""
        self._http.shutdown()
        self._http.server_close()
        if self._thread is not None:
            self._thread.join(timeout=5)
        self._client.close()


def _completion(client: OpenCodeClient, payload: Mapping[str, Any]) -> Mapping[str, Any]:
    """Turn one chat-completions request into the OpenCode call and response."""
    requested = payload.get("model")
    if not isinstance(requested, str) or not client.model.accepts(requested):
        raise BridgeError("the requested model does not match the evaluation pin")
    messages = payload.get("messages")
    if not isinstance(messages, list) or not all(isinstance(item, Mapping) for item in messages):
        raise BridgeError("the chat request needs a message list")
    prompt = flatten_messages(messages)

    response_format = payload.get("response_format")
    wants_json = (
        isinstance(response_format, Mapping)
        and response_format.get("type") == "json_object"
    )
    if wants_json:
        prompt = f"{prompt}\n\n{_JSON_INSTRUCTION}"

    text = client.generate(prompt)
    if wants_json:
        text = extract_json_object(text)
    return {
        "id": f"chatcmpl-{secrets.token_hex(8)}",
        "object": "chat.completion",
        "model": requested,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": text},
                "finish_reason": "stop",
            }
        ],
        # The stateless OpenCode route returns no token accounting. Reporting
        # zero is honest; the gateway still records the call and its latency.
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
    }


def start_bridge(model: ModelRef, *, port: int = 0) -> BridgeServer:
    """Verify auth, start OpenCode, and return a serving bridge."""
    read_local_auth(model.provider)
    client = OpenCodeClient(model)
    server = BridgeServer(client, port=port)
    server.start()
    # The first call starts the OpenCode process; surface a startup failure now.
    try:
        _ = client.base_url
    except BridgeError:
        server.close()
        raise
    return server


def main(argv: Sequence[str] | None = None) -> int:
    """Run the bridge standalone for manual verification."""
    parser = argparse.ArgumentParser(
        description="OpenAI-compatible evaluation bridge onto OpenCode"
    )
    parser.add_argument("--provider", default=DEFAULT_PROVIDER)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--port", type=int, default=0, help="loopback port (default: random)")
    arguments = parser.parse_args(argv)
    try:
        server = start_bridge(
            ModelRef(provider=arguments.provider, model=arguments.model),
            port=arguments.port,
        )
    except BridgeError as exc:
        print(f"opencode-bridge: {exc}", file=sys.stderr)
        return 2
    print(f"opencode-bridge listening on {server.base_url}")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        server.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
