import tiktoken
from business_generator.config import (
    CHUNK_MIN_TOKENS, CHUNK_MAX_NON_ASCII_RATIO,
    CHUNK_TARGET_TOKENS, CHUNK_OVERLAP_TOKENS,
)

_ENCODER = tiktoken.get_encoding("cl100k_base")


def token_count(text: str) -> int:
    return len(_ENCODER.encode(text))


def non_ascii_ratio(text: str) -> float:
    if not text:
        return 1.0
    non_ascii = sum(1 for c in text if ord(c) > 127)
    return non_ascii / len(text)


def is_valid_chunk(
    text: str,
    min_tokens: int = CHUNK_MIN_TOKENS,
    max_non_ascii: float = CHUNK_MAX_NON_ASCII_RATIO,
) -> bool:
    """Return True if chunk meets quality thresholds (locked decisions from CONTEXT.md)."""
    if token_count(text) < min_tokens:
        return False
    if non_ascii_ratio(text) > max_non_ascii:
        return False
    return True


def chunk_text(
    text: str,
    target_tokens: int = CHUNK_TARGET_TOKENS,
    overlap_tokens: int = CHUNK_OVERLAP_TOKENS,
) -> list[str]:
    """
    Split text into ~target_tokens chunks with overlap, filtering invalid chunks.

    Splits at paragraph boundaries (double-newline). Returns [] for texts with
    fewer than CHUNK_MIN_TOKENS tokens or > 30% non-ASCII content.
    Discards individual chunks that fail is_valid_chunk.

    Used by Phase 4 market_ingestion.py to chunk FetchResult.documents before
    storing in the market_data ChromaDB collection.
    """
    if not text or not is_valid_chunk(text, min_tokens=CHUNK_MIN_TOKENS):
        return []

    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if not paragraphs:
        return []

    raw_chunks: list[str] = []
    current_parts: list[str] = []
    current_tokens = 0
    overlap_tail = ""

    for para in paragraphs:
        para_tokens = token_count(para)
        if current_tokens + para_tokens > target_tokens and current_parts:
            raw_chunk = overlap_tail + "\n\n".join(current_parts)
            raw_chunks.append(raw_chunk)
            # Build overlap tail from end of current chunk
            combined = "\n\n".join(current_parts)
            words = combined.split()
            overlap_word_count = max(1, overlap_tokens * 3 // 4)
            overlap_tail = " ".join(words[-overlap_word_count:]) + "\n\n" if words else ""
            current_parts = [para]
            current_tokens = para_tokens
        else:
            current_parts.append(para)
            current_tokens += para_tokens

    if current_parts:
        raw_chunks.append(overlap_tail + "\n\n".join(current_parts))

    return [c for c in raw_chunks if is_valid_chunk(c)]
