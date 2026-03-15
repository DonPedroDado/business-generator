"""Identity generator — queries ChromaDB chunks and calls LiteLLM to produce CompanyIdentity.

IDENTITY-01: Auto-generates a structured company identity from indexed ChromaDB chunks
on explicit user request. Stateless — no writes to SQLite.
"""
import json
from pathlib import Path

import litellm
from pydantic import ValidationError

from business_generator.config import CONFIG_PATH
from business_generator.config_loader import (
    ConfigError,
    _build_model_string,
    load_llm_config,
    validate_llm_config,
)
from business_generator.identity.models import CompanyIdentity
from business_generator.identity.pipeline import IdentityResult, IdentityStatus
from business_generator.ingestion.store import get_or_create_internal_docs_collection

IDENTITY_SYSTEM_PROMPT = """You are analyzing internal business documents to extract a company identity.
Return a JSON object with exactly these fields:
- company_name: string
- industry: string
- core_products: list of strings (1-10 items)
- differentiators: list of strings (1-10 items)
- strategic_priorities: list of strings (1-10 items)
- additional_context: string or null

Be concise. Total response must fit in 500 tokens."""


def _call_llm(chunks: list[str], config: dict) -> CompanyIdentity:
    """Build LiteLLM kwargs, call completion, parse response into CompanyIdentity.

    Uses identity-specific parameters (max_tokens=500, temperature=0.1) rather
    than _build_litellm_kwargs — these are fixed for the identity extraction task.

    Raises:
        json.JSONDecodeError: if response content is not valid JSON.
        pydantic.ValidationError: if JSON does not match CompanyIdentity schema.
        Any other Exception from litellm.completion (e.g. AuthenticationError).
    """
    model_str = _build_model_string(config["provider"], config["model"])
    user_content = "\n\n---\n\n".join(chunks[:50])  # cap at 50 chunks

    kwargs: dict = dict(
        model=model_str,
        messages=[
            {"role": "system", "content": IDENTITY_SYSTEM_PROMPT},
            {"role": "user", "content": f"Documents:\n\n{user_content}"},
        ],
        response_format={"type": "json_object"},
        max_tokens=500,
        temperature=0.1,
        api_key=config["api_key"],
    )

    # Ollama is local — needs base_url; OpenAI/Anthropic/Mistral do not
    if config["provider"] == "ollama":
        kwargs["base_url"] = config.get("base_url", "http://localhost:11434")

    response = litellm.completion(**kwargs)
    raw = response.choices[0].message.content
    return CompanyIdentity.model_validate(json.loads(raw))


def generate_identity(
    config: dict | None = None,
    config_path: Path | None = None,
    collection=None,
) -> IdentityResult:
    """Generate a CompanyIdentity from ChromaDB chunks via LiteLLM.

    This is the stateless public entry point — it does NOT write to SQLite.
    Persistence and approval are handled by identity/store.py.

    Args:
        config: Pre-built LLM config dict. If None, loaded from config_path.
        config_path: Path to config JSON. Defaults to CONFIG_PATH from config.py.
        collection: ChromaDB collection to sample. If None, uses the default
                    internal_docs collection.

    Returns:
        IdentityResult with:
            - SUCCESS + populated CompanyIdentity on success
            - NO_DOCUMENTS if the collection has no ingested chunks
            - LLM_ERROR if litellm.completion raises or config is invalid
            - VALIDATION_ERROR if the LLM returns malformed/invalid JSON
    """
    # Step 1: Get or use provided collection
    if collection is None:
        collection = get_or_create_internal_docs_collection()

    # Step 2: Sample chunks — fail fast if nothing ingested
    result = collection.get(include=["documents"], limit=50)
    documents = result.get("documents") or []
    if not documents:
        return IdentityResult(
            status=IdentityStatus.NO_DOCUMENTS,
            error="No documents ingested yet. Ingest documents before generating identity.",
        )

    # Collect chunk IDs for source traceability
    chunk_ids: list[str] = result.get("ids") or []

    # Step 3: Load and validate config
    if config is None:
        config = load_llm_config(config_path or CONFIG_PATH)

    try:
        validate_llm_config(config)
    except ConfigError as exc:
        return IdentityResult(status=IdentityStatus.LLM_ERROR, error=str(exc))

    # Step 4: Call LLM and parse response
    try:
        identity = _call_llm(documents, config)
    except (json.JSONDecodeError, ValidationError) as exc:
        return IdentityResult(
            status=IdentityStatus.VALIDATION_ERROR,
            error=str(exc),
        )
    except Exception as exc:
        return IdentityResult(
            status=IdentityStatus.LLM_ERROR,
            error=str(exc),
        )

    return IdentityResult(
        status=IdentityStatus.SUCCESS,
        identity=identity,
        source_chunks=chunk_ids[:50],
    )
