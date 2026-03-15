"""Public manager API for company identity — the stable call surface for Phases 3+.

All downstream phases MUST import from this module rather than calling generator
or store directly.  This ensures the API contract remains stable even if
underlying implementations change.

Exports:
  generate_identity(config, config_path) -> IdentityResult
  approve_identity(identity, source_chunks) -> IdentityResult
  get_active_identity() -> IdentityResult
  compute_diff(old, new) -> str
  list_versions() -> list[dict]
  revert_to_version(version_num) -> IdentityResult
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from business_generator.identity import generator, store
from business_generator.identity.models import CompanyIdentity
from business_generator.identity.pipeline import IdentityResult, IdentityStatus


def generate_identity(
    config: dict | None = None,
    config_path: Path | None = None,
) -> IdentityResult:
    """Trigger LLM generation of company identity from indexed docs.

    Explicit call only — never automatic.
    """
    return generator.generate_identity(config=config, config_path=config_path)


def approve_identity(
    identity: CompanyIdentity,
    source_chunks: list[str] | None = None,
) -> IdentityResult:
    """Approve & pin the identity. Persists to SQLite.

    No analysis runs without an approved identity.
    """
    version_num = store.approve_identity(identity, source_chunks or [])
    return IdentityResult(
        status=IdentityStatus.SUCCESS,
        identity=identity,
        version_num=version_num,
    )


def get_active_identity() -> IdentityResult:
    """Return the current pinned identity or NOT_FOUND if none approved yet."""
    identity = store.get_active()
    if identity is None:
        return IdentityResult(
            status=IdentityStatus.NOT_FOUND,
            error=(
                "No approved company identity. "
                "Run generate_identity() then approve_identity() first."
            ),
        )
    return IdentityResult(status=IdentityStatus.SUCCESS, identity=identity)


def compute_diff(old: CompanyIdentity, new: CompanyIdentity) -> str:
    """Return unified diff string between two identity versions.

    Returns an empty string if identical.
    """
    return store.compute_diff(old, new)


def list_versions() -> list[dict]:
    """Return all identity versions ordered by version_num DESC."""
    return store.list_versions()


def revert_to_version(version_num: int) -> IdentityResult:
    """Revert to a prior approved version.

    Creates a new approved row copying the data from the requested version.
    """
    identity = store.revert_to_version(version_num)
    if identity is None:
        return IdentityResult(
            status=IdentityStatus.NOT_FOUND,
            error=f"Version {version_num} not found.",
        )
    return IdentityResult(
        status=IdentityStatus.SUCCESS,
        identity=identity,
        version_num=version_num,
    )
