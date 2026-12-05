"""Process entrypoint: ``uv run python -m shadow_runtime``."""

from __future__ import annotations

import uvicorn

from shadow_runtime.config import get_settings
from shadow_runtime.telemetry.logging import configure_logging


def main() -> None:
    """Start the Shadow Runtime ASGI server."""
    settings = get_settings()
    configure_logging(settings.log_level)
    uvicorn.run(
        "shadow_runtime.app:app",
        host=settings.host,
        port=settings.port,
        log_config=None,
    )


if __name__ == "__main__":
    main()
