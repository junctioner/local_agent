"""Fail-closed C1 ordinal-2 core-schema migration runner.

Only disposable acceptance databases are supported. Production migration remains
disabled until the canonical Manifest, independent oracle and fixture package are
formally accepted.
"""
from __future__ import annotations

import hashlib
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .c1_manifest import verify_c1_manifest
from .c1_semantic_fingerprint_sqlite import (
    LINEAGE_ID,
    ORDINAL_1_ARTIFACT_ID,
    ORDINAL_1_ARTIFACT_SHA256,
    ORDINAL_2_ARTIFACT_ID,
    ORDINAL_2_ARTIFACT_SHA256,
    fingerprint_ordinal1_pre,
    fingerprint_ordinal2_post_candidate,
    fingerprint_ordinal2_post_committed,
    ordinal2_candidate_schema_and_active_inventory,
    ordinal2_committed_metadata_inventory,
)
from .c1_sql_artifact import SqlArtifactRejected, parse_statement_artifact


STATEMENT_COUNT = 79


class Ordinal2Rejected(RuntimeError):
    """Ordinal-2 migration was rejected or could not be proven committed."""


def _timestamp_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _require_exact_sqlite_runtime() -> dict[str, Any]:
    if sqlite3.sqlite_version_info != (3, 37, 0):
        raise Ordinal2Rejected(
            f"Exact SQLite 3.37.0 is required; found {sqlite3.sqlite_version}"
        )
    connection = sqlite3.connect(":memory:")
    try:
        version = connection.execute("SELECT sqlite_version()").fetchone()[0]
        source_id = connection.execute("SELECT sqlite_source_id()").fetchone()[0]
        compile_options = [
            row[0] for row in connection.execute("PRAGMA compile_options").fetchall()
        ]
    finally:
        connection.close()
    if version != "3.37.0":
        raise Ordinal2Rejected("SQLite SQL runtime version does not match Python binding")
    return {
        "sqlite_version": version,
        "sqlite_source_id": source_id,
        "compile_options": compile_options,
    }


def parse_ordinal2_statements(sql_artifact_bytes: bytes) -> list[tuple[int, str, str]]:
    try:
        return parse_statement_artifact(
            sql_artifact_bytes,
            expected_count=STATEMENT_COUNT,
            marker_width=3,
            artifact_label="ordinal-2",
        )
    except SqlArtifactRejected as exc:
        raise Ordinal2Rejected(str(exc)) from exc


def _readonly_connection(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    connection.execute("PRAGMA query_only=ON")
    if connection.execute("PRAGMA query_only").fetchone()[0] != 1:
        connection.close()
        raise Ordinal2Rejected("Fresh read-only connection could not enable query_only")
    return connection


def _preflight_ordinal1(path: Path, ordinal1_admission) -> dict[str, Any]:
    connection = _readonly_connection(path)
    try:
        result = fingerprint_ordinal1_pre(
            connection, expected_operational_fields=ordinal1_admission
        )
        return result
    finally:
        connection.close()


def _validate_ordinal1_result(
    ordinal1_result: dict[str, Any],
    path: Path,
    manifest_result: dict[str, Any],
) -> Any:
    if type(ordinal1_result) is not dict or ordinal1_result.get("status") != "accepted":
        raise Ordinal2Rejected("A successful ordinal-1 runner result is required")
    try:
        result_path = Path(ordinal1_result["database_path"]).resolve()
        admission = ordinal1_result["ordinal1_admission"]
    except (KeyError, TypeError) as exc:
        raise Ordinal2Rejected("Ordinal-1 runner result is incomplete") from exc
    if result_path != path.resolve():
        raise Ordinal2Rejected("Ordinal-1 result belongs to a different database path")
    if ordinal1_result.get("manifest_digest_sha256") != manifest_result["manifest_digest_sha256"]:
        raise Ordinal2Rejected("Ordinal-1 result Manifest digest differs from admitted Manifest")
    if ordinal1_result.get("artifact_sha256") != ORDINAL_1_ARTIFACT_SHA256:
        raise Ordinal2Rejected("Ordinal-1 result artifact checksum mismatch")
    artifact = manifest_result["manifest"]["artifacts"][0]
    if ordinal1_result.get("post_fingerprint_sha256") != artifact["post_fingerprint_sha256"]:
        raise Ordinal2Rejected("Ordinal-1 result post-fingerprint differs from Manifest")
    if ordinal1_result.get("pre_fingerprint_sha256") != artifact["pre_fingerprint_sha256"]:
        raise Ordinal2Rejected("Ordinal-1 result pre-fingerprint differs from Manifest")
    if admission.get("manifest_digest_sha256") != manifest_result["manifest_digest_sha256"]:
        raise Ordinal2Rejected("Ordinal-1 admission object does not bind the admitted Manifest")
    if admission.get("operation_timestamp_utc") != ordinal1_result.get("operation_timestamp_utc"):
        raise Ordinal2Rejected("Ordinal-1 admission timestamp differs from runner result")
    return admission


def _metadata_seed_bindings(installation_id: str, created_at: str) -> dict[int, tuple]:
    schema_version = f"c1/{LINEAGE_ID}/2"
    return {
        69: (installation_id, created_at),
        70: (created_at, created_at),
        71: (created_at,),
        72: (created_at,),
        73: (created_at,),
        74: (created_at,),
        75: (created_at,),
        76: (created_at,),
        77: (schema_version, created_at),
    }


def _assert_in_transaction_postconditions(
    connection: sqlite3.Connection,
    *,
    ordinal1_admission,
    ordinal2_operational_fields: dict[str, str],
    installation_id: str,
    database_created_at_utc: str,
) -> None:
    if connection.execute("PRAGMA encoding").fetchone()[0] != "UTF-8":
        raise Ordinal2Rejected("Ordinal-2 database encoding postcondition failed")
    if connection.execute("PRAGMA application_id").fetchone()[0] != 0:
        raise Ordinal2Rejected("Ordinal-2 application_id postcondition failed")
    if connection.execute("PRAGMA user_version").fetchone()[0] != 2:
        raise Ordinal2Rejected("Ordinal-2 user_version postcondition failed")
    if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        raise Ordinal2Rejected("Ordinal-2 foreign_keys postcondition failed")
    if connection.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
        raise Ordinal2Rejected("Ordinal-2 quick_check failed")
    if connection.execute("PRAGMA foreign_key_check").fetchall():
        raise Ordinal2Rejected("Ordinal-2 foreign_key_check failed")

    ordinal2_candidate_schema_and_active_inventory(
        connection, expected_physical_user_version=2
    )
    ordinal2_committed_metadata_inventory(
        connection,
        expected_installation_id=installation_id,
        expected_database_created_at_utc=database_created_at_utc,
    )

    ledger = connection.execute(
        "SELECT lineage_id, ordinal, artifact_id, artifact_sha256, "
        "predecessor_ordinal, predecessor_artifact_id, predecessor_artifact_sha256, "
        "pre_fingerprint_sha256, post_fingerprint_sha256, applied_at_utc, "
        "manifest_digest_sha256 FROM main.c1_migration_ledger ORDER BY ordinal"
    ).fetchall()
    expected_ordinal1 = (
        LINEAGE_ID, 1, ORDINAL_1_ARTIFACT_ID, ORDINAL_1_ARTIFACT_SHA256,
        None, None, None,
        ordinal1_admission["pre_fingerprint_sha256"],
        ordinal1_admission["post_fingerprint_sha256"],
        ordinal1_admission["operation_timestamp_utc"],
        ordinal1_admission["manifest_digest_sha256"],
    )
    expected_ordinal2 = (
        LINEAGE_ID, 2, ORDINAL_2_ARTIFACT_ID, ORDINAL_2_ARTIFACT_SHA256,
        1, ORDINAL_1_ARTIFACT_ID, ORDINAL_1_ARTIFACT_SHA256,
        ordinal2_operational_fields["pre_fingerprint_sha256"],
        ordinal2_operational_fields["post_fingerprint_sha256"],
        ordinal2_operational_fields["operation_timestamp_utc"],
        ordinal2_operational_fields["manifest_digest_sha256"],
    )
    if ledger != [expected_ordinal1, expected_ordinal2]:
        raise Ordinal2Rejected("Ordinal-2 physical migration ledger postcondition failed")

    lineage = connection.execute(
        "SELECT state_id, lineage_id, lineage_contract_version, manifest_format_version, "
        "bootstrap_artifact_id, baseline_id, status, manifest_digest_sha256, "
        "pre_bootstrap_fingerprint_sha256, post_bootstrap_fingerprint_sha256, created_at_utc "
        "FROM main.c1_lineage_state"
    ).fetchall()
    expected_lineage = [(
        1, LINEAGE_ID, "clea-migration-lineage/1", "clea-migration-manifest-jcs/1",
        ORDINAL_1_ARTIFACT_ID, "c1-fresh-empty-sqlite-utf8-v1", "ACTIVE",
        ordinal1_admission["manifest_digest_sha256"],
        ordinal1_admission["pre_fingerprint_sha256"],
        ordinal1_admission["post_fingerprint_sha256"],
        ordinal1_admission["operation_timestamp_utc"],
    )]
    if lineage != expected_lineage:
        raise Ordinal2Rejected("Ordinal-1 lineage state changed during ordinal-2 migration")

    disposition = connection.execute(
        "SELECT state_id, disposition, inventory_digest_sha256, baseline_id, "
        "classified_at_utc, contract_version FROM main.c1_source_disposition"
    ).fetchall()
    expected_disposition = [(
        1, "NO_LEGACY_SOURCE",
        ordinal1_admission["inventory_digest_sha256"],
        "c1-fresh-empty-sqlite-utf8-v1",
        ordinal1_admission["operation_timestamp_utc"],
        "clea-source-disposition/1",
    )]
    if disposition != expected_disposition:
        raise Ordinal2Rejected("Ordinal-1 source disposition changed during ordinal-2 migration")

    history = connection.execute(
        "SELECT transition_id, from_disposition, to_disposition, inventory_digest_sha256, "
        "contract_id, operation_id, occurred_at_utc FROM main.c1_source_disposition_history"
    ).fetchall()
    expected_history = [(
        ordinal1_admission["transition_id"], None, "NO_LEGACY_SOURCE",
        ordinal1_admission["inventory_digest_sha256"], "clea-source-disposition/1",
        ordinal1_admission["operation_id"], ordinal1_admission["operation_timestamp_utc"],
    )]
    if history != expected_history:
        raise Ordinal2Rejected("Ordinal-1 source disposition history changed during ordinal-2 migration")


def apply_ordinal2(
    database_path,
    *,
    ordinal1_result: dict[str, Any],
    manifest_bytes: bytes,
    ordinal1_artifact_bytes: bytes,
    sql_artifact_bytes: bytes,
    ordinal3_artifact_bytes: bytes,
    disposable_acceptance: bool = False,
) -> dict[str, Any]:
    """Apply ordinal 2 to an admitted ordinal-1 database in one write transaction."""
    if disposable_acceptance is not True:
        raise Ordinal2Rejected(
            "Production migration is disabled; disposable_acceptance=True is required"
        )
    path = Path(database_path)
    if path.is_symlink() or not path.is_file():
        raise Ordinal2Rejected("Ordinal-2 requires an existing regular ordinal-1 database file")

    runtime = _require_exact_sqlite_runtime()
    if hashlib.sha256(ordinal1_artifact_bytes).hexdigest() != ORDINAL_1_ARTIFACT_SHA256:
        raise Ordinal2Rejected("Ordinal-1 SQL bytes do not match the frozen artifact")
    if hashlib.sha256(sql_artifact_bytes).hexdigest() != ORDINAL_2_ARTIFACT_SHA256:
        raise Ordinal2Rejected("Ordinal-2 SQL bytes do not match the frozen artifact")
    sections = parse_ordinal2_statements(sql_artifact_bytes)
    try:
        manifest_result = verify_c1_manifest(
            manifest_bytes,
            ordinal1_artifact_bytes=ordinal1_artifact_bytes,
            ordinal2_artifact_bytes=sql_artifact_bytes,
            ordinal3_artifact_bytes=ordinal3_artifact_bytes,
        )
    except Exception as exc:
        raise Ordinal2Rejected(f"Complete C1 Manifest admission failed: {exc}") from exc

    ordinal1_admission = _validate_ordinal1_result(
        ordinal1_result, path, manifest_result
    )
    artifacts = manifest_result["manifest"]["artifacts"]
    ordinal1_descriptor, ordinal2_descriptor = artifacts[0], artifacts[1]
    if ordinal2_descriptor["pre_fingerprint_sha256"] != ordinal1_descriptor["post_fingerprint_sha256"]:
        raise Ordinal2Rejected("Ordinal-2 pre-fingerprint does not continue ordinal-1 post-fingerprint")
    if len(set(ordinal2_descriptor["post_fingerprint_sha256"])) == 1:
        raise Ordinal2Rejected("Ordinal-2 post-fingerprint is placeholder-like and not finalized")

    first_preflight = _preflight_ordinal1(path, ordinal1_admission)
    expected_pre = ordinal2_descriptor["pre_fingerprint_sha256"]
    if first_preflight["fingerprint_sha256"] != expected_pre:
        raise Ordinal2Rejected("Observed ordinal-2 pre-fingerprint differs from Manifest")

    installation_id = str(uuid.uuid4())
    database_created_at_utc = _timestamp_utc()
    operation_timestamp_utc = _timestamp_utc()
    pending_ledger_projection = {
        "lineage_id": LINEAGE_ID,
        "ordinal": 2,
        "artifact_id": ORDINAL_2_ARTIFACT_ID,
        "artifact_sha256": ORDINAL_2_ARTIFACT_SHA256,
        "predecessor_ordinal": 1,
        "predecessor_artifact_id": ORDINAL_1_ARTIFACT_ID,
        "predecessor_artifact_sha256": ORDINAL_1_ARTIFACT_SHA256,
    }
    ordinal2_operational_fields = {
        "pre_fingerprint_sha256": expected_pre,
        "post_fingerprint_sha256": ordinal2_descriptor["post_fingerprint_sha256"],
        "manifest_digest_sha256": manifest_result["manifest_digest_sha256"],
        "operation_timestamp_utc": operation_timestamp_utc,
    }

    connection = sqlite3.connect(path, isolation_level=None)
    commit_error = None
    committed = False
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise Ordinal2Rejected("PRAGMA foreign_keys could not be enabled")
        connection.execute("BEGIN IMMEDIATE")

        locked_preflight = _preflight_ordinal1(path, ordinal1_admission)
        if locked_preflight["fingerprint_sha256"] != expected_pre:
            raise Ordinal2Rejected("Ordinal-1 state changed after BEGIN IMMEDIATE")

        bindings = _metadata_seed_bindings(installation_id, database_created_at_utc)
        for number, _label, statement in sections:
            if number in bindings:
                connection.execute(statement, bindings[number])
            elif number <= 77:
                connection.execute(statement)
            elif number == 78:
                candidate = fingerprint_ordinal2_post_candidate(
                    connection,
                    pending_ledger_projection=pending_ledger_projection,
                    expected_final_user_version=2,
                    expected_installation_id=installation_id,
                    expected_database_created_at_utc=database_created_at_utc,
                )
                if candidate["fingerprint_sha256"] != ordinal2_descriptor["post_fingerprint_sha256"]:
                    raise Ordinal2Rejected("Ordinal-2 Phase-A candidate differs from Manifest post-fingerprint")
                connection.execute(statement, (
                    LINEAGE_ID, 2, ORDINAL_2_ARTIFACT_ID, ORDINAL_2_ARTIFACT_SHA256,
                    1, ORDINAL_1_ARTIFACT_ID, ORDINAL_1_ARTIFACT_SHA256,
                    expected_pre, candidate["fingerprint_sha256"],
                    operation_timestamp_utc, manifest_result["manifest_digest_sha256"],
                ))
            elif number == 79:
                connection.execute(statement)
            else:
                raise Ordinal2Rejected(f"Unexpected ordinal-2 statement number: {number}")

        if "candidate" not in locals():
            raise Ordinal2Rejected("Ordinal-2 Phase-A candidate was not computed")
        _assert_in_transaction_postconditions(
            connection,
            ordinal1_admission=ordinal1_admission,
            ordinal2_operational_fields=ordinal2_operational_fields,
            installation_id=installation_id,
            database_created_at_utc=database_created_at_utc,
        )
        try:
            connection.commit()
            committed = True
        except Exception as exc:
            commit_error = exc
    except Exception as exc:
        if not committed and commit_error is None:
            try:
                connection.rollback()
            except sqlite3.Error:
                pass
            raise Ordinal2Rejected(f"Ordinal-2 transaction rejected: {exc}") from exc
        commit_error = exc
    finally:
        connection.close()

    phase_b_connection = None
    try:
        phase_b_connection = _readonly_connection(path)
        phase_b = fingerprint_ordinal2_post_committed(
            phase_b_connection,
            phase_a_candidate=candidate,
            ordinal1_operational_fields=locked_preflight["admission"],
            ordinal2_operational_fields=ordinal2_operational_fields,
            admitted_ordinal1_manifest_digest_sha256=ordinal1_result["manifest_digest_sha256"],
            admitted_ordinal1_operation_timestamp_utc=ordinal1_result["operation_timestamp_utc"],
            admitted_final_manifest_digest_sha256=manifest_result["manifest_digest_sha256"],
            admitted_operation_timestamp_utc=operation_timestamp_utc,
            admitted_installation_id=installation_id,
            admitted_database_created_at_utc=database_created_at_utc,
        )
    except Exception as exc:
        if commit_error is not None:
            raise Ordinal2Rejected(
                "Commit outcome is indeterminate; fresh read-only Phase B did not prove ordinal 2"
            ) from commit_error
        raise Ordinal2Rejected(
            "Committed ordinal-2 database failed fresh read-only Phase B"
        ) from exc
    finally:
        if phase_b_connection is not None:
            phase_b_connection.close()

    return {
        "status": "accepted",
        "database_path": str(path.resolve()),
        "manifest_digest_sha256": manifest_result["manifest_digest_sha256"],
        "artifact_sha256": manifest_result["ordinal2_artifact_sha256"],
        "ordinal1_admission": locked_preflight["admission"],
        "ordinal1_manifest_digest_sha256": ordinal1_result["manifest_digest_sha256"],
        "ordinal1_operation_timestamp_utc": ordinal1_result["operation_timestamp_utc"],
        "ordinal2_operational_fields": ordinal2_operational_fields,
        "pre_fingerprint_sha256": expected_pre,
        "post_fingerprint_sha256": phase_b["fingerprint_sha256"],
        "installation_id": installation_id,
        "database_created_at_utc": database_created_at_utc,
        "operation_timestamp_utc": operation_timestamp_utc,
        "sqlite_runtime": runtime,
        "phase_a_candidate": candidate,
        "phase_b_result": phase_b,
        "commit_outcome": "reconciled_after_error" if commit_error is not None else "positive_acknowledgement",
    }
