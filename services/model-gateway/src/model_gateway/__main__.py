"""Process entrypoint for the Umbra Model Gateway."""

from __future__ import annotations

import uvicorn


def main() -> None:
    """Start the gateway ASGI server."""
    uvicorn.run("model_gateway.app:app", host="127.0.0.1", port=8080)


if __name__ == "__main__":
    main()
