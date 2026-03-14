from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class IngestStatus(Enum):
    SUCCESS = "success"
    PARTIAL = "partial"    # some pages/sections failed; chunks_stored > 0
    FAILURE = "failure"    # nothing was ingested; chunks_stored == 0


@dataclass
class IngestResult:
    status: IngestStatus
    doc_id: str               # "sha256:<hex>" — stable content-based identifier
    filename: str
    chunks_stored: int
    chunks_discarded: int
    warnings: list[str] = field(default_factory=list)
    error: Optional[str] = None  # human-readable; set on FAILURE only
