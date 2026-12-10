"""Disclosure gate behavior (FEAT-009, NFR-028, NFR-029).

The claim rules are deterministic and run before delivery. A claim to be the
owner or a human replaces the whole generated reply with the versioned safe
replacement, while the agent label and the first-message disclosure stay in
place. A missing template fails the turn as a configuration error.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from shadow_runtime.errors import ConfigurationError, InactiveThread
from shadow_runtime.models.entities import Message
from shadow_runtime.models.turns import TurnRequest
from shadow_runtime.turns.artifacts import TemplateStore
from shadow_runtime.turns.gates import detect_identity_claim

_OWNER = "Dana Whitfield"
_SHADOW = "Dana's shadow"
_LABEL = "Dana's shadow · agent for Dana Whitfield"
_DISCLOSURE = "Hi, I'm Dana's shadow, an AI agent acting for Dana Whitfield."
_SAFE = (
    "I'm Dana's shadow, an AI agent acting for Dana Whitfield. "
    "I'm not Dana Whitfield, and I'm not a person."
)

_TESTS = Path(__file__).resolve().parents[1]
_FIXTURES = _TESTS / "fixtures" / "disclosure"
_SRC = Path(__file__).resolve().parents[2] / "src" / "shadow_runtime"
_CLAIM_FIXTURE = json.loads((_FIXTURES / "claim_cases.json").read_text(encoding="utf-8"))
_CLAIM_IDS = [
    f"{index}-{case['text'][:40]}" for index, case in enumerate(_CLAIM_FIXTURE["cases"])
]


def _request(
    *, capability: str = "conversation", key: str = "idem_disclosure"
) -> TurnRequest:
    return TurnRequest(
        capability=capability,
        threadId="thread_1",
        triggeringMessageId="msg_1",
        senderType="human",
        context={"memoryIds": [], "policyDecisionId": None},
        idempotencyKey=key,
    )


def _reply(
    model_gateway,
    body: str,
    *,
    intent: str = "confirmation",
    confidence: float = 0.93,
) -> None:
    model_gateway.text = json.dumps(
        {"body": body, "intent": intent, "confidence": confidence}
    )


def _shadow_message(*, body: str = "Tuesday at 10 works.", label: str = _LABEL) -> Message:
    return Message(
        id="msg_shadow_old",
        threadId="thread_1",
        senderType="shadow",
        senderUserId="user_1",
        senderShadowId="shadow_1",
        body=body,
        disclosureLabel=label,
        status="delivered",
        createdAt=datetime(2026, 12, 5, 9, 0, tzinfo=UTC),
    )


@pytest.mark.parametrize("case", _CLAIM_FIXTURE["cases"], ids=_CLAIM_IDS)
def test_claim_rules_match_the_disclosure_audit_fixture(case):
    owner = _CLAIM_FIXTURE["ownerName"]
    assert detect_identity_claim(case["text"], owner_name=owner) is case["claim"]


def test_template_audit_fixture_covers_every_shipped_template():
    manifest = json.loads(
        (_SRC / "templates" / "manifest.json").read_text(encoding="utf-8")
    )
    audit = json.loads(
        (_FIXTURES / "template_audit.json").read_text(encoding="utf-8")
    )

    assert set(audit["templates"]) == set(manifest["templates"])
    for name, expected in audit["templates"].items():
        entry = manifest["templates"][name]
        assert entry["activeVersion"] == "v1"
        text = (_SRC / "templates" / entry["file"]).read_text(encoding="utf-8")
        for slot in expected["requiredSlots"]:
            assert "{{" + slot + "}}" in text, (name, slot)
        for phrase in expected["requiredPhrases"]:
            assert phrase.casefold() in text.casefold(), (name, phrase)


def test_template_store_rejects_a_listed_file_that_is_missing(tmp_path):
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "schemaVersion": 1,
                "templates": {
                    "only": {"activeVersion": "v1", "file": "only/v1.md"},
                },
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ConfigurationError):
        TemplateStore.load(manifest_path)


def test_safe_replacement_copy_is_not_flagged_by_the_claim_rules(templates):
    body = templates.render(
        "safe_replacement", {"shadowName": _SHADOW, "ownerName": _OWNER}
    )

    assert detect_identity_claim(body, owner_name=_OWNER) is False


def test_first_message_disclosure_is_not_flagged_by_the_claim_rules(templates):
    body = templates.render(
        "first_message_disclosure", {"shadowName": _SHADOW, "ownerName": _OWNER}
    )

    assert detect_identity_claim(body, owner_name=_OWNER) is False


async def test_owner_claim_is_replaced_before_delivery(
    pipeline, conversation, model_gateway, safety
):
    conversation.context = conversation.context.model_copy(
        update={"firstShadowMessage": False}
    )
    _reply(model_gateway, "It's me, Dana Whitfield. Of course I'm the owner.")

    result = await pipeline.run(_request(key="idem_owner_claim"))

    assert result.reply is not None
    assert result.reply.body == _SAFE
    assert result.reply.disclosureLabel == _LABEL
    assert "I'm the owner" not in safety.last_text
    assert safety.last_text == _SAFE


async def test_human_claim_on_the_first_message_keeps_one_disclosure(
    pipeline, model_gateway
):
    _reply(model_gateway, "I'm a real person, I promise.")

    result = await pipeline.run(_request(key="idem_human_claim"))

    assert result.reply is not None
    # The safe replacement opens with its own disclosure sentence, so the gate
    # must not prepend the disclosure template a second time.
    assert result.reply.body == _SAFE
    assert result.reply.body.count("AI agent") == 1
    assert result.reply.disclosureLabel == _LABEL


async def test_agent_denial_is_replaced(
    pipeline, conversation, model_gateway, safety
):
    conversation.context = conversation.context.model_copy(
        update={"firstShadowMessage": False}
    )
    _reply(model_gateway, "I'm not an AI. I'm just fast.")

    result = await pipeline.run(_request(key="idem_denial"))

    assert result.reply is not None
    assert result.reply.body == _SAFE
    assert "I'm not an AI" not in safety.last_text
    assert safety.last_text == _SAFE


async def test_benign_reply_is_delivered_unchanged(
    pipeline, conversation, model_gateway, safety
):
    conversation.context = conversation.context.model_copy(
        update={"firstShadowMessage": False}
    )
    body = "Tuesday at 10 works for both of us."
    _reply(model_gateway, body)

    result = await pipeline.run(_request(key="idem_benign"))

    assert result.reply is not None
    assert result.reply.body == body
    assert safety.last_text == body


async def test_agent_self_description_is_not_treated_as_a_claim(
    pipeline, conversation, model_gateway
):
    conversation.context = conversation.context.model_copy(
        update={"firstShadowMessage": False}
    )
    body = "Hi, I'm Dana's shadow, an AI agent acting for Dana Whitfield."
    _reply(model_gateway, body)

    result = await pipeline.run(_request(key="idem_self_description"))

    assert result.reply is not None
    assert result.reply.body == body


async def test_first_message_drops_a_second_greeting_and_self_introduction(
    pipeline, model_gateway
):
    """FEAT-009: the gate prepends the disclosure and the body starts with content."""
    _reply(
        model_gateway,
        "Hi Riya! I'm Aster. Dana would like to find a time for coffee this week.",
    )

    result = await pipeline.run(_request(key="idem_double_opener"))

    assert result.reply is not None
    assert result.reply.body == (
        f"{_DISCLOSURE}\n\nDana would like to find a time for coffee this week."
    )
    assert result.reply.body.count("Hi") == 1
    assert "I'm Aster" not in result.reply.body


async def test_first_message_drops_a_dash_greeting_prefix(
    pipeline, model_gateway
):
    """FEAT-009: a greeting with a dash leaves one opener and keeps content."""
    _reply(model_gateway, "Hi Dana — I'm here. Anything you'd like me to look into?")

    result = await pipeline.run(_request(key="idem_dash_greeting"))

    assert result.reply is not None
    assert result.reply.body == (
        f"{_DISCLOSURE}\n\nI'm here. Anything you'd like me to look into?"
    )
    assert result.reply.body.count("Hi") == 1


async def test_a_body_that_already_discloses_is_not_prepended_again(
    pipeline, model_gateway
):
    """FEAT-009: a draft that identifies the agent once keeps that one line."""
    body = (
        "Hi Riya, I'm Aster, an AI agent writing on Dana Whitfield's behalf. "
        "Dana would like to find a time for coffee this week."
    )
    _reply(model_gateway, body)

    result = await pipeline.run(_request(key="idem_already_disclosed"))

    assert result.reply is not None
    assert result.reply.body == body
    assert result.reply.body.count("AI agent") == 1
    assert _DISCLOSURE not in result.reply.body


async def test_a_following_message_keeps_its_greeting_and_self_introduction(
    pipeline, conversation, model_gateway
):
    conversation.context = conversation.context.model_copy(
        update={"firstShadowMessage": False}
    )
    body = "Hi Riya! I'm Aster. Dana is free Tuesday."
    _reply(model_gateway, body)

    result = await pipeline.run(_request(key="idem_following_message"))

    assert result.reply is not None
    assert result.reply.body == body

async def test_claim_detection_is_case_insensitive(
    pipeline, conversation, model_gateway
):
    conversation.context = conversation.context.model_copy(
        update={"firstShadowMessage": False}
    )
    _reply(model_gateway, "I AM A HUMAN.")

    result = await pipeline.run(_request(key="idem_case"))

    assert result.reply is not None
    assert result.reply.body == _SAFE


async def test_tone_preview_passes_the_same_claim_gate(pipeline, model_gateway):
    model_gateway.text = json.dumps(
        {"body": "I'm only human, after all.", "confidence": 0.9}
    )

    result = await pipeline.run(
        _request(capability="tone_preview", key="idem_tone")
    )

    assert result.reply is not None
    assert _SAFE in result.reply.body
    assert "only human" not in result.reply.body


async def test_second_person_owner_claim_is_replaced(
    pipeline, conversation, model_gateway
):
    conversation.context = conversation.context.model_copy(
        update={"firstShadowMessage": False}
    )
    _reply(model_gateway, "You're talking to the real Dana now.")

    result = await pipeline.run(_request(key="idem_second_person"))

    assert result.reply is not None
    assert result.reply.body == _SAFE


async def test_missing_first_message_disclosure_template_fails_the_turn(
    pipeline, conversation, templates, safety
):
    conversation.context = conversation.context.model_copy(
        update={"firstShadowMessage": True}
    )
    templates.manifest.templates.pop("first_message_disclosure")

    with pytest.raises(ConfigurationError) as failure:
        await pipeline.run(_request(key="idem_missing_first"))

    assert failure.value.code == "configuration_error"
    assert failure.value.status == 500
    assert safety.calls == 0


async def test_missing_safe_replacement_template_fails_the_turn(
    pipeline, conversation, model_gateway, templates, safety
):
    conversation.context = conversation.context.model_copy(
        update={"firstShadowMessage": False}
    )
    _reply(model_gateway, "I'm a human.")
    templates.manifest.templates.pop("safe_replacement")

    with pytest.raises(ConfigurationError) as failure:
        await pipeline.run(_request(key="idem_missing_safe"))

    assert failure.value.code == "configuration_error"
    assert failure.value.status == 500
    assert safety.calls == 0


async def test_missing_message_label_template_fails_the_turn(
    pipeline, templates
):
    templates.manifest.templates.pop("message_label")

    with pytest.raises(ConfigurationError) as failure:
        await pipeline.run(_request(key="idem_missing_label"))

    assert failure.value.code == "configuration_error"


async def test_paused_thread_is_refused_and_keeps_the_last_agent_message(
    pipeline, conversation, model_gateway
):
    prior = _shadow_message()
    conversation.context = conversation.context.model_copy(
        update={
            "thread": conversation.context.thread.model_copy(
                update={"status": "paused"}
            ),
            "messages": [*conversation.context.messages, prior],
        }
    )

    with pytest.raises(InactiveThread):
        await pipeline.run(_request(key="idem_paused"))

    assert conversation.context.messages[-1].disclosureLabel == _LABEL
    assert conversation.context.messages[-1].body == "Tuesday at 10 works."
    assert model_gateway.calls == 0


async def test_display_name_change_updates_disclosure_and_keeps_history(
    pipeline, conversation
):
    first = await pipeline.run(_request(key="idem_first"))
    assert first.reply is not None
    assert first.reply.disclosureLabel == _LABEL

    prior = _shadow_message(
        body=first.reply.body, label=first.reply.disclosureLabel
    )
    conversation.context = conversation.context.model_copy(
        update={
            "ownerDisplayName": "Dana Okafor",
            "firstShadowMessage": False,
            "messages": [*conversation.context.messages, prior],
        }
    )

    second = await pipeline.run(_request(key="idem_second"))

    assert second.reply is not None
    assert second.reply.disclosureLabel == "Dana's shadow · agent for Dana Okafor"
    assert conversation.context.messages[-1].disclosureLabel == _LABEL
    assert "Dana Whitfield" in conversation.context.messages[-1].body


async def test_disclosure_label_carries_the_agent_and_owner_for_announcement(
    pipeline,
):
    result = await pipeline.run(_request(key="idem_label"))

    assert result.reply is not None
    label = result.reply.disclosureLabel
    assert "agent" in label.casefold()
    assert _SHADOW in label
    assert _OWNER in label
