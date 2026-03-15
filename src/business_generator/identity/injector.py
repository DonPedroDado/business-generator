"""Identity injector — primacy-position prompt injection.

Provides:
  render_prose(identity)     — formats CompanyIdentity as a natural-language paragraph
  inject_identity(messages)  — prepends the identity system message at index 0

IDENTITY-03: every LLM prompt receives the approved company identity as an
immutable prefix in the primacy (first) position.
"""
from __future__ import annotations

import logging
from typing import Optional

from business_generator.identity import store
from business_generator.identity.models import CompanyIdentity

log = logging.getLogger(__name__)


def render_prose(identity: CompanyIdentity) -> str:
    """Return the company identity as a single natural-language paragraph.

    Format (from RESEARCH.md Pattern 5):

        [COMPANY IDENTITY — DO NOT MODIFY]
        {company_name} operates in the {industry} sector. Core products include
        {products}. Key differentiators: {diffs}. Strategic priorities: {priorities}.
        [Additional context: {additional_context}]
    """
    products = ", ".join(identity.core_products)
    diffs = ", ".join(identity.differentiators)
    priorities = ", ".join(identity.strategic_priorities)

    prose = (
        f"[COMPANY IDENTITY — DO NOT MODIFY]\n"
        f"{identity.company_name} operates in the {identity.industry} sector. "
        f"Core products include {products}. "
        f"Key differentiators: {diffs}. "
        f"Strategic priorities: {priorities}."
    )

    if identity.additional_context is not None:
        prose += f" Additional context: {identity.additional_context}"

    return prose


def inject_identity(
    messages: list[dict],
    identity: Optional[CompanyIdentity] = None,
) -> list[dict]:
    """Prepend the company identity as the first (primacy) system message.

    If *identity* is not supplied, retrieves the active approved identity from
    the store.  Raises RuntimeError if no approved identity is found.

    Emits a debug log with company_name and industry on every call.
    """
    if identity is None:
        identity = store.get_active()
        if identity is None:
            raise RuntimeError(
                "No approved company identity. "
                "Run generate_identity() then approve_identity() first."
            )

    log.debug(
        "IDENTITY INJECTED: company=%r industry=%r",
        identity.company_name,
        identity.industry,
    )

    identity_msg = {"role": "system", "content": render_prose(identity)}
    return [identity_msg] + messages
