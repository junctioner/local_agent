"""Fail-closed C1 ordinal-1 bootstrap runner.

Release execution remains blocked until the final post-fingerprint has been
independently reproduced and committed in the canonical Manifest.
"""
from __future__ import annotations

import hashlib
import os
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import rfc8785

from .c1_manifest import verify_c1_manifest
from .c1_semantic_fingerprint_sqlite import fingerprint_ordinal1_pre

SQL_ARTIFACT_SHA256 = "1f63b94d5b428db4be67bb06140c5f0495f06bc72e124c05d93a96d211f43e0f"
BASELINE_ID = "c1-fresh-empty-sqlite-utf8-v1"
BASELINE_FINGERPRINT_SHA256 = "8238ae3fe9a93fdc835775a54f2a10a3246cd07848358a531eed253cbd93e2db"
EMPTY_INVENTORY_SHA256 = "bb578787d292cc9e7fc6a5f0c6127273e11102997a8b0ec9edd74519bada7cce"
STATEMENT_COUNT = 21
_MARKER_BEGIN = re.compile(r"-- CLEA-STATEMENT ([0-9]{2}) BEGIN: ([A-Za-z0-9_ ]+)")
_MARKER_END = re.compile(r"-- CLEA-STATEMENT ([0-9]{2}) END")


class Ordinal1Rejected(RuntimeError):
    """Ordinal-1 bootstrap was rejected or could not be proven committed."""


def _require_exact_sqlite_runtime() -> dict[str, Any]:
    if sqlite3.sqlite_version_info != (3, 37, 0):
        raise Ordinal1Rejected(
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
        raise Ordinal1Rejected("SQLite SQL runtime version does not match Python binding")
    return {
        "sqlite_version": version,
        "sqlite_source_id": source_id,
        "compile_options": compile_options,
    }


def parse_ordinal1_statements(sql_bytes: bytes) -> list[tuple[int, str, str]]:
    if type(sql_bytes) is not bytes or not sql_bytes:
        raise Ordinal1Rejected("SQL artifact must be non-empty bytes")
    if sql_bytes.startswith(b"\xef\xbb\xbf") or b"\r" in sql_bytes:
        raise Ordinal1Rejected("SQL artifact must be BOM-free LF bytes")
    try:
        source = sql_bytes.decode("ascii", errors="strict")
    except UnicodeDecodeError as exc:
        raise Ordinal1Rejected("Ordinal-1 SQL artifact must be ASCII") from exc
    if not source.endswith("\n"):
        raise Ordinal1Rejected("SQL artifact must end with LF")
    lines = source.splitlines()
    sections: list[tuple[int, str, str]] = []
    index = 0
    while index < len(lines):
        match = _MARKER_BEGIN.fullmatch(lines[index])
        if match is None:
            if lines[index].startswith("-- CLEA-STATEMENT"):
                raise Ordinal1Rejected("Malformed or unknown SQL statement marker")
            index += 1
            continue
        number, label = int(match.group(1)), match.group(2)
        if number != len(sections) + 1:
            raise Ordinal1Rejected("SQL statement markers must be consecutive and ordered")
        index += 1
        statement_lines: list[str] = []
        while index < len(lines):
            end = _MARKER_END.fullmatch(lines[index])
            if end is not None:
                if int(end.group(1)) != number:
                    raise Ordinal1Rejected("SQL statement end marker identity mismatch")
                break
            if lines[index].startswith("-- CLEA-STATEMENT"):
                raise Ordinal1Rejected("Nested or malformed SQL statement marker")
            statement_lines.append(lines[index])
            index += 1
        if index >= len(lines):
            raise Ordinal1Rejected(f"Missing end marker for SQL statement {number}")
        statement = "\n".join(statement_lines).strip()
        if not statement.endswith(";"):
            raise Ordinal1Rejected(f"SQL statement {number} lacks a final semicolon")
        sections.append((number, label, statement))
        index += 1
    if len(sections) != STATEMENT_COUNT:
        raise Ordinal1Rejected("Ordinal-1 SQL artifact must contain exactly 21 sections")
    return sections


def _baseline_fingerprint(connection: sqlite3.Connection) -> str:
    encoding = connection.execute("PRAGMA encoding").fetchone()[0]
    user_version = connection.execute("PRAGMA user_version").fetchone()[0]
    application_id = connection.execute("PRAGMA application_id").fetchone()[0]
    quick_check = [row[0] for row in connection.execute("PRAGMA quick_check").fetchall()]
    foreign_key_check = [
        list(row) for row in connection.execute("PRAGMA foreign_key_check").fetchall()
    ]
    schema_objects = [
        list(row) for row in connection.execute(
            "SELECT type, name, tbl_name, sql FROM main.sqlite_schema "
            "WHERE name NOT LIKE 'sqlite_%' "
            "ORDER BY CAST(type AS BLOB), CAST(name AS BLOB), CAST(tbl_name AS BLOB)"
        ).fetchall()
    ]
    temp_objects = connection.execute(
        "SELECT type, name, tbl_name, sql FROM temp.sqlite_schema"
    ).fetchall()
    if (
        encoding != "UTF-8" or user_version != 0 or application_id != 0
        or quick_check != ["ok"] or foreign_key_check
        or schema_objects or temp_objects
    ):
        raise Ordinal1Rejected("Database does not satisfy the exact fresh-empty baseline")
    descriptor = {
        "baseline_id": BASELINE_ID,
        "database_encoding": encoding,
        "foreign_key_check": foreign_key_check,
        "format_version": "clea-c1-empty-baseline-fingerprint/1",
        "pragma_application_id": application_id,
        "pragma_user_version": user_version,
        "quick_check": quick_check,
        "schema_objects": schema_objects,
    }
    canonical = rfc8785.dumps(descriptor)
    digest = hashlib.sha256(
        b"CLEA-C1-EMPTY-BASELINE\x00v1\x00"
        + len(canonical).to_bytes(8, "big") + canonical
    ).hexdigest()
    if digest != BASELINE_FINGERPRINT_SHA256:
        raise Ordinal1Rejected("Fresh-empty baseline fingerprint mismatch")
    return digest


def _timestamp_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _operation_bindings(manifest_result, timestamp: str, transition_id: str, operation_id: str):
    artifact = manifest_result["manifest"]["artifacts"][0]
    return {
        "lineage_id": "clea-c1-lineage-v1",
        "lineage_contract_version": "clea-migration-lineage/1",
        "manifest_format_version": "clea-migration-manifest-jcs/1",
        "manifest_digest_sha256": manifest_result["manifest_digest_sha256"],
        "bootstrap_artifact_id": "c1_0001_lineage_bootstrap_v1",
        "baseline_id": BASELINE_ID,
        "pre_bootstrap_fingerprint_sha256": artifact["pre_fingerprint_sha256"],
        "post_bootstrap_fingerprint_sha256": artifact["post_fingerprint_sha256"],
        "created_at_utc": timestamp,
        "inventory_digest_sha256": EMPTY_INVENTORY_SHA256,
        "classified_at_utc": timestamp,
        "transition_id": transition_id,
        "operation_id": operation_id,
        "occurred_at_utc": timestamp,
        "artifact_id": artifact["artifact_id"],
        "artifact_sha256": artifact["artifact_sha256"],
        "pre_fingerprint_sha256": artifact["pre_fingerprint_sha256"],
        "post_fingerprint_sha256": artifact["post_fingerprint_sha256"],
        "applied_at_utc": timestamp,
    }


def _expected_operational_fields(manifest_result, timestamp, transition_id, operation_id):
    artifact = manifest_result["manifest"]["artifacts"][0]
    return {
        "manifest_digest_sha256": manifest_result["manifest_digest_sha256"],
        "pre_fingerprint_sha256": artifact["pre_fingerprint_sha256"],
        "post_fingerprint_sha256": artifact["post_fingerprint_sha256"],
        "operation_timestamp_utc": timestamp,
        "inventory_digest_sha256": EMPTY_INVENTORY_SHA256,
        "transition_id": transition_id,
        "operation_id": operation_id,
    }


def _postflight(connection, expected_fields, expected_fingerprint):
    result = fingerprint_ordinal1_pre(
        connection, expected_operational_fields=expected_fields
    )
    if result["fingerprint_sha256"] != expected_fingerprint:
        raise Ordinal1Rejected("Observed ordinal-1 post-fingerprint mismatch")
    return result


def apply_ordinal1(
    database_path,
    *,
    manifest_bytes: bytes,
    sql_artifact_bytes: bytes,
    ordinal2_artifact_bytes: bytes | None = None,
    ordinal3_artifact_bytes: bytes | None = None,
    disposable_acceptance: bool = False,
):
    """Bootstrap a disposable acceptance database after binding all three SQL artifacts.

    Production use remains disabled. Ordinal-2 and ordinal-3 bytes are required
    even for ordinal-1 replay so the supplied Manifest authenticates the entire
    immutable migration chain before any database is created.
    """
    if disposable_acceptance is not True:
        raise Ordinal1Rejected("Production bootstrap is disabled; disposable_acceptance=True is required")
    path = Path(database_path)
    if path.exists():
        raise Ordinal1Rejected("Refusing to overwrite an existing database path")
    runtime = _require_exact_sqlite_runtime()
    if hashlib.sha256(sql_artifact_bytes).hexdigest() != SQL_ARTIFACT_SHA256:
        raise Ordinal1Rejected("SQL bytes do not match the frozen ordinal-1 artifact")
    sections = parse_ordinal1_statements(sql_artifact_bytes)
    manifest_result = verify_c1_manifest(
        manifest_bytes,
        ordinal1_artifact_bytes=sql_artifact_bytes,
        ordinal2_artifact_bytes=ordinal2_artifact_bytes,
        ordinal3_artifact_bytes=ordinal3_artifact_bytes,
    )
    artifact = manifest_result["manifest"]["artifacts"][0]
    if len(set(artifact["post_fingerprint_sha256"])) == 1:
        raise Ordinal1Rejected("Ordinal-1 post-fingerprint is placeholder-like and not finalized")

    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
    except FileExistsError as exc:
        raise Ordinal1Rejected("Refusing to overwrite an existing database path") from exc
    os.close(fd)

    connection = sqlite3.connect(path, isolation_level=None)
    timestamp = _timestamp_utc()
    transition_id, operation_id = str(uuid.uuid4()), str(uuid.uuid4())
    expected_fields = _expected_operational_fields(
        manifest_result, timestamp, transition_id, operation_id
    )
    bindings = _operation_bindings(manifest_result, timestamp, transition_id, operation_id)
    commit_error = None
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise Ordinal1Rejected("PRAGMA foreign_keys could not be enabled")
        if _baseline_fingerprint(connection) != artifact["pre_fingerprint_sha256"]:
            raise Ordinal1Rejected("Observed ordinal-1 pre-fingerprint mismatch")

        connection.execute("BEGIN IMMEDIATE")
        if _baseline_fingerprint(connection) != artifact["pre_fingerprint_sha256"]:
            raise Ordinal1Rejected("Baseline changed after BEGIN IMMEDIATE")
        for number, _label, statement in sections:
            if number in (17, 18, 19, 20):
                connection.execute(statement, bindings)
            else:
                connection.execute(statement)

        if connection.execute("PRAGMA user_version").fetchone()[0] != 1:
            raise Ordinal1Rejected("Ordinal-1 user_version postcondition failed")
        if connection.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise Ordinal1Rejected("Ordinal-1 quick_check failed")
        if connection.execute("PRAGMA foreign_key_check").fetchall():
            raise Ordinal1Rejected("Ordinal-1 foreign_key_check failed")
        _postflight(connection, expected_fields, artifact["post_fingerprint_sha256"])
        try:
            connection.commit()
        except Exception as exc:
            # A commit error can be reported after SQLite has durably committed.
            # Resolve only by a fresh read-only postflight; never retry the write.
            commit_error = exc
    except Exception as exc:
        try:
            connection.rollback()
        except sqlite3.Error:
            pass
        raise Ordinal1Rejected(f"Ordinal-1 transaction rejected: {exc}") from exc
    finally:
        connection.close()

    post = None
    try:
        post = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
        post.execute("PRAGMA query_only=ON")
        post_result = _postflight(post, expected_fields, artifact["post_fingerprint_sha256"])
    except Exception as exc:
        if commit_error is not None:
            raise Ordinal1Rejected(
                "Commit outcome is indeterminate; fresh-connection postflight did not prove commit"
            ) from commit_error
        raise Ordinal1Rejected(
            "Committed database failed fresh-connection postflight"
        ) from exc
    finally:
        if post is not None:
            post.close()

    return {
        "status": "accepted",
        "database_path": str(path),
        "manifest_digest_sha256": manifest_result["manifest_digest_sha256"],
        "artifact_sha256": manifest_result["ordinal1_artifact_sha256"],
        "pre_fingerprint_sha256": artifact["pre_fingerprint_sha256"],
        "post_fingerprint_sha256": post_result["fingerprint_sha256"],
        "ordinal1_admission": post_result["admission"],
        "sqlite_runtime": runtime,
        "transition_id": transition_id,
        "operation_id": operation_id,
        "operation_timestamp_utc": timestamp,
    }
