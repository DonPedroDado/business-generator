"""business_generator.retrieval — public facade for score fusion and query orchestration.

Plan 01 exports: fuse_scores, FusedChunk, FusedResult, RetrievalError
Plan 02 adds:   query_fused, get_collection_status
"""
from business_generator.retrieval.score_fusion import (
    fuse_scores,
    FusedChunk,
    FusedResult,
    RetrievalError,
    _compute_split,  # internal but useful for query.py
)
from business_generator.retrieval.query import query_fused, get_collection_status

__all__ = [
    "fuse_scores",
    "FusedChunk",
    "FusedResult",
    "RetrievalError",
    "query_fused",
    "get_collection_status",
]
