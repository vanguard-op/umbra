"""Connected accounts (FEAT-006, C-001, Screen 14).

The module owns the three contract paths: listing grants, starting a provider
consent request, and revoking a grant. The connector service owns the grants,
their token material, the consent callback, and the vault; this module asks it
for a signed consent URL, for the owner's grants, and for a revocation.
"""

from __future__ import annotations

__all__: list[str] = []
