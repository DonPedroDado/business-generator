"""Citation grounding verifier — REPORT-04.

Provides:
  - extract_citation_indices: regex extraction of [N] citation numbers from text
  - verify_citations: range check returning phantom indices
  - call_with_citation_retry: LLM call with citation correction retry loop
"""
import re

import litellm

from business_generator.config_loader import _build_litellm_kwargs
from business_generator.report import ReportError


def extract_citation_indices(text: str) -> set[int]:
    """Extract all [N] citation indices from text.

    Args:
        text: Narrative text that may contain [N] style citations.

    Returns:
        Set of integer indices found. Deduplicates repeated citations.
    """
    return {int(m) for m in re.findall(r'\[(\d+)\]', text)}


def verify_citations(narrative: str, chunk_count: int) -> list[int]:
    """Return phantom citation indices — those outside the valid range 1..chunk_count.

    Args:
        narrative: LLM-generated narrative text.
        chunk_count: Number of retrieved chunks; valid citations are 1..chunk_count.

    Returns:
        List of out-of-range indices. Empty list means all citations are valid
        (including the case where there are no citations at all).
    """
    found = extract_citation_indices(narrative)
    return [n for n in found if not (1 <= n <= chunk_count)]


def call_with_citation_retry(
    messages: list[dict],
    config: dict,
    chunk_count: int,
    max_retries: int = 2,
) -> str:
    """Call the LLM with automatic citation correction retries.

    On each attempt:
      1. Calls litellm.completion using _build_litellm_kwargs.
      2. Checks for phantom citations via verify_citations.
      3. If no phantoms — returns the narrative immediately.
      4. If phantoms found and retries remain — appends a corrective instruction
         to a new messages list (never mutates the original list) and retries.
      5. After max_retries failed attempts — raises ReportError.

    Args:
        messages: Initial messages list. Never mutated.
        config: Validated LLM config dict.
        chunk_count: Number of retrieved chunks for citation range validation.
        max_retries: Maximum number of retry attempts (default 2 = 3 total calls).

    Returns:
        Narrative string from the first successful (phantom-free) LLM response.

    Raises:
        ReportError: After max_retries retries all still produce phantom citations.
    """
    current_messages = messages
    phantoms: list[int] = []

    for attempt in range(max_retries + 1):
        response = litellm.completion(**_build_litellm_kwargs(config, current_messages))
        narrative: str = response.choices[0].message.content
        phantoms = verify_citations(narrative, chunk_count)

        if not phantoms:
            return narrative

        if attempt < max_retries:
            retry_instruction = (
                f"You cited {phantoms} but only sources [1]–[{chunk_count}] exist. "
                "Revise to cite only valid sources."
            )
            current_messages = current_messages + [
                {"role": "assistant", "content": narrative},
                {"role": "user", "content": retry_instruction},
            ]

    raise ReportError(f"Phantom citations after {max_retries} retries: {phantoms}")
