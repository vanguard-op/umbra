"""Memory extraction orchestration for FEAT-002.

The runtime turns a validated extraction draft into C-003 memory candidates. It
never writes a ``ShadowMemory`` record: the Memory Service owns the record, the
lifecycle, and the vector index, and the owner confirms a candidate before it
becomes active.
"""

from shadow_runtime.memory.extraction import (
    ExtractionOutcome,
    NotSavedReason,
    extract_candidates,
    extraction_failed,
    normalize_statement,
)

__all__ = [
    "ExtractionOutcome",
    "NotSavedReason",
    "extract_candidates",
    "extraction_failed",
    "normalize_statement",
]
