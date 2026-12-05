"""Test configuration for the Evaluation Harness.

The workspace-wide pytest invocation runs from the repository root, so the
package's ``src`` directory is added to ``sys.path`` here. No test opens a socket
or reaches a live model; the runtime hook and the Model Gateway are doubles.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))
