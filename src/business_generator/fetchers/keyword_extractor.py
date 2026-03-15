"""LLM-based keyword and ticker extraction from user's strategic question.

Both functions are synchronous — LLM calls are fast and the asyncio.to_thread
wrapping is the caller's responsibility if called from async context.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import litellm

from business_generator.config import CONFIG_PATH
from business_generator.config_loader import ConfigError, _build_litellm_kwargs, load_llm_config, validate_llm_config

logger = logging.getLogger(__name__)

# Expose for test patching
_CONFIG_PATH: Path = CONFIG_PATH

_KEYWORD_PROMPT = (
    "Extract 2-3 concise market research search terms from this strategic question. "
    "Return ONLY a JSON array of strings, no explanation. "
    "Question: {question}"
)

_TICKER_PROMPT = (
    "Extract up to {max_tickers} ticker symbols for publicly traded companies "
    "relevant to this market question. "
    'Return ONLY a JSON array of uppercase ticker strings (e.g. ["AAPL","MSFT"]), '
    "or [] if none. "
    "Question: {question}"
)


def _call_llm(prompt: str) -> str:
    """Load config, validate, call litellm, return raw response content string."""
    config = load_llm_config(_CONFIG_PATH)
    validate_llm_config(config)  # raises ConfigError if invalid
    messages = [{"role": "user", "content": prompt}]
    kwargs = _build_litellm_kwargs(config, messages)
    # Override for extraction tasks — fast, structured output
    kwargs["max_tokens"] = 100
    kwargs["temperature"] = 0
    response = litellm.completion(**kwargs)
    return response.choices[0].message.content


def extract_keywords(question: str, max_keywords: int = 3) -> list[str]:
    """Return 2-3 market research search terms extracted from the strategic question.

    Calls the configured LLM to extract keywords. The same terms are reused
    across NewsAPI, Reddit, and Google Trends (no per-fetcher variation).

    Args:
        question: The user's strategic question (e.g. "Should we expand into SEA?").
        max_keywords: Maximum number of keywords to return (default 3).

    Returns:
        List of search term strings, length <= max_keywords.

    Raises:
        ConfigError: If LLM configuration is missing or invalid.
    """
    prompt = _KEYWORD_PROMPT.format(question=question)
    try:
        content = _call_llm(prompt)
        keywords: list[str] = json.loads(content)
        return keywords[:max_keywords]
    except ConfigError:
        raise
    except (json.JSONDecodeError, ValueError, TypeError) as exc:
        logger.warning("extract_keywords: JSON parse error (%s) — falling back to raw question", exc)
        return [question]


def extract_tickers(question: str, max_tickers: int = 3) -> list[str]:
    """Return relevant publicly-traded company tickers from the strategic question.

    LLM extracts ticker symbols for companies relevant to the user's market question
    (not the user's own company — e.g., major players in the target market).

    Args:
        question: The user's strategic question.
        max_tickers: Maximum number of tickers to return (default 3).

    Returns:
        Deduplicated list of uppercase ticker strings, length <= max_tickers.
        Returns [] if LLM returns no tickers or parse fails.

    Raises:
        ConfigError: If LLM configuration is missing or invalid.
    """
    prompt = _TICKER_PROMPT.format(max_tickers=max_tickers, question=question)
    try:
        content = _call_llm(prompt)
        tickers: list[str] = json.loads(content)
        # Deduplicate while preserving order, normalize to uppercase
        seen: set[str] = set()
        deduped: list[str] = []
        for t in tickers:
            upper = str(t).upper()
            if upper not in seen:
                seen.add(upper)
                deduped.append(upper)
        return deduped[:max_tickers]
    except ConfigError:
        raise
    except (json.JSONDecodeError, ValueError, TypeError) as exc:
        logger.warning("extract_tickers: JSON parse error (%s) — returning empty list", exc)
        return []
