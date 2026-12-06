"""The connector store holds metadata and an opaque reference only (C-006)."""

from __future__ import annotations

from app.db.models import Connection


def test_connection_table_has_no_token_material_column():
    columns = set(Connection.__table__.columns.keys())

    assert columns == {
        "id",
        "user_id",
        "provider",
        "scopes",
        "status",
        "token_ref",
        "connected_at",
        "revoked_at",
    }
    for forbidden in (
        "access_token",
        "refresh_token",
        "authorization_code",
        "ciphertext",
        "card_number",
    ):
        assert forbidden not in columns
