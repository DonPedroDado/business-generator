"""FastAPI backend server for Market Trend Analyzer.

Endpoints:
  GET  /health  — liveness probe
  POST /analyze — SSE stream of StageEvent objects
"""

import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sse_starlette import EventSourceResponse

logger = logging.getLogger(__name__)


class StageEvent(BaseModel):
    stage: str  # "news" | "stock" | "reddit" | "edgar" | "rss" | "trends" | "blend" | "report" | "done" | "error"
    status: Literal["running", "done", "failed"]
    message: str
    elapsed_s: float
    payload: dict = {}


class AnalyzeRequest(BaseModel):
    question: str
    blend_ratio: float  # 0.0 to 1.0


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize asyncpraw on startup, close on shutdown."""
    client_id = os.getenv("REDDIT_CLIENT_ID")
    client_secret = os.getenv("REDDIT_CLIENT_SECRET")
    user_agent = os.getenv("REDDIT_USER_AGENT")

    if client_id and client_secret and user_agent:
        try:
            import asyncpraw

            app.state.reddit = asyncpraw.Reddit(
                client_id=client_id,
                client_secret=client_secret,
                user_agent=user_agent,
            )
        except Exception as exc:
            logger.warning("Failed to initialise asyncpraw: %s", exc)
            app.state.reddit = None
    else:
        logger.warning(
            "Reddit env vars not set (REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET / REDDIT_USER_AGENT) — Reddit fetcher disabled"
        )
        app.state.reddit = None

    yield

    if app.state.reddit is not None:
        await app.state.reddit.close()


app = FastAPI(lifespan=lifespan)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.post("/analyze")
async def analyze(request: AnalyzeRequest) -> EventSourceResponse:
    """Stream analysis stages as SSE events."""
    if not request.question.strip():
        raise HTTPException(status_code=422, detail="question must not be empty")

    from business_generator.backend import pipeline_runner

    async def event_generator() -> AsyncIterator[str]:
        async for event_json in pipeline_runner.run_pipeline(request, app.state.reddit):
            yield event_json

    return EventSourceResponse(event_generator())
