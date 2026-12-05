"""Umbra Shadow Runtime (C-003).

The runtime runs one fixed turn pipeline per request: intake, session load,
context assembly, pinned-model generation, Pydantic validation, output gates,
and one typed result. Provider and domain-service calls live only in
``shadow_runtime.clients``.

The ADK minor version is pinned in ``pyproject.toml``; the package mirrors that
pin here so startup can refuse a mismatched installation before a turn runs
(``docs/Umbra/architecture.md``).
"""

from __future__ import annotations

__version__ = "0.0.0"

# Keep in step with the google-adk pin in pyproject.toml. The contract test
# asserts the two values agree so an upgrade cannot drift silently.
ADK_VERSION_PIN = "2.15.1"
