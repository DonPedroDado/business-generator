from dataclasses import dataclass
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class CompanyIdentity(BaseModel):
    """Structured company identity — generated from ingested documents."""

    company_name: str = Field(..., max_length=200)
    industry: str = Field(..., max_length=200)
    core_products: list[str] = Field(..., min_length=1, max_length=10)
    differentiators: list[str] = Field(..., min_length=1, max_length=10)
    strategic_priorities: list[str] = Field(..., min_length=1, max_length=10)
    additional_context: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("core_products", "differentiators", "strategic_priorities", mode="before")
    @classmethod
    def non_empty_list(cls, v: list) -> list:
        if not isinstance(v, list) or len(v) == 0:
            raise ValueError("must be a non-empty list")
        return v


@dataclass
class IdentityVersion:
    """Represents a row in the identity_versions SQLite table."""

    id: int
    version_num: int
    status: str
    pinned_at: Optional[str]
    data_json: str
    source_chunks_json: str
