"""Local one-hop proxy to the OpenCode Go inference API.

The chat route needs the session header the key is scoped to; the model gateway
only speaks plain OpenAI, so this injects it. The key is read from OC_KEY_FILE.
"""

import os

import httpx
from fastapi import FastAPI, Request, Response

app = FastAPI()
BASE = "https://opencode.ai/inference/go/openai/v1"
KEY_FILE = os.environ.get("OC_KEY_FILE", "/tmp/umbra-dev/oc_key")
KEY = open(KEY_FILE).read().strip()


@app.post("/{path:path}")
async def forward(path: str, request: Request) -> Response:
    body = await request.body()
    headers = {
        "Authorization": f"Bearer {KEY}",
        "Content-Type": "application/json",
        "x-opencode-session": "umbra-local-agent",
        "User-Agent": "umbra-agent/0.1",
    }
    async with httpx.AsyncClient(timeout=90) as client:
        upstream = await client.post(f"{BASE}/{path}", content=body, headers=headers)
    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        media_type=upstream.headers.get("content-type", "application/json"),
    )