import tiktoken
from business_generator.config import CHUNK_MIN_TOKENS, CHUNK_MAX_NON_ASCII_RATIO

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
