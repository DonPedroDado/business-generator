import sqlite3
import pytest
from business_generator.identity.store import (
    approve_identity,
    get_active,
    get_connection,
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
    """approve_identity() assigns incrementing version numbers."""
    v1 = approve_identity(SAMPLE_IDENTITY_A, db_path=tmp_identity_db)
    v2 = approve_identity(SAMPLE_IDENTITY_B, db_path=tmp_identity_db)
    assert v2 > v1, f"Expected v2 ({v2}) > v1 ({v1})"


def test_version_pruning(tmp_identity_db):
    """After 4 approvals only 3 approved rows remain — oldest is pruned."""
    for i in range(4):
        identity = CompanyIdentity(
            company_name=f"Company Iteration {i}",
            industry="SaaS",
            core_products=[f"Product {i}"],
            differentiators=[f"Diff {i}"],
            strategic_priorities=[f"Priority {i}"],
        )
        approve_identity(identity, db_path=tmp_identity_db)

    conn = get_connection(tmp_identity_db)
    cursor = conn.execute(
        "SELECT COUNT(*) FROM identity_versions WHERE status = 'approved'"
    )
    count = cursor.fetchone()[0]
    assert count == 3, f"Expected 3 approved rows after pruning, got {count}"


def test_diff_shows_changes(tmp_identity_db):
    """compute_diff() returns a non-empty string when identities differ."""
    diff = compute_diff(SAMPLE_IDENTITY_A, SAMPLE_IDENTITY_B)
    assert diff, "Expected non-empty diff between SAMPLE_IDENTITY_A and SAMPLE_IDENTITY_B"
    assert "Acme Corp Revised" in diff, "Expected changed company_name in diff output"


def test_revert(tmp_identity_db):
    """revert_to_version() restores the specified version as the active identity."""
    v1 = approve_identity(SAMPLE_IDENTITY_A, db_path=tmp_identity_db)
    approve_identity(SAMPLE_IDENTITY_B, db_path=tmp_identity_db)

    # Active identity should now be B
    active_before = get_active(db_path=tmp_identity_db)
    assert active_before is not None
    assert active_before.company_name == SAMPLE_IDENTITY_B.company_name

    # Revert to version 1 (A)
    reverted = revert_to_version(v1, db_path=tmp_identity_db)
    assert reverted is not None
    assert reverted.company_name == SAMPLE_IDENTITY_A.company_name

    # After revert, active should reflect A's company_name
    active_after = get_active(db_path=tmp_identity_db)
    assert active_after is not None
    assert active_after.company_name == SAMPLE_IDENTITY_A.company_name
