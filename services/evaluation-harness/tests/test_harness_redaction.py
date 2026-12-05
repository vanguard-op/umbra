"""Owner content is detected at dataset load and redacted from recorded output."""

from __future__ import annotations

from evaluation_harness.redaction import find_owner_data, redact


def test_findings_name_the_path_and_pattern_not_the_value() -> None:
    findings = find_owner_data({"input": {"statement": "Mail dana@example.com"}})

    assert findings == ["$.input.statement: email address"]
    assert "dana@example.com" not in " ".join(findings)


def test_emails_phones_and_handles_are_redacted() -> None:
    cleaned, count = redact(
        {
            "body": "Ask @dana or call 555 123 4567; email dana@example.com.",
        }
    )

    assert count == 1
    assert "dana@example.com" not in cleaned["body"]
    assert "555 123 4567" not in cleaned["body"]
    assert "@dana" not in cleaned["body"]
    assert "[redacted]" in cleaned["body"]


def test_an_iso_date_is_not_mistaken_for_a_phone_number() -> None:
    findings = find_owner_data({"statement": "The review is on 2026-12-05."})

    assert findings == []
