"""Connected accounts (FEAT-006, C-001, Screen 14).

The module owns the owner's ``Connection`` rows and the three contract paths:
listing grants, starting a provider consent request, and revoking a grant. The
provider callback, token exchange, and vault write belong to
``services/connectors``; this module stores and clears only the opaque vault
reference.
"""

from __future__ import annotations

__all__: list[str] = []
