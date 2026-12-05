"""Counterpart projections through the identity service (C-001; FEAT-003)."""

from __future__ import annotations

from types import SimpleNamespace

from app.errors import ProblemException
from app.friends.counterparts import IdentityCounterparts


class FakeIdentity:
    """The identity service's account read, with a closed account raising."""

    def __init__(self, accounts: dict[str, SimpleNamespace]) -> None:
        self._accounts = accounts

    async def get_me(self, *, user_id: str) -> SimpleNamespace:
        account = self._accounts.get(user_id)
        if account is None:
            raise ProblemException(status=401, detail="The session is no longer valid.")
        if account.status != "active":
            raise ProblemException(status=403, detail="This account is not available.")
        return account


async def test_counterpart_is_projected_from_the_identity_service() -> None:
    dana = SimpleNamespace(
        id="dana",
        display_name="Dana Whitfield",
        photo_url="users/dana/photo.jpg",
        status="active",
    )
    counterparts = IdentityCounterparts(FakeIdentity({"dana": dana}))

    summary = await counterparts.get("dana")

    assert summary is not None
    assert summary.id == "dana"
    assert summary.displayName == "Dana Whitfield"
    # C-001 revision 2: UserSummary.photoUrl is withdrawn because the photo read
    # is owner-scoped; the identity row's object key must never be projected.
    assert summary.model_dump() == {"id": "dana", "displayName": "Dana Whitfield"}
    assert "photo" not in summary.model_dump_json().lower()
    assert "users/dana/photo.jpg" not in summary.model_dump_json()


async def test_closed_accounts_have_no_counterpart_summary() -> None:
    deleted = SimpleNamespace(id="gone", display_name="Gone", photo_url=None, status="deleted")
    counterparts = IdentityCounterparts(FakeIdentity({"gone": deleted}))

    assert await counterparts.get("missing") is None
    assert await counterparts.get("gone") is None
    assert await counterparts.get_many({"gone", "missing"}) == {}
