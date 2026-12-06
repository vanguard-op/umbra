"""Minimum-scope computation and exact token matching (C-006, FEAT-006)."""

from __future__ import annotations

from conftest import credentials

from app.oauth.scopes import granted_scopes, has_scope, missing_scopes, required_scopes
from app.providers.google import GoogleAdapter
from app.providers.microsoft import BASE_SCOPES, MicrosoftAdapter


def test_google_scope_union_is_minimum_and_deduplicated():
    adapter = GoogleAdapter(credentials("google"))

    scopes = required_scopes(adapter)

    assert scopes == (
        "https://www.googleapis.com/auth/gmail.send",
        "https://www.googleapis.com/auth/calendar.events",
    )


def test_microsoft_scope_union_is_exact_tokens():
    adapter = MicrosoftAdapter(credentials("microsoft"))

    scopes = required_scopes(adapter)

    assert scopes == ("Mail.Send", "Calendars.ReadWrite")
    assert BASE_SCOPES == ("offline_access",)


def test_granted_scope_matching_is_not_prefix_based():
    granted = "Mail.Send.Read Calendars.ReadWrite"

    assert has_scope(granted, "Calendars.ReadWrite")
    assert not has_scope(granted, "Mail.Send")
    assert missing_scopes(granted, ("Mail.Send", "Calendars.ReadWrite")) == ("Mail.Send",)


def test_scope_string_splits_spaces_and_commas():
    assert granted_scopes("a b,c") == frozenset({"a", "b", "c"})
