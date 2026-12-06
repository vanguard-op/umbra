"""Synthetic load accounts and the guards that keep a run off production data.

The harness only understands fabricated accounts. Addresses live under the
reserved ``load.umbra.test`` domain, identifiers carry the run namespace, and
the environment label must be ``development`` or ``staging``. A production label
or a production-looking host is refused before any write happens, so a mistyped
workflow input cannot point the seeder at live owner data.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from urllib.parse import urlparse

SYNTHETIC_EMAIL_DOMAIN = "load.umbra.test"
"""Reserved test domain; every account the harness creates uses it."""

ALLOWED_ENVIRONMENTS = frozenset({"development", "staging"})
_PRODUCTION_MARKERS = ("prod", "production", "live")
_RUN_ID = re.compile(r"^[a-z0-9][a-z0-9-]{5,40}$")


@dataclass(frozen=True)
class SyntheticAccount:
    """One fabricated owner, its shadow, its open thread, and its session."""

    index: int
    user_id: str
    shadow_id: str
    thread_id: str
    email: str
    token: str = field(repr=False)
    token_expires_at: datetime

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}


def validate_run_id(value: str) -> str:
    """Return a safe run namespace or raise."""
    run_id = value.strip().lower()
    if not _RUN_ID.fullmatch(run_id):
        raise ValueError(
            "run id must be 6-40 lowercase letters, digits, or hyphens"
        )
    return run_id


def synthetic_email(run_id: str, index: int) -> str:
    """Return one namespaced fabricated address."""
    return f"load.{run_id}.{index}@{SYNTHETIC_EMAIL_DOMAIN}"


def assert_synthetic_email(email: str) -> None:
    """Refuse any address outside the reserved load domain."""
    if not email.endswith(f"@{SYNTHETIC_EMAIL_DOMAIN}"):
        raise ValueError(
            "the load harness only accepts addresses under "
            f"@{SYNTHETIC_EMAIL_DOMAIN}"
        )


def assert_non_production(*, environment: str, base_url: str) -> None:
    """Refuse a production label or a production-looking target host."""
    label = environment.strip().lower()
    if label not in ALLOWED_ENVIRONMENTS:
        raise ValueError(
            "environment must be development or staging; production data and "
            "credentials are out of scope for the load harness"
        )
    host = (urlparse(base_url).hostname or "").lower()
    if not host:
        raise ValueError("base URL must name a host")
    tokens = re.split(r"[.\-]", host)
    if any(marker in tokens for marker in _PRODUCTION_MARKERS) or host in {
        "umbra.app",
        "www.umbra.app",
    }:
        raise ValueError(
            "the target host looks like a production endpoint; refusing to seed "
            "or load it"
        )


__all__ = [
    "ALLOWED_ENVIRONMENTS",
    "SYNTHETIC_EMAIL_DOMAIN",
    "SyntheticAccount",
    "assert_non_production",
    "assert_synthetic_email",
    "synthetic_email",
    "validate_run_id",
]