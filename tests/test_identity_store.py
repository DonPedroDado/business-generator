import pytest
from business_generator.identity.store import (
    approve_identity,
    get_active,
    list_versions,
    revert_to_version,
    compute_diff,
)
from business_generator.identity.models import CompanyIdentity

# ---------------------------------------------------------------------------
# Module-level sample identities for reuse across tests
# ---------------------------------------------------------------------------

SAMPLE_IDENTITY_A = CompanyIdentity(
    company_name="Acme Corp",
    industry="Enterprise SaaS",
    core_products=["Project Suite", "Analytics Dashboard"],
    differentiators=["AI-first tooling", "SMB focus"],
    strategic_priorities=["Expand SMB market share", "Launch AI features"],
    additional_context="Founded 2018. HQ: Austin, TX.",
)

SAMPLE_IDENTITY_B = CompanyIdentity(
    company_name="Acme Corp Revised",
    industry="Enterprise SaaS",
    core_products=["Project Suite", "Analytics Dashboard", "Reporting Engine"],
    differentiators=["AI-first tooling", "SMB focus", "Real-time analytics"],
    strategic_priorities=["Expand SMB market share", "Launch AI features"],
    additional_context="Updated context for Q2 2025.",
)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_approve_increments_version(tmp_identity_db):
    assert False, "RED — not implemented"


def test_version_pruning(tmp_identity_db):
    assert False, "RED — not implemented"


def test_diff_shows_changes(tmp_identity_db):
    assert False, "RED — not implemented"


def test_revert(tmp_identity_db):
    assert False, "RED — not implemented"
