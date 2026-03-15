"""business_generator.retrieval — public facade for score fusion.

Plan 01 exports: fuse_scores, FusedChunk, FusedResult, RetrievalError, _compute_split
Plan 02 will add: query_fused, get_collection_status
"""
from business_generator.retrieval.score_fusion import (
    fuse_scores,
    FusedChunk,
    FusedResult,
    RetrievalError,
    _compute_split,  # internal but useful for query.py
)

__all__ = [
    "fuse_scores",
    "FusedChunk",
    "FusedResult",
    "RetrievalError",
    "_compute_split",
]
