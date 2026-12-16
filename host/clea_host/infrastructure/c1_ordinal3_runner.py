"""Fail-closed C1 ordinal-3 process-creation observation migration runner.

Only disposable acceptance databases are supported. Production migration remains
disabled until the canonical Manifest, independent oracle and fixture package are
formally accepted.
"""
from __future__ import annotations

import hashlib
import sqlite3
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
    ORDINAL_3_ARTIFACT_ID,
    fingerprint_ordinal2_post_committed,
    fingerprint_ordinal3_post_candidate,
    fingerprint_ordinal3_post_committed,
    ordinal3_candidate_schema_and_active_inventory,
    ordinal3_committed_metadata_inventory,
)
from .c1_sql_artifact import SqlArtifactRejected, parse_statement_artifact


STATEMENT_COUNT = 9


class Ordinal3Rejected(RuntimeError):
    """Ordinal-3 migration was rejected or could not be proven committed."""


def _commit(connection: sqlite3.Connection) -> None:
    """Commit hook kept small so acknowledgement ambiguity can be fault-injected."""
    connection.commit()


def _timestamp_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _require_exact_sqlite_runtime() -> dict[str, Any]:
    if sqlite3.sqlite_version_info != (3, 37, 0):
        raise Ordinal3Rejected(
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
        raise Ordinal3Rejected("SQLite SQL runtime version does not match Python binding")
    return {
        "sqlite_version": version,
        "sqlite_source_id": source_id,
        "compile_options": compile_options,
    }


def parse_ordinal3_statements(sql_artifact_bytes: bytes) -> list[tuple[int, str, str]]:
    try:
        return parse_statement_artifact(
            sql_artifact_bytes,
            expected_count=STATEMENT_COUNT,
            marker_width=3,
            artifact_label="ordinal-3",
        )
    except SqlArtifactRejected as exc:
        raise Ordinal3Rejected(str(exc)) from exc


def _readonly_connection(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    connection.execute("PRAGMA query_only=ON")
    if connection.execute("PRAGMA query_only").fetchone()[0] != 1:
        connection.close()
        raise Ordinal3Rejected("Fresh read-only connection could not enable query_only")
    return connection


def _validate_ordinal2_result(
    ordinal2_result: dict[str, Any],
    path: Path,
    manifest_result: dict[str, Any],
) -> dict[str, Any]:
    if type(ordinal2_result) is not dict or ordinal2_result.get("status") != "accepted":
        raise Ordinal3Rejected("A successful ordinal-2 runner result is required")
    try:
        result_path = Path(ordinal2_result["database_path"]).resolve()
        ordinal1_admission = ordinal2_result["ordinal1_admission"]
        ordinal2_fields = ordinal2_result["ordinal2_operational_fields"]
        phase_a = ordinal2_result["phase_a_candidate"]
    except (KeyError, TypeError) as exc:
        raise Ordinal3Rejected("Ordinal-2 runner result is incomplete") from exc
    if result_path != path.resolve():
        raise Ordinal3Rejected("Ordinal-2 result belongs to a different database path")
    if ordinal2_result.get("manifest_digest_sha256") != manifest_result["manifest_digest_sha256"]:
        raise Ordinal3Rejected("Ordinal-2 result Manifest digest differs from admitted Manifest")
    if ordinal2_result.get("artifact_sha256") != manifest_result["ordinal2_artifact_sha256"]:
        raise Ordinal3Rejected("Ordinal-2 result artifact checksum mismatch")
    if type(ordinal2_fields) is not dict or set(ordinal2_fields) != {
        "pre_fingerprint_sha256", "post_fingerprint_sha256",
        "manifest_digest_sha256", "operation_timestamp_utc",
    }:
        raise Ordinal3Rejected("Ordinal-2 operational evidence is incomplete")
    if ordinal2_fields["manifest_digest_sha256"] != manifest_result["manifest_digest_sha256"]:
        raise Ordinal3Rejected("Ordinal-2 operational evidence does not bind the admitted Manifest")
    if ordinal2_result.get("post_fingerprint_sha256") != ordinal2_fields["post_fingerprint_sha256"]:
        raise Ordinal3Rejected("Ordinal-2 result post-fingerprint differs from its operational evidence")
    artifacts = manifest_result["manifest"]["artifacts"]
    if ordinal2_result["post_fingerprint_sha256"] != artifacts[1]["post_fingerprint_sha256"]:
        raise Ordinal3Rejected("Ordinal-2 result post-fingerprint differs from Manifest")
    if artifacts[2]["pre_fingerprint_sha256"] != ordinal2_result["post_fingerprint_sha256"]:
        raise Ordinal3Rejected("Ordinal-3 pre-fingerprint does not continue Ordinal-2 post-fingerprint")
    if type(phase_a) is not dict or phase_a.get("fingerprint_sha256") != ordinal2_result["post_fingerprint_sha256"]:
        raise Ordinal3Rejected("Ordinal-2 Phase-A evidence is incomplete or inconsistent")
    if ordinal1_admission.get("manifest_digest_sha256") != ordinal2_result.get("ordinal1_manifest_digest_sha256"):
        raise Ordinal3Rejected("Ordinal-1 admission does not bind its separately admitted Manifest")
    if ordinal1_admission.get("operation_timestamp_utc") != ordinal2_result.get("ordinal1_operation_timestamp_utc"):
        raise Ordinal3Rejected("Ordinal-1 admission timestamp differs from the Ordinal-2 result")
    return {
        "ordinal1_admission": ordinal1_admission,
        "ordinal2_operational_fields": ordinal2_fields,
        "ordinal2_phase_a_candidate": phase_a,
    }


def _preflight_ordinal2(
    path: Path,
    *,
    ordinal2_evidence: dict[str, Any],
    ordinal2_result: dict[str, Any],
    manifest_digest_sha256: str,
) -> dict[str, Any]:
    connection = _readonly_connection(path)
    try:
        result = fingerprint_ordinal2_post_committed(
            connection,
            phase_a_candidate=ordinal2_evidence["ordinal2_phase_a_candidate"],
            ordinal1_operational_fields=ordinal2_evidence["ordinal1_admission"],
            ordinal2_operational_fields=ordinal2_evidence["ordinal2_operational_fields"],
            admitted_ordinal1_manifest_digest_sha256=ordinal2_result["ordinal1_manifest_digest_sha256"],
            admitted_ordinal1_operation_timestamp_utc=ordinal2_result["ordinal1_operation_timestamp_utc"],
            admitted_final_manifest_digest_sha256=manifest_digest_sha256,
            admitted_operation_timestamp_utc=ordinal2_evidence["ordinal2_operational_fields"]["operation_timestamp_utc"],
            admitted_installation_id=ordinal2_result["installation_id"],
            admitted_database_created_at_utc=ordinal2_result["database_created_at_utc"],
        )
        return result
    finally:
        connection.close()


def _assert_in_transaction_postconditions(
    connection: sqlite3.Connection,
    *,
    ordinal2_evidence: dict[str, Any],
    ordinal3_operational_fields: dict[str, str],
    installation_id: str,
    database_created_at_utc: str,
) -> None:
    if connection.execute("PRAGMA encoding").fetchone()[0] != "UTF-8":
        raise Ordinal3Rejected("Ordinal-3 database encoding postcondition failed")
    if connection.execute("PRAGMA application_id").fetchone()[0] != 0:
        raise Ordinal3Rejected("Ordinal-3 application_id postcondition failed")
    if connection.execute("PRAGMA user_version").fetchone()[0] != 3:
        raise Ordinal3Rejected("Ordinal-3 user_version postcondition failed")
    if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        raise Ordinal3Rejected("Ordinal-3 foreign_keys postcondition failed")
    if connection.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
        raise Ordinal3Rejected("Ordinal-3 quick_check failed")
    if connection.execute("PRAGMA foreign_key_check").fetchall():
        raise Ordinal3Rejected("Ordinal-3 foreign_key_check failed")

    ordinal3_candidate_schema_and_active_inventory(
        connection, expected_physical_user_version=3
    )
    ordinal3_committed_metadata_inventory(
        connection,
        expected_installation_id=installation_id,
        expected_database_created_at_utc=database_created_at_utc,
    )

    ordinal1 = ordinal2_evidence["ordinal1_admission"]
    ordinal2 = ordinal2_evidence["ordinal2_operational_fields"]
    ledger = connection.execute(
        "SELECT lineage_id, ordinal, artifact_id, artifact_sha256, "
        "predecessor_ordinal, predecessor_artifact_id, predecessor_artifact_sha256, "
        "pre_fingerprint_sha256, post_fingerprint_sha256, applied_at_utc, "
        "manifest_digest_sha256 FROM main.c1_migration_ledger ORDER BY ordinal"
    ).fetchall()
    expected_ordinal1 = (
        LINEAGE_ID, 1, ORDINAL_1_ARTIFACT_ID, ORDINAL_1_ARTIFACT_SHA256,
        None, None, None,
        ordinal1["pre_fingerprint_sha256"], ordinal1["post_fingerprint_sha256"],
        ordinal1["operation_timestamp_utc"], ordinal1["manifest_digest_sha256"],
    )
    expected_ordinal2 = (
        LINEAGE_ID, 2, ORDINAL_2_ARTIFACT_ID, ORDINAL_2_ARTIFACT_SHA256,
        1, ORDINAL_1_ARTIFACT_ID, ORDINAL_1_ARTIFACT_SHA256,
        ordinal2["pre_fingerprint_sha256"], ordinal2["post_fingerprint_sha256"],
        ordinal2["operation_timestamp_utc"], ordinal2["manifest_digest_sha256"],
    )
    expected_ordinal3 = (
        LINEAGE_ID, 3, ORDINAL_3_ARTIFACT_ID,
        ordinal3_operational_fields["artifact_sha256"],
        2, ORDINAL_2_ARTIFACT_ID, ORDINAL_2_ARTIFACT_SHA256,
        ordinal3_operational_fields["pre_fingerprint_sha256"],
        ordinal3_operational_fields["post_fingerprint_sha256"],
        ordinal3_operational_fields["operation_timestamp_utc"],
        ordinal3_operational_fields["manifest_digest_sha256"],
    )
    if ledger != [expected_ordinal1, expected_ordinal2, expected_ordinal3]:
        raise Ordinal3Rejected("Ordinal-3 physical migration ledger postcondition failed")


def apply_ordinal3(
    database_path,
    *,
    ordinal2_result: dict[str, Any],
    manifest_bytes: bytes,
    ordinal1_artifact_bytes: bytes,
    ordinal2_artifact_bytes: bytes,
    sql_artifact_bytes: bytes,
    disposable_acceptance: bool = False,
) -> dict[str, Any]:
    """Apply ordinal 3 to an admitted ordinal-2 database in one write transaction."""
    if disposable_acceptance is not True:
        raise Ordinal3Rejected(
            "Production migration is disabled; disposable_acceptance=True is required"
        )
    path = Path(database_path)
    if path.is_symlink() or not path.is_file():
        raise Ordinal3Rejected("Ordinal-3 requires an existing regular ordinal-2 database file")

    runtime = _require_exact_sqlite_runtime()
    try:
        manifest_result = verify_c1_manifest(
            manifest_bytes,
            ordinal1_artifact_bytes=ordinal1_artifact_bytes,
            ordinal2_artifact_bytes=ordinal2_artifact_bytes,
            ordinal3_artifact_bytes=sql_artifact_bytes,
        )
    except Exception as exc:
        raise Ordinal3Rejected(f"Complete C1 Manifest admission failed: {exc}") from exc
    if hashlib.sha256(ordinal1_artifact_bytes).hexdigest() != ORDINAL_1_ARTIFACT_SHA256:
        raise Ordinal3Rejected("Ordinal-1 SQL bytes do not match the frozen artifact")
    if hashlib.sha256(ordinal1_artifact_bytes).hexdigest() != manifest_result["ordinal1_artifact_sha256"]:
        raise Ordinal3Rejected("Ordinal-1 SQL bytes do not match the admitted Manifest")
    if hashlib.sha256(ordinal2_artifact_bytes).hexdigest() != ORDINAL_2_ARTIFACT_SHA256:
        raise Ordinal3Rejected("Ordinal-2 SQL bytes do not match the frozen artifact")
    if hashlib.sha256(sql_artifact_bytes).hexdigest() != manifest_result["ordinal3_artifact_sha256"]:
        raise Ordinal3Rejected("Ordinal-3 SQL bytes do not match the admitted Manifest")
    sections = parse_ordinal3_statements(sql_artifact_bytes)

    ordinal2_evidence = _validate_ordinal2_result(
        ordinal2_result, path, manifest_result
    )
    artifacts = manifest_result["manifest"]["artifacts"]
    ordinal2_descriptor, ordinal3_descriptor = artifacts[1], artifacts[2]
    expected_pre = ordinal3_descriptor["pre_fingerprint_sha256"]
    if ordinal2_result["post_fingerprint_sha256"] != expected_pre:
        raise Ordinal3Rejected("Observed Ordinal-3 pre-fingerprint differs from Manifest")
    if len(set(ordinal3_descriptor["post_fingerprint_sha256"])) == 1:
        raise Ordinal3Rejected("Ordinal-3 post-fingerprint is placeholder-like and not finalized")

    first_preflight = _preflight_ordinal2(
        path,
        ordinal2_evidence=ordinal2_evidence,
        ordinal2_result=ordinal2_result,
        manifest_digest_sha256=manifest_result["manifest_digest_sha256"],
    )
    if first_preflight["fingerprint_sha256"] != expected_pre:
        raise Ordinal3Rejected("Observed Ordinal-3 pre-fingerprint differs from Manifest")

    operation_timestamp_utc = _timestamp_utc()
    pending_ledger_projection = {
        "lineage_id": LINEAGE_ID,
        "ordinal": 3,
        "artifact_id": ORDINAL_3_ARTIFACT_ID,
        "artifact_sha256": manifest_result["ordinal3_artifact_sha256"],
        "predecessor_ordinal": 2,
        "predecessor_artifact_id": ORDINAL_2_ARTIFACT_ID,
        "predecessor_artifact_sha256": ORDINAL_2_ARTIFACT_SHA256,
    }
    ordinal3_operational_fields = {
        "pre_fingerprint_sha256": expected_pre,
        "post_fingerprint_sha256": ordinal3_descriptor["post_fingerprint_sha256"],
        "manifest_digest_sha256": manifest_result["manifest_digest_sha256"],
        "operation_timestamp_utc": operation_timestamp_utc,
        "artifact_sha256": manifest_result["ordinal3_artifact_sha256"],
    }

    connection = sqlite3.connect(path, isolation_level=None)
    commit_error = None
    committed = False
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise Ordinal3Rejected("PRAGMA foreign_keys could not be enabled")
        connection.execute("BEGIN IMMEDIATE")

        locked_preflight = _preflight_ordinal2(
            path,
            ordinal2_evidence=ordinal2_evidence,
            ordinal2_result=ordinal2_result,
            manifest_digest_sha256=manifest_result["manifest_digest_sha256"],
        )
        if locked_preflight["fingerprint_sha256"] != expected_pre:
            raise Ordinal3Rejected("Ordinal-2 state changed after BEGIN IMMEDIATE")

        candidate = None
        for number, _label, statement in sections:
            if number <= 7:
                connection.execute(statement)
            elif number == 8:
                candidate = fingerprint_ordinal3_post_candidate(
                    connection,
                    pending_ledger_projection=pending_ledger_projection,
                    expected_ordinal3_artifact_sha256=manifest_result["ordinal3_artifact_sha256"],
                    expected_installation_id=ordinal2_result["installation_id"],
                    expected_database_created_at_utc=ordinal2_result["database_created_at_utc"],
                )
                if candidate["fingerprint_sha256"] != ordinal3_descriptor["post_fingerprint_sha256"]:
                    raise Ordinal3Rejected("Ordinal-3 Phase-A candidate differs from Manifest post-fingerprint")
                connection.execute(statement, (
                    LINEAGE_ID, 3, ORDINAL_3_ARTIFACT_ID,
                    manifest_result["ordinal3_artifact_sha256"],
                    2, ORDINAL_2_ARTIFACT_ID, ORDINAL_2_ARTIFACT_SHA256,
                    expected_pre, candidate["fingerprint_sha256"],
                    operation_timestamp_utc, manifest_result["manifest_digest_sha256"],
                ))
            elif number == 9:
                connection.execute(statement)
            else:
                raise Ordinal3Rejected(f"Unexpected ordinal-3 statement number: {number}")

        if candidate is None:
            raise Ordinal3Rejected("Ordinal-3 Phase-A candidate was not computed")
        _assert_in_transaction_postconditions(
            connection,
            ordinal2_evidence=ordinal2_evidence,
            ordinal3_operational_fields=ordinal3_operational_fields,
            installation_id=ordinal2_result["installation_id"],
            database_created_at_utc=ordinal2_result["database_created_at_utc"],
        )
        try:
            _commit(connection)
            committed = True
        except Exception as exc:
            commit_error = exc
    except Exception as exc:
        if not committed and commit_error is None:
            try:
                connection.rollback()
            except sqlite3.Error:
                pass
            raise Ordinal3Rejected(f"Ordinal-3 transaction rejected: {exc}") from exc
        commit_error = exc
    finally:
        connection.close()

    phase_b_connection = None
    try:
        phase_b_connection = _readonly_connection(path)
        phase_b_connection.execute("BEGIN")
        phase_b = fingerprint_ordinal3_post_committed(
            phase_b_connection,
            phase_a_candidate=candidate,
            ordinal1_operational_fields=ordinal2_evidence["ordinal1_admission"],
            ordinal2_operational_fields=ordinal2_evidence["ordinal2_operational_fields"],
            ordinal3_operational_fields={
                key: ordinal3_operational_fields[key]
                for key in (
                    "pre_fingerprint_sha256", "post_fingerprint_sha256",
                    "manifest_digest_sha256", "operation_timestamp_utc",
                )
            },
            admitted_ordinal1_manifest_digest_sha256=ordinal2_result["ordinal1_manifest_digest_sha256"],
            admitted_ordinal1_operation_timestamp_utc=ordinal2_result["ordinal1_operation_timestamp_utc"],
            admitted_ordinal2_manifest_digest_sha256=ordinal2_result["manifest_digest_sha256"],
            admitted_ordinal2_operation_timestamp_utc=ordinal2_evidence["ordinal2_operational_fields"]["operation_timestamp_utc"],
            admitted_ordinal3_artifact_sha256=manifest_result["ordinal3_artifact_sha256"],
            admitted_final_manifest_digest_sha256=manifest_result["manifest_digest_sha256"],
            admitted_operation_timestamp_utc=operation_timestamp_utc,
            admitted_installation_id=ordinal2_result["installation_id"],
            admitted_database_created_at_utc=ordinal2_result["database_created_at_utc"],
        )
    except Exception as exc:
        if commit_error is not None:
            raise Ordinal3Rejected(
                "Commit outcome is indeterminate; fresh read-only Phase B did not prove ordinal 3"
            ) from commit_error
        raise Ordinal3Rejected(
            "Committed ordinal-3 database failed fresh read-only Phase B"
        ) from exc
    finally:
        if phase_b_connection is not None:
            phase_b_connection.close()

    return {
        "status": "accepted",
        "database_path": str(path.resolve()),
        "manifest_digest_sha256": manifest_result["manifest_digest_sha256"],
        "artifact_sha256": manifest_result["ordinal3_artifact_sha256"],
        "ordinal2_result": ordinal2_result,
        "ordinal3_operational_fields": {
            key: ordinal3_operational_fields[key]
            for key in (
                "pre_fingerprint_sha256", "post_fingerprint_sha256",
                "manifest_digest_sha256", "operation_timestamp_utc",
            )
        },
        "pre_fingerprint_sha256": expected_pre,
        "post_fingerprint_sha256": phase_b["fingerprint_sha256"],
        "operation_timestamp_utc": operation_timestamp_utc,
        "sqlite_runtime": runtime,
        "phase_a_candidate": candidate,
        "phase_b_result": phase_b,
        "commit_outcome": "reconciled_after_error" if commit_error is not None else "positive_acknowledgement",
    }
