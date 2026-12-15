"""Print SHA-256 checksums for exact WP02 candidate SQL artifact bytes."""
from __future__ import annotations

import hashlib
from pathlib import Path

from host.clea_host.infrastructure.migration_manifest import canonical_migration_bytes

ROOT = (
    Path(__file__).resolve().parents[1]
    / "docs"
    / "design"
    / "clea-v1"
    / "sql-candidate"
)
ARTIFACTS = (
    "v0001_baseline_core_schema.sql",
    "v0001_legacy_taskstore_source_prepare.sql",
    "v0001_legacy_taskstore_baseline_bundle.sql",
    "v0002_fresh_source_noop.sql",
    "v0002_legacy_taskstore_import.sql",
    "v0003_authorization_and_confirmation_schema.sql",
    "v0004_attempt_idempotency_and_audit_schema.sql",
    "v0005_state_projection_and_recovery_schema.sql",
    "v0006_results_final_guards.sql",
)

for name in ARTIFACTS:
    path = ROOT / name
    digest = hashlib.sha256(canonical_migration_bytes(path)).hexdigest()
    print(f"{name}  {digest}")
