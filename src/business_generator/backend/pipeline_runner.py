"""Async pipeline stub — yields StageEvent objects.

Real implementation fills in during plan 07-04.
"""

import asyncio
import json
from typing import TYPE_CHECKING, AsyncIterator

if TYPE_CHECKING:
    from business_generator.backend.server import AnalyzeRequest, StageEvent


async def run_pipeline(request, reddit_client) -> AsyncIterator[str]:
    """Async generator stub — yields JSON-serialized StageEvent strings.

    Yields a single 'done' event with empty payload.
    Phase 07-04 fills in the real pipeline logic.
    """
    await asyncio.sleep(0.1)
    event_data = {
        "stage": "done",
        "status": "done",
        "message": "Pipeline complete",
        "elapsed_s": 0.1,
        "payload": {},
    }
    yield json.dumps(event_data)
