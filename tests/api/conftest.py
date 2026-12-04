"""Cross-area API acceptance suite configuration.

The integration module imports the gateway package, which lives under
``services/api``. Add that directory to ``sys.path`` so ``import app`` resolves
for the whole-workspace pytest invocation as well as a scoped run.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
_API_ROOT = REPO_ROOT / "services" / "api"
if str(_API_ROOT) not in sys.path:
    sys.path.insert(0, str(_API_ROOT))
