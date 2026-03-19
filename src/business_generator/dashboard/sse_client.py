"""SSE consumer for analysis streaming from FastAPI backend."""

import json
from typing import Any

import httpx

BACKEND_URL = "http://127.0.0.1:8001"

STAGE_ORDER = ["news", "stock", "reddit", "edgar", "rss", "trends", "blend", "report"]


def _render_stage_log(stages: dict) -> str:
    """Render stage log as a markdown code block.

    Uses STAGE_ORDER. Icons:
      "running" -> "◆ {message}..."
      "done"    -> "✔ {message}  {elapsed_s:.1f}s"
      "failed"  -> "✗ {message}"
      missing   -> "○ {stage_name.capitalize()}"
    """
    lines = []
    for stage_name in STAGE_ORDER:
        if stage_name not in stages:
            lines.append(f"○ {stage_name.capitalize()}")
            continue
        entry = stages[stage_name]
        status = entry.get("status", "")
        message = entry.get("message", "")
        elapsed_s = entry.get("elapsed_s", 0.0)
        if status == "running":
            lines.append(f"◆ {message}...")
        elif status == "done":
            lines.append(f"✔ {message}  {elapsed_s:.1f}s")
        elif status == "failed":
            lines.append(f"✗ {message}")
        else:
            lines.append(f"○ {stage_name.capitalize()}")
    return "\n\n".join(lines)


def stream_analysis(
    question: str, blend_ratio: float, stage_log_placeholder: Any
) -> dict:
    """Stream analysis from backend via SSE, updating stage_log_placeholder.

    Returns the payload dict from the 'done' event.
    Raises RuntimeError on 'error' event.
    """
    stages: dict = {}

    with httpx.stream(
        "POST",
        f"{BACKEND_URL}/analyze",
        json={"question": question, "blend_ratio": blend_ratio},
        timeout=300.0,
    ) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            line = line.strip()
            if not line.startswith("data:"):
                continue
            data_str = line[len("data:"):].strip()
            if not data_str:
                continue
            try:
                event = json.loads(data_str)
            except json.JSONDecodeError:
                continue

            stage = event.get("stage", "")
            status = event.get("status", "")

            if stage == "error":
                raise RuntimeError(event.get("message", "Pipeline error"))

            if stage == "done":
                return event.get("payload", {})

            # Update running stage log
            stages[stage] = {
                "status": status,
                "message": event.get("message", ""),
                "elapsed_s": event.get("elapsed_s", 0.0),
            }
            stage_log_placeholder.markdown(_render_stage_log(stages))

    raise RuntimeError("Stream ended without a completion event")
