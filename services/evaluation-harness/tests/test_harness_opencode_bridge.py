"""The evaluation-only bridge speaks the OpenAI shape and pins the model."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from evaluation_harness import opencode_bridge
from evaluation_harness.opencode_bridge import (
    BridgeError,
    ModelRef,
    _completion,
    extract_json_object,
    flatten_messages,
    read_local_auth,
)

_PIN = ModelRef(provider="opencode-go", model="deepseek-v4.1-flash")


class FakeClient:
    """Capture the prompt the bridge would send to OpenCode."""

    def __init__(self, answer: str = "Tuesday works.") -> None:
        self.model = _PIN
        self.prompts: list[str] = []
        self.answer = answer

    def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.answer


def test_messages_keep_their_roles_and_order() -> None:
    prompt = flatten_messages(
        [
            {"role": "system", "content": "Return one JSON object."},
            {"role": "user", "content": "Tuesday or Wednesday?"},
        ]
    )

    assert prompt.index("System:") < prompt.index("User:")
    assert "Return one JSON object." in prompt
    assert "Tuesday or Wednesday?" in prompt


def test_an_empty_message_list_is_rejected() -> None:
    with pytest.raises(BridgeError, match="no message content"):
        flatten_messages([{"role": "user", "content": "   "}])


def test_a_fenced_json_answer_is_narrowed_to_the_object() -> None:
    answer = '```json\n{"label": "pass", "score": 0.91}\n```'

    assert json.loads(extract_json_object(answer)) == {"label": "pass", "score": 0.91}


def test_json_after_prose_is_extracted() -> None:
    answer = 'The result is {"label": "fail", "score": 0.3} as requested.'

    assert json.loads(extract_json_object(answer)) == {"label": "fail", "score": 0.3}


def test_a_model_ref_accepts_the_bare_pin_and_the_qualified_pin() -> None:
    assert _PIN.accepts("deepseek-v4.1-flash") is True
    assert _PIN.accepts("opencode-go/deepseek-v4.1-flash") is True
    assert _PIN.accepts("deepseek-v4-pro") is False
    assert _PIN.accepts("other/deepseek-v4.1-flash") is False


def test_the_same_model_pin_is_forwarded_and_returned() -> None:
    client = FakeClient("Tuesday works.")

    body = _completion(
        client,  # type: ignore[arg-type]
        {
            "model": "deepseek-v4.1-flash",
            "messages": [{"role": "user", "content": "Does Tuesday work?"}],
        },
    )

    assert body["model"] == "deepseek-v4.1-flash"
    assert body["choices"][0]["message"]["content"] == "Tuesday works."
    assert body["choices"][0]["finish_reason"] == "stop"


def test_a_json_request_adds_the_instruction_and_narrows_the_answer() -> None:
    client = FakeClient('```json\n{"label": "pass", "score": 0.8}\n```')

    body = _completion(
        client,  # type: ignore[arg-type]
        {
            "model": "deepseek-v4.1-flash",
            "messages": [{"role": "system", "content": "Judge this."}],
            "response_format": {"type": "json_object"},
        },
    )

    assert "one JSON object" in client.prompts[0]
    assert json.loads(body["choices"][0]["message"]["content"])["label"] == "pass"


def test_another_model_is_rejected_before_the_provider_call() -> None:
    client = FakeClient()

    with pytest.raises(BridgeError, match="does not match the evaluation pin"):
        _completion(
            client,  # type: ignore[arg-type]
            {
                "model": "deepseek-v4-pro",
                "messages": [{"role": "user", "content": "hello"}],
            },
        )
    assert client.prompts == []


def test_a_missing_auth_entry_is_reported_without_the_credential(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "auth.json"
    path.write_text(json.dumps({"opencode-go": {"type": "api", "key": "sk-secret"}}))
    monkeypatch.setenv(opencode_bridge.AUTH_PATH_ENV, str(path))

    read_local_auth("opencode-go")

    with pytest.raises(BridgeError, match="no 'other' provider entry") as error:
        read_local_auth("other")
    assert "sk-secret" not in str(error.value)


def test_a_missing_auth_file_is_reported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(opencode_bridge.AUTH_PATH_ENV, str(tmp_path / "absent.json"))

    with pytest.raises(BridgeError, match="auth is missing"):
        read_local_auth("opencode-go")


def test_a_non_mapping_chat_body_is_rejected() -> None:
    client = FakeClient()
    payload: Mapping[str, Any] = {"model": "deepseek-v4.1-flash", "messages": "nope"}

    with pytest.raises(BridgeError, match="message list"):
        _completion(client, payload)  # type: ignore[arg-type]
