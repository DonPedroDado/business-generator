from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from business_generator.identity.models import CompanyIdentity


class IdentityStatus(Enum):
    SUCCESS = "success"
    NO_DOCUMENTS = "no_documents"       # no docs ingested yet
    LLM_ERROR = "llm_error"            # API failure or config error
    VALIDATION_ERROR = "validation_error"  # LLM returned invalid/malformed JSON
    NOT_FOUND = "not_found"            # no approved identity exists


@dataclass
class IdentityResult:
    """Return type for all identity operations — mirrors IngestResult pattern."""

    status: IdentityStatus
    identity: Optional[CompanyIdentity] = None
    version_num: Optional[int] = None
    diff: Optional[str] = None                          # unified diff string (regeneration only)
    source_chunks: list[str] = field(default_factory=list)  # chunk IDs used
    error: Optional[str] = None
