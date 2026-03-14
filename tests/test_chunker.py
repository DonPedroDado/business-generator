from business_generator.ingestion.chunker import is_valid_chunk, token_count, non_ascii_ratio


def test_empty_chunk_is_invalid():
    assert not is_valid_chunk("")


def test_short_chunk_under_20_tokens_is_invalid():
    # "hello world" is ~2 tokens — well under 20
    assert not is_valid_chunk("hello world")


def test_chunk_meeting_minimum_tokens_is_valid():
    # 30 repeated words easily exceeds 20 tokens
    text = "market analysis data point revenue growth " * 6
    assert is_valid_chunk(text)


def test_high_non_ascii_ratio_is_invalid():
    # All non-ASCII characters (e.g. Chinese/garbled)
    text = "â" * 200
    assert not is_valid_chunk(text)


def test_quality_gate():
    """Combined gate: short AND garbled both caught."""
    assert not is_valid_chunk("â" * 5)   # short + garbled
    assert not is_valid_chunk("â" * 300)  # long but garbled
    assert not is_valid_chunk("ok " * 3)  # too short (< 20 tokens)
