"""Small web/API service for the Lauki voice assistant."""

from __future__ import annotations

import json
import os
import re
import time
from collections import defaultdict, deque
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from livekit import api
from pydantic import BaseModel, Field

load_dotenv()

ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web"
AGENT_NAME = os.getenv("LIVEKIT_AGENT_NAME", "lauki-support-agent")
RATE_WINDOW_SECONDS = 60
RATE_MAX_REQUESTS = 12
request_times: dict[str, deque[float]] = defaultdict(deque)

app = FastAPI(title="Lauki Voice Assistant", docs_url=None, redoc_url=None)
app.mount("/assets", StaticFiles(directory=WEB_DIR), name="assets")


class SessionRequest(BaseModel):
    name: str = Field(default="Guest", max_length=48)
    topic: str = Field(default="other", max_length=16)


TOPIC_IDS = {"plan", "bill", "coverage", "other"}


@app.get("/", include_in_schema=False)
async def home() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/healthz", include_in_schema=False)
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/session")
async def create_session(payload: SessionRequest, request: Request) -> dict[str, str]:
    topic = payload.topic if payload.topic in TOPIC_IDS else "other"
    now = time.monotonic()
    client_ip = request.client.host if request.client else "unknown"
    window = request_times[client_ip]
    while window and now - window[0] > RATE_WINDOW_SECONDS:
        window.popleft()
    if len(window) >= RATE_MAX_REQUESTS:
        raise HTTPException(status_code=429, detail="Please wait a moment before starting another call.")
    window.append(now)

    livekit_url = os.getenv("LIVEKIT_URL", "").strip()
    api_key = os.getenv("LIVEKIT_API_KEY", "").strip()
    api_secret = os.getenv("LIVEKIT_API_SECRET", "").strip()
    if not all((livekit_url, api_key, api_secret)):
        raise HTTPException(status_code=503, detail="Voice service is not configured yet.")

    safe_name = re.sub(r"[^\w .'-]", "", payload.name, flags=re.UNICODE).strip() or "Guest"
    identity = f"guest-{uuid4().hex[:12]}"
    room_name = f"lauki-{uuid4().hex[:14]}"
    token = (
        api.AccessToken(api_key, api_secret)
        .with_identity(identity)
        .with_name(safe_name[:48])
        .with_ttl(timedelta(minutes=15))
        .with_grants(
            api.VideoGrants(
                room_join=True,
                room=room_name,
                can_publish=True,
                can_subscribe=True,
                can_publish_data=True,
            )
        )
        .with_room_config(
            api.RoomConfiguration(
                agents=[
                api.RoomAgentDispatch(
                    agent_name=AGENT_NAME,
                    metadata=json.dumps({"topic": topic}),
                )
            ]
            )
        )
        .to_jwt()
    )
    return {"serverUrl": livekit_url, "participantToken": token, "roomName": room_name}

