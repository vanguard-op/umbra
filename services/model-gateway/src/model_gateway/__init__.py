"""Umbra Model Gateway (C-004).

One pinned-model interface for generation, classification, and embeddings. The
gateway holds no prompt text, feature logic, or owner content; it routes a
capability to its configured pin, accounts for tokens and cost, and returns the
contract's typed failures.
"""

__version__ = "0.0.0"
