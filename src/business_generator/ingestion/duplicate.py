import hashlib
from datetime import datetime, timezone


def compute_doc_id(content: bytes) -> str:
    """Return 'sha256:<hex>' — stable content-based document identifier."""
    return "sha256:" + hashlib.sha256(content).hexdigest()


def replace_if_exists(collection, doc_id: str) -> int:
    """Delete all chunks for doc_id. Returns count deleted. Safe to call if doc_id absent."""
    existing = collection.get(where={"doc_id": doc_id}, include=[])
    if existing["ids"]:
        collection.delete(where={"doc_id": doc_id})
        return len(existing["ids"])
    return 0


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
