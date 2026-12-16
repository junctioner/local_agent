"""Independent read-only SQLite oracle for C1 schema and semantic fingerprints.

No CLEA production module is imported. The module independently serializes
SQLite schema/introspection, source/active/metadata inventories, ledger
projection, and the normative semantic fingerprint envelope. Ordinal-3
fingerprinting requires separately admitted physical evidence supplied by the
caller; the legacy schema-only inspector remains available for diagnostics.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import re
import sqlite3
import struct
import uuid
from pathlib import Path
from typing import Iterable, Sequence

GROUPS = {
    "table_list": ("schema", "name", "type", "ncol", "wr", "strict"),
    "table_xinfo": ("cid", "name", "type", "notnull", "dflt_value", "pk", "hidden"),
    "index_list": ("seq", "name", "unique", "origin", "partial"),
    "index_xinfo": ("seqno", "cid", "name", "desc", "coll", "key"),
    "foreign_key_list": ("id", "seq", "table", "from", "to", "on_update", "on_delete", "match"),
}


def u64(value: int) -> bytes:
    if type(value) is not int or not 0 <= value <= 0xFFFFFFFFFFFFFFFF:
        raise ValueError("unsigned 64-bit value out of range")
    return struct.pack(">Q", value)


def frame(value: bytes) -> bytes:
    if type(value) is not bytes:
        raise TypeError("frame expects bytes")
    return u64(len(value)) + value


def counted(values: Iterable[bytes]) -> bytes:
    items = tuple(values)
    return u64(len(items)) + b"".join(frame(item) for item in items)


def value_bytes(value: object) -> bytes:
    if value is None:
        tag, payload = 0, b""
    elif type(value) is int:
        if not -(1 << 63) <= value < (1 << 63):
            raise ValueError("INTEGER outside SQLite signed 64-bit range")
        tag, payload = 1, value.to_bytes(8, "big", signed=True)
    elif type(value) is float:
        if not math.isfinite(value):
            raise ValueError("non-finite REAL is not admitted")
        tag, payload = 2, struct.pack(">d", value)
    elif type(value) is str:
        tag, payload = 3, value.encode("utf-8", "strict")
    elif type(value) is bytes:
        tag, payload = 4, value
    else:
        raise TypeError(f"unsupported SQLite value type: {type(value).__name__}")
    return bytes((tag,)) + u64(len(payload)) + payload


def record(fields: Sequence[tuple[str, object]]) -> bytes:
    names: set[str] = set()
    encoded: list[bytes] = []
    for name, value in fields:
        if type(name) is not str or not name or not name.isascii() or name in names:
            raise ValueError("record field names must be unique non-empty ASCII")
        names.add(name)
        encoded.append(frame(name.encode("ascii")) + value_bytes(value))
    return b"CRD1" + u64(len(encoded)) + b"".join(encoded)


def row(values: Sequence[object]) -> bytes:
    return b"ROW1" + u64(len(values)) + b"".join(
        u64(index) + value_bytes(value) for index, value in enumerate(values)
    )


def digest_preimage(domain: str, payload: bytes) -> bytes:
    if type(domain) is not str or not domain or not domain.isascii():
        raise ValueError("digest domain must be non-empty ASCII")
    if type(payload) is not bytes:
        raise TypeError("digest payload must be bytes")
    return domain.encode("ascii") + b"\x00v1\x00" + u64(len(payload)) + payload


def digest(domain: str, payload: bytes) -> bytes:
    return hashlib.sha256(digest_preimage(domain, payload)).digest()


def _quote(identifier: str) -> str:
    if type(identifier) is not str or "\x00" in identifier:
        raise ValueError("invalid SQLite identifier")
    return '"' + identifier.replace('"', '""') + '"'


def _records(columns: Sequence[str], rows: Sequence[Sequence[object]]) -> list[bytes]:
    # Preserve the source ordering. Schema objects are explicitly pre-sorted by
    # (type, name, tbl_name); SQLite 3.37 PRAGMA rows retain their documented
    # seq/cid/id order. Row-multiset sorting is performed only by ROW callers.
    return [record(tuple(zip(columns, values, strict=True))) for values in rows]


ORDINAL2_ACTIVE_TABLES = {
    "tasks", "task_revisions", "task_conflicts", "authorization_requests",
    "risk_notice_snapshots", "confirmation_views", "capability_tokens",
    "execution_attempts", "idempotency_keys", "audit_transactions",
    "audit_events", "results", "evidence", "task_state_projection",
    "authorization_state_projection", "attempt_state_projection",
    "result_state_projection", "evidence_state_projection",
    "recovery_sessions", "recovery_observations",
}
ORDINAL2_CONTROL_TABLES = {
    "c1_lineage_state", "c1_migration_ledger", "c1_source_disposition",
    "c1_source_disposition_history", "c1_source_inventory",
}
ORDINAL2_TABLES = ORDINAL2_ACTIVE_TABLES | ORDINAL2_CONTROL_TABLES | {"installation_metadata"}
ORDINAL2_INDEXES = {
    "idx_task_revisions_task_revision_desc", "idx_authorization_requests_task_created",
    "idx_capability_tokens_state_expiry", "idx_execution_attempts_task_no",
    "idx_execution_attempts_authorization", "idx_idempotency_keys_task_created",
    "idx_audit_events_task_sequence", "idx_audit_events_auth_sequence",
    "idx_audit_events_attempt_sequence", "idx_audit_events_type_sequence",
    "idx_results_task_recorded", "idx_evidence_attempt_recorded",
    "idx_recovery_observations_session_recorded",
}
ORDINAL2_TRIGGERS = {
    "c1_lineage_state_immutable_fields", "c1_lineage_state_status_monotonic",
    "c1_lineage_state_no_delete", "c1_migration_ledger_no_update",
    "c1_migration_ledger_no_delete", "c1_source_inventory_no_update",
    "c1_source_inventory_no_delete", "c1_source_disposition_no_update",
    "c1_source_disposition_no_delete", "c1_source_disposition_history_no_update",
    "c1_source_disposition_history_no_delete",
    "tasks_identity_immutable", "tasks_no_delete",
    "task_revisions_no_update", "task_revisions_no_delete",
    "task_conflicts_no_update", "task_conflicts_no_delete",
    "authorization_requests_no_update", "authorization_requests_no_delete",
    "risk_notice_snapshots_no_update", "risk_notice_snapshots_no_delete",
    "confirmation_views_no_update", "confirmation_views_no_delete",
    "capability_tokens_identity_immutable", "capability_tokens_transition_guard",
    "capability_tokens_no_delete", "execution_attempts_no_update",
    "execution_attempts_no_delete", "idempotency_keys_no_update",
    "idempotency_keys_no_delete", "audit_events_no_update", "audit_events_no_delete",
    "audit_transactions_no_update", "audit_transactions_no_delete",
    "results_no_update", "results_no_delete", "evidence_no_update",
    "evidence_no_delete", "recovery_observations_no_update",
    "recovery_observations_no_delete", "recovery_sessions_identity_immutable",
    "recovery_sessions_no_delete", "installation_metadata_key_immutable",
    "installation_metadata_no_delete", "installation_metadata_hash_profile_no_update",
}



ORDINAL3_ACTIVE_TABLES = ORDINAL2_ACTIVE_TABLES | {"process_creation_observations"}
ORDINAL3_CONTROL_TABLES = ORDINAL2_CONTROL_TABLES | {"process_creation_observation_state"}
ORDINAL3_TABLES = ORDINAL3_ACTIVE_TABLES | ORDINAL3_CONTROL_TABLES | {"installation_metadata"}
ORDINAL3_INDEXES = ORDINAL2_INDEXES | {"idx_process_creation_observations_task_attempt"}
ORDINAL3_TRIGGERS = ORDINAL2_TRIGGERS | {
    "process_creation_observations_no_update",
    "process_creation_observations_no_delete",
}

ORDINAL1_TABLES = {
    "c1_lineage_state", "c1_migration_ledger", "c1_source_inventory",
    "c1_source_disposition", "c1_source_disposition_history",
}
ORDINAL1_TRIGGERS = {
    "c1_lineage_state_immutable_fields", "c1_lineage_state_status_monotonic",
    "c1_lineage_state_no_delete", "c1_migration_ledger_no_update",
    "c1_migration_ledger_no_delete", "c1_source_inventory_no_update",
    "c1_source_inventory_no_delete", "c1_source_disposition_no_update",
    "c1_source_disposition_no_delete", "c1_source_disposition_history_no_update",
    "c1_source_disposition_history_no_delete",
}


def _admit_schema_boundary(
    connection: sqlite3.Connection, *, expected_user_version: int,
    expected_tables: set[str], expected_indexes: set[str],
    expected_triggers: set[str], active_tables: set[str],
) -> dict:
    """Enforce one exact ordinal schema boundary against SQLite 3.37.0."""
    if expected_user_version not in (1, 2, 3):
        raise ValueError("unsupported physical user_version")
    if connection.execute("PRAGMA query_only").fetchone()[0] != 1:
        raise RuntimeError("oracle admission requires query_only read-only connection")
    if connection.execute("PRAGMA user_version").fetchone()[0] != expected_user_version:
        raise RuntimeError("physical user_version mismatch")
    if connection.execute("PRAGMA application_id").fetchone()[0] != 0:
        raise RuntimeError("application_id mismatch")
    if connection.execute("PRAGMA encoding").fetchone()[0] != "UTF-8":
        raise RuntimeError("database encoding mismatch")
    if connection.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
        raise RuntimeError("quick_check rejected database")
    if connection.execute("PRAGMA foreign_key_check").fetchall():
        raise RuntimeError("foreign_key_check rejected database")
    if connection.execute("SELECT type, name, tbl_name, sql FROM temp.sqlite_schema").fetchall():
        raise RuntimeError("temporary schema objects are forbidden")

    objects = connection.execute(
        "SELECT type, name, tbl_name, sql FROM main.sqlite_schema"
    ).fetchall()
    tables, indexes, triggers, views = set(), set(), set(), set()
    for kind, name, parent, sql in objects:
        if kind not in {"table", "index", "trigger", "view"}:
            raise RuntimeError("unknown sqlite_schema object type")
        if not isinstance(name, str) or not isinstance(parent, str):
            raise RuntimeError("non-text schema object identity")
        if name.startswith("sqlite_") and not name.startswith("sqlite_autoindex_"):
            raise RuntimeError("unexpected SQLite internal object")
        if kind != "index" and sql is None:
            raise RuntimeError("unexpected NULL schema SQL")
        if kind == "index" and sql is None and not name.startswith("sqlite_autoindex_"):
            raise RuntimeError("explicit index has NULL schema SQL")
        {"table": tables, "index": indexes, "trigger": triggers, "view": views}[kind].add(name)

    if tables != expected_tables:
        raise RuntimeError("application table inventory mismatch")
    explicit_indexes = indexes - {name for name in indexes if name.startswith("sqlite_autoindex_")}
    if explicit_indexes != expected_indexes:
        raise RuntimeError("explicit index inventory mismatch")
    if triggers != expected_triggers:
        raise RuntimeError("trigger inventory mismatch")
    if views:
        raise RuntimeError("views are not admitted")

    for kind, names in (("table", tables), ("index", indexes)):
        if kind == "index":
            for _kind, index_name, parent, _sql in objects:
                if _kind == "index" and index_name.startswith("sqlite_autoindex_") and parent not in (ORDINAL3_TABLES if expected_user_version == 3 else ORDINAL2_TABLES):
                    raise RuntimeError("autoindex parent is not an admitted table")

    listed = connection.execute("PRAGMA main.table_list").fetchall()
    main_listed = [
        item for item in listed
        if item[0] == "main" and item[1] != "sqlite_schema"
    ]
    app_listed = [item for item in main_listed if item[1] in expected_tables]
    if len(main_listed) != len(expected_tables) or len(app_listed) != len(expected_tables) or {item[1] for item in app_listed} != expected_tables:
        raise RuntimeError("table_list has missing, extra, or unpaired main-schema rows")
    if any(item[2] != "table" or item[5] != 1 for item in app_listed):
        raise RuntimeError("all admitted application tables must be STRICT")
    for item in app_listed:
        columns = connection.execute(
            f"PRAGMA main.table_xinfo({_quote(item[1])})"
        ).fetchall()
        if not columns or len(columns) != item[3]:
            raise RuntimeError("table_xinfo does not match table_list column count")
    for table in active_tables:
        if connection.execute(f"SELECT 1 FROM main.{_quote(table)} LIMIT 1").fetchone() is not None:
            raise RuntimeError("active business table is not empty: " + table)
    return {
        "application_table_count": len(tables),
        "active_business_table_count": len(active_tables),
        "explicit_index_count": len(expected_indexes),
        "trigger_count": len(triggers),
        "physical_user_version": expected_user_version,
    }


def admit_ordinal1_schema(connection: sqlite3.Connection) -> dict:
    result = _admit_schema_boundary(
        connection, expected_user_version=1, expected_tables=ORDINAL1_TABLES,
        expected_indexes=set(), expected_triggers=ORDINAL1_TRIGGERS,
        active_tables=set(),
    )
    result["admission"] = "ORDINAL_1_SCHEMA_ACCEPTED"
    return result


def admit_ordinal2_schema(connection: sqlite3.Connection) -> dict:
    result = _admit_schema_boundary(
        connection, expected_user_version=2, expected_tables=ORDINAL2_TABLES,
        expected_indexes=ORDINAL2_INDEXES, expected_triggers=ORDINAL2_TRIGGERS,
        active_tables=ORDINAL2_ACTIVE_TABLES,
    )
    result["admission"] = "ORDINAL_2_SCHEMA_ACCEPTED"
    return result

def admit_ordinal3_schema(connection: sqlite3.Connection) -> dict:
    """Independently admit the exact post-Ordinal-3 physical schema boundary."""
    result = _admit_schema_boundary(
        connection, expected_user_version=3, expected_tables=ORDINAL3_TABLES,
        expected_indexes=ORDINAL3_INDEXES, expected_triggers=ORDINAL3_TRIGGERS,
        active_tables=ORDINAL3_ACTIVE_TABLES,
    )
    audit_columns = connection.execute("PRAGMA main.table_xinfo('audit_transactions')").fetchall()
    if not audit_columns or audit_columns[-1][1:3] != (
        "process_creation_observation_sequence", "INTEGER"
    ) or audit_columns[-1][3] != 0 or audit_columns[-1][5] != 0 or audit_columns[-1][6] != 0:
        raise RuntimeError("Ordinal-3 audit observation column shape mismatch")
    audit_fks = connection.execute("PRAGMA main.foreign_key_list('audit_transactions')").fetchall()
    if not any(
        row[2] == "process_creation_observations"
        and row[3] == "process_creation_observation_sequence"
        and row[4] == "observation_sequence" and row[6] == "RESTRICT"
        for row in audit_fks
    ):
        raise RuntimeError("Ordinal-3 audit observation foreign key mismatch")
    observation_fks = connection.execute("PRAGMA main.foreign_key_list('process_creation_observations')").fetchall()
    actual = {(row[2], row[3], row[4], row[6]) for row in observation_fks}
    required = {
        ("tasks", "task_id", "task_id", "RESTRICT"),
        ("execution_attempts", "execution_attempt_id", "execution_attempt_id", "RESTRICT"),
    }
    if actual != required:
        raise RuntimeError("Ordinal-3 observation foreign key inventory mismatch")
    state = connection.execute(
        "SELECT singleton, last_sequence FROM main.process_creation_observation_state"
    ).fetchall()
    if state != [(1, 0)]:
        raise RuntimeError("Ordinal-3 sequence state must be exactly singleton (1, 0)")
    result["admission"] = "ORDINAL_3_SCHEMA_ACCEPTED"
    result["sequence_state"] = [1, 0]
    return result



def admit_ordinal_scope(
    connection: sqlite3.Connection, scope: str, expected: dict
) -> dict:
    """Validate scope identities and all excluded physical row fields.

    expected is supplied from separately admitted immutable Manifest and
    operation evidence. It contains complete physical rows, not digest inputs.
    """
    if scope == "ORDINAL_1_PRE":
        schema = admit_ordinal1_schema(connection)
        expected_ledger_count = 1
        expected_ordinal = 1
    elif scope == "ORDINAL_2_POST":
        schema = admit_ordinal2_schema(connection)
        expected_ledger_count = 2
        expected_ordinal = 2
    else:
        raise ValueError("unknown fingerprint scope")
    required = {
        "lineage_state_row", "source_disposition_row",
        "source_disposition_history_row", "ledger_rows",
    }
    if scope == "ORDINAL_2_POST":
        required.add("installation_metadata_rows")
    if set(expected) != required:
        raise RuntimeError("scope expectation keys are incomplete or unexpected")
    if connection.execute("SELECT count(*) FROM main.c1_lineage_state").fetchone()[0] != 1:
        raise RuntimeError("lineage state cardinality mismatch")
    if connection.execute("SELECT count(*) FROM main.c1_source_disposition").fetchone()[0] != 1:
        raise RuntimeError("source disposition cardinality mismatch")
    if connection.execute("SELECT count(*) FROM main.c1_source_disposition_history").fetchone()[0] != 1:
        raise RuntimeError("source disposition history cardinality mismatch")
    if connection.execute("SELECT count(*) FROM main.c1_source_inventory").fetchone()[0] != 0:
        raise RuntimeError("fresh baseline source inventory must be empty")
    lineage = connection.execute(
        "SELECT state_id, lineage_id, lineage_contract_version, manifest_format_version, "
        "manifest_digest_sha256, bootstrap_artifact_id, baseline_id, "
        "pre_bootstrap_fingerprint_sha256, post_bootstrap_fingerprint_sha256, status, created_at_utc "
        "FROM main.c1_lineage_state"
    ).fetchone()
    if tuple(lineage) != tuple(expected["lineage_state_row"]):
        raise RuntimeError("lineage state identity or excluded evidence mismatch")
    disposition_row = connection.execute(
        "SELECT state_id, disposition, inventory_digest_sha256, baseline_id, "
        "classified_at_utc, contract_version FROM main.c1_source_disposition"
    ).fetchone()
    if tuple(disposition_row) != tuple(expected["source_disposition_row"]):
        raise RuntimeError("source disposition identity or excluded timestamp mismatch")
    disposition = tuple(disposition_row)
    if disposition[0] != 1 or disposition[1] != "NO_LEGACY_SOURCE":
        raise RuntimeError("only the admitted NO_LEGACY_SOURCE baseline is supported")
    history_row = connection.execute(
        "SELECT transition_id, from_disposition, to_disposition, inventory_digest_sha256, "
        "contract_id, operation_id, occurred_at_utc FROM main.c1_source_disposition_history"
    ).fetchone()
    if tuple(history_row) != tuple(expected["source_disposition_history_row"]):
        raise RuntimeError("source disposition history evidence mismatch")
    history = tuple(history_row)
    import re
    if not isinstance(history[0], str) or not re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
        history[0],
    ):
        raise RuntimeError("source disposition transition_id is not UUIDv4")
    if history[1] is not None or history[2] != "NO_LEGACY_SOURCE":
        raise RuntimeError("source disposition history transition is invalid")
    if history[3] != disposition[2] or history[4] != disposition[5] or history[6] != disposition[4]:
        raise RuntimeError("source disposition history does not bind disposition evidence")
    lineage_row = tuple(lineage)
    if lineage_row[0] != 1 or lineage_row[9] != "ACTIVE":
        raise RuntimeError("lineage state is not the single active bootstrap lineage")
    if disposition[3] != lineage_row[6]:
        raise RuntimeError("source disposition baseline does not match lineage baseline")
    for value in (lineage_row[4], lineage_row[7], lineage_row[8], disposition[2]):
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
            raise RuntimeError("lineage or source disposition digest is not lowercase SHA-256")
    ledger_rows = connection.execute(
        "SELECT lineage_id, ordinal, artifact_id, artifact_sha256, predecessor_ordinal, "
        "predecessor_artifact_id, predecessor_artifact_sha256, pre_fingerprint_sha256, "
        "post_fingerprint_sha256, applied_at_utc, manifest_digest_sha256 "
        "FROM main.c1_migration_ledger ORDER BY ordinal"
    ).fetchall()
    expected_ledger = [tuple(item) for item in expected["ledger_rows"]]
    if len(ledger_rows) != expected_ledger_count or ledger_rows != expected_ledger:
        raise RuntimeError("physical migration ledger chain or excluded evidence mismatch")
    if any(item[1] != index for index, item in enumerate(ledger_rows, 1)):
        raise RuntimeError("migration ledger ordinals are not contiguous")
    lineage_id = tuple(lineage)[1]
    if any(item[0] != lineage_id for item in ledger_rows):
        raise RuntimeError("migration ledger lineage identity mismatch")
    if ledger_rows[0][4:7] != (None, None, None):
        raise RuntimeError("ordinal-1 predecessor identity must be NULL")
    if lineage_row[5] != "c1_0001_lineage_bootstrap_v1":
        raise RuntimeError("ordinal-1 bootstrap artifact identity mismatch")
    if ledger_rows[0][2] != lineage_row[5] or ledger_rows[0][10] != lineage_row[4]:
        raise RuntimeError("ordinal-1 ledger does not bind bootstrap artifact or Manifest")
    if ledger_rows[0][7] != lineage_row[7] or ledger_rows[0][8] != lineage_row[8]:
        raise RuntimeError("ordinal-1 ledger does not bind bootstrap fingerprints")
    if not (
        lineage_row[10] == disposition[4] == history[6] == ledger_rows[0][9]
    ):
        raise RuntimeError("ordinal-1 rows do not share the canonical operation timestamp")
    if not re.fullmatch(r"[0-9a-f]{64}", ledger_rows[0][3]):
        raise RuntimeError("ordinal-1 artifact checksum is not lowercase SHA-256")
    if scope == "ORDINAL_2_POST":
        if ledger_rows[1][2] != "c1_0002_core_schema_baseline_v1":
            raise RuntimeError("ordinal-2 artifact identity mismatch")
        if ledger_rows[1][3] != "26c09f7377a4a45c214ccc9a16af6e865e24b87149adcf35c12af47b3c17fd8a":
            raise RuntimeError("ordinal-2 artifact checksum mismatch")
        if ledger_rows[1][4:7] != (1, ledger_rows[0][2], ledger_rows[0][3]):
            raise RuntimeError("ordinal-2 predecessor does not bind ordinal-1 artifact")
        if ledger_rows[1][7] != ledger_rows[0][8]:
            raise RuntimeError("ordinal-2 pre-fingerprint does not bind ordinal-1 post-fingerprint")
        if not re.fullmatch(r"[0-9a-f]{64}", ledger_rows[1][8]) or not re.fullmatch(r"[0-9a-f]{64}", ledger_rows[1][10]):
            raise RuntimeError("ordinal-2 fingerprint or Manifest digest is not lowercase SHA-256")
        metadata_rows = connection.execute(
            "SELECT key, value, updated_at_utc FROM main.installation_metadata ORDER BY key"
        ).fetchall()
        expected_metadata = [tuple(item) for item in expected["installation_metadata_rows"]]
        if len(metadata_rows) != 9 or metadata_rows != expected_metadata:
            raise RuntimeError("installation metadata seed rows mismatch")
        metadata_by_key = {item[0]: item[1] for item in metadata_rows}
        expected_metadata_keys = {
            "installation_id", "database_created_at_utc", "last_event_sequence",
            "last_event_hash", "genesis_version", "canonicalization_version",
            "hash_algorithm_version", "audit_hash_profile_range:0000000000000000001",
            "schema_format_version",
        }
        if set(metadata_by_key) != expected_metadata_keys:
            raise RuntimeError("installation metadata key inventory mismatch")
        fixed_metadata = {
            "last_event_sequence": "0",
            "last_event_hash": "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8",
            "genesis_version": "clea-audit-genesis-v1",
            "canonicalization_version": "clea-event-jcs-v1",
            "hash_algorithm_version": "clea-event-hash-v1",
            "audit_hash_profile_range:0000000000000000001":
                '{"canonicalization_version":"clea-event-jcs-v1","hash_algorithm_version":"clea-event-hash-v1","start_sequence":1}',
        }
        if any(metadata_by_key[key] != value for key, value in fixed_metadata.items()):
            raise RuntimeError("installation metadata fixed genesis values mismatch")
        if any(item[2] != ledger_rows[1][9] for item in metadata_rows):
            raise RuntimeError("installation metadata timestamps do not match ordinal-2 operation time")
    return {
        "scope": scope, "ordinal": expected_ordinal,
        "lineage_id": lineage_id, "source_disposition": disposition[1],
        "source_inventory_row_count": 0,
        "ledger_row_count": len(ledger_rows), "schema": schema,
        "excluded_physical_fields_validated": True,
    }


def inspect_database(path: str | Path, expected_version: tuple[int, int, int] = (3, 37, 0)) -> dict:
    database_path = Path(path).resolve()
    raw_hash_before = hashlib.sha256(database_path.read_bytes()).hexdigest()
    connection = sqlite3.connect(database_path.as_uri() + "?mode=ro", uri=True, isolation_level=None)
    try:
        actual_version = sqlite3.sqlite_version_info
        if tuple(actual_version) != tuple(expected_version):
            raise RuntimeError(f"SQLite runtime mismatch: expected {expected_version}, got {actual_version}")
        connection.execute("PRAGMA query_only=ON")
        connection.execute("BEGIN")
        if connection.execute("PRAGMA encoding").fetchone()[0] != "UTF-8":
            raise RuntimeError("database encoding is not exact UTF-8")
        if connection.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise RuntimeError("quick_check rejected database")
        if connection.execute("PRAGMA foreign_key_check").fetchall():
            raise RuntimeError("foreign_key_check rejected database")

        schema_rows = connection.execute(
            "SELECT type, name, tbl_name, sql FROM main.sqlite_schema"
        ).fetchall()
        schema_rows.sort(key=lambda item: tuple(
            (value or "").encode("utf-8") for value in (item[0], item[1], item[2])
        ))
        schema_records = _records(
            ("type", "name", "tbl_name", "sql"), schema_rows
        )
        schema_stream = counted(schema_records)

        app_tables = sorted(
            (name for kind, name, _parent, _sql in schema_rows
             if kind in ("table", "view") and not name.startswith("sqlite_")),
            key=lambda name: name.encode("utf-8"),
        )
        table_list = connection.execute("PRAGMA main.table_list").fetchall()
        group_outputs: list[dict] = []

        for table in app_tables:
            table_list_rows = [item for item in table_list if item[0] == "main" and item[1] == table]
            groups = (
                ("table_list", table, table_list_rows),
                ("table_xinfo", table, connection.execute(
                    f"PRAGMA main.table_xinfo({_quote(table)})").fetchall()),
                ("index_list", table, connection.execute(
                    f"PRAGMA main.index_list({_quote(table)})").fetchall()),
                ("foreign_key_list", table, connection.execute(
                    f"PRAGMA main.foreign_key_list({_quote(table)})").fetchall()),
            )
            for group_name, parent_name, rows in groups:
                stream = counted(_records(GROUPS[group_name], rows))
                group_outputs.append({
                    "parent_table": table, "group": group_name,
                    "parent_object": parent_name, "record_count": len(rows),
                    "hex": stream.hex(), "byte_length": len(stream),
                })
            indexes = connection.execute(
                f"PRAGMA main.index_list({_quote(table)})"
            ).fetchall()
            for index_row in indexes:
                index_name = index_row[1]
                rows = connection.execute(
                    f"PRAGMA main.index_xinfo({_quote(index_name)})"
                ).fetchall()
                stream = counted(_records(GROUPS["index_xinfo"], rows))
                group_outputs.append({
                    "parent_table": table, "group": "index_xinfo",
                    "parent_object": index_name, "record_count": len(rows),
                    "hex": stream.hex(), "byte_length": len(stream),
                })

        group_outputs.sort(key=lambda item: (
            item["parent_table"].encode("utf-8"),
            ("table_list", "table_xinfo", "index_list", "index_xinfo", "foreign_key_list").index(item["group"]),
            item["parent_object"].encode("utf-8"),
        ))
        group_bundle = counted(
            frame(item["group"].encode("ascii"))
            + frame(b"main")
            + frame(item["parent_object"].encode("utf-8"))
            + bytes.fromhex(item["hex"])
            for item in group_outputs
        )
        schema_inventory_payload = counted((schema_stream, group_bundle))
        schema_inventory_digest = digest(
            "CLEA-SQLITE-SCHEMA-INVENTORY", schema_inventory_payload
        )
        raw_hash_after = hashlib.sha256(database_path.read_bytes()).hexdigest()
        if raw_hash_after != raw_hash_before:
            raise RuntimeError("database fixture bytes changed during oracle inspection")

        return {
            "oracle_stage": "sqlite-schema-and-introspection-foundation",
            "complete_c1_fingerprint": False,
            "sqlite_version": ".".join(map(str, actual_version)),
            "encoding": "UTF-8",
            "user_version": connection.execute("PRAGMA user_version").fetchone()[0],
            "schema_object_count": len(schema_rows),
            "application_table_count": len(app_tables),
            "introspection_group_count": len(group_outputs),
            "schema_object_stream": {"hex": schema_stream.hex(), "byte_length": len(schema_stream)},
            "introspection_group_bundle": {"hex": group_bundle.hex(), "byte_length": len(group_bundle)},
            "schema_inventory_payload": {"hex": schema_inventory_payload.hex(),
                                         "byte_length": len(schema_inventory_payload)},
            "schema_inventory_preimage": {"hex": digest_preimage("CLEA-SQLITE-SCHEMA-INVENTORY", schema_inventory_payload).hex(), "byte_length": len(digest_preimage("CLEA-SQLITE-SCHEMA-INVENTORY", schema_inventory_payload))},
            "schema_inventory_sha256": schema_inventory_digest.hex(),
            "introspection_groups": group_outputs,
            "database_file_sha256_before": raw_hash_before,
            "database_file_sha256_after": raw_hash_after,
        }
    finally:
        try:
            connection.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        connection.close()


def inspect_ordinal3_database(path: str | Path, expected: dict) -> dict:
    """Run the complete independent Ordinal-3 fingerprint against a read-only snapshot.

    The caller must provide the complete physical evidence rows obtained from
    independently admitted Manifest and runner operation records. No expected
    identity or excluded field is trusted from the database itself.
    """
    database_path = Path(path).resolve()
    if sqlite3.sqlite_version_info != (3, 37, 0):
        raise RuntimeError(
            "Ordinal-3 oracle requires exact SQLite 3.37.0; found "
            + sqlite3.sqlite_version
        )
    raw_hash_before = hashlib.sha256(database_path.read_bytes()).hexdigest()
    connection = sqlite3.connect(
        database_path.as_uri() + "?mode=ro", uri=True, isolation_level=None
    )
    result = None
    try:
        connection.execute("PRAGMA query_only=ON")
        if connection.execute("PRAGMA query_only").fetchone()[0] != 1:
            raise RuntimeError("oracle connection is not query-only")
        connection.execute("BEGIN")
        if connection.execute("PRAGMA encoding").fetchone()[0] != "UTF-8":
            raise RuntimeError("database encoding is not exact UTF-8")
        if connection.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise RuntimeError("quick_check rejected database")
        if connection.execute("PRAGMA foreign_key_check").fetchall():
            raise RuntimeError("foreign_key_check rejected database")
        result = fingerprint_ordinal3_independent(connection, expected)
        if result.get("complete_c1_fingerprint") is not True:
            raise RuntimeError("Ordinal-3 oracle did not produce a complete fingerprint")
    finally:
        try:
            connection.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        connection.close()
    raw_hash_after = hashlib.sha256(database_path.read_bytes()).hexdigest()
    if raw_hash_after != raw_hash_before:
        raise RuntimeError("database fixture bytes changed during ordinal-3 oracle inspection")
    runtime_connection = sqlite3.connect(":memory:")
    try:
        runtime = {
            "sqlite_version": sqlite3.sqlite_version,
            "sqlite_source_id": runtime_connection.execute(
                "SELECT sqlite_source_id()"
            ).fetchone()[0],
            "compile_options": sorted(
                row[0] for row in runtime_connection.execute("PRAGMA compile_options")
            ),
        }
    finally:
        runtime_connection.close()
    return {
        "oracle_stage": "independent-ordinal-3-semantic-fingerprint",
        "complete_c1_fingerprint": True,
        "read_only": True,
        "transaction_snapshot": True,
        "sqlite_runtime": runtime,
        "database_file_sha256_before": raw_hash_before,
        "database_file_sha256_after": raw_hash_after,
        "fingerprint_evidence": encode_evidence_tree(result),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("database", type=Path)
    parser.add_argument(
        "--scope", choices=("schema", "ordinal3-post"), default="schema",
        help="schema emits the introspection foundation; ordinal3-post emits the full independent fingerprint",
    )
    parser.add_argument(
        "--expected-json", type=Path,
        help="JSON file containing separately admitted Ordinal-3 physical evidence rows",
    )
    args = parser.parse_args()
    if args.scope == "ordinal3-post":
        if args.expected_json is None:
            parser.error("--expected-json is required for --scope ordinal3-post")
        expected = json.loads(args.expected_json.read_text(encoding="utf-8"))
        output = inspect_ordinal3_database(args.database, expected)
    else:
        if args.expected_json is not None:
            parser.error("--expected-json is only valid with --scope ordinal3-post")
        output = inspect_database(args.database)
    print(json.dumps(output, separators=(",", ":"), sort_keys=True))


if __name__ == "__main__":
    main()



# Normative C1 inventory projections (byte grammar v1, §15).
CONTROL_PROJECTIONS = {
    "c1_lineage_state": (
        "state_id", "lineage_id", "lineage_contract_version",
        "manifest_format_version", "bootstrap_artifact_id", "baseline_id", "status",
    ),
    "c1_migration_ledger": (
        "lineage_id", "ordinal", "artifact_id", "artifact_sha256",
        "predecessor_ordinal", "predecessor_artifact_id",
        "predecessor_artifact_sha256",
    ),
    "c1_source_inventory": (
        "inventory_id", "source_object_name", "source_object_type",
        "source_schema_sql_sha256", "row_count", "typed_content_digest_sha256",
        "inventory_format_version",
    ),
    "c1_source_disposition": (
        "state_id", "disposition", "inventory_digest_sha256", "baseline_id",
        "contract_version",
    ),
    "c1_source_disposition_history": (
        "from_disposition", "to_disposition", "inventory_digest_sha256",
        "contract_id",
    ),
}
ORDINAL1_METADATA_TABLES = (
    "c1_lineage_state", "c1_migration_ledger", "c1_source_disposition",
    "c1_source_disposition_history", "c1_source_inventory",
)
ORDINAL2_METADATA_TABLES = ORDINAL1_METADATA_TABLES + ("installation_metadata",)
ORDINAL3_METADATA_TABLES = ORDINAL2_METADATA_TABLES + ("process_creation_observation_state",)
CONTROL_PROJECTIONS["process_creation_observation_state"] = ("singleton",)


def _table_columns(connection: sqlite3.Connection, table_name: str) -> list[tuple]:
    return connection.execute(
        f"PRAGMA main.table_xinfo({_quote(table_name)})"
    ).fetchall()


def _column_names(connection: sqlite3.Connection, table_name: str) -> tuple[str, ...]:
    return tuple(item[1] for item in _table_columns(connection, table_name))


def _projected_row_stream_evidence(
    connection: sqlite3.Connection, table_name: str, columns: Sequence[str]
) -> dict:
    actual = _column_names(connection, table_name)
    if any(name not in actual for name in columns) or len(set(columns)) != len(columns):
        raise RuntimeError(f"projection columns mismatch: {table_name}")
    quoted = ", ".join(_quote(name) for name in columns)
    values = connection.execute(
        f"SELECT {quoted} FROM main.{_quote(table_name)}"
    ).fetchall()
    encoded_rows = sorted(row(item) for item in values)
    row_preimages = [digest_preimage("CLEA-SQLITE-ROW", encoded) for encoded in encoded_rows]
    row_digests = [hashlib.sha256(preimage).digest() for preimage in row_preimages]
    stream = counted(row_digests)
    preimage = digest_preimage("CLEA-SQLITE-TABLE-DATA", stream)
    return {
        "row_count": len(values),
        "rows": encoded_rows,
        "row_preimages": row_preimages,
        "row_digests": row_digests,
        "table_data_payload": stream,
        "table_data_preimage": preimage,
        "table_data_digest": hashlib.sha256(preimage).digest(),
    }


def _projected_row_stream(
    connection: sqlite3.Connection, table_name: str, columns: Sequence[str]
) -> tuple[int, bytes, list[bytes]]:
    evidence = _projected_row_stream_evidence(connection, table_name, columns)
    return evidence["row_count"], evidence["table_data_digest"], evidence["rows"]


def _full_table_stream(
    connection: sqlite3.Connection, table_name: str
) -> tuple[int, bytes, list[bytes]]:
    return _projected_row_stream(connection, table_name, _column_names(connection, table_name))


def _column_inventory_digest(connection: sqlite3.Connection, table_name: str) -> bytes:
    rows = _table_columns(connection, table_name)
    encoded = _records(GROUPS["table_xinfo"], rows)
    # The descriptor sub-digest is raw SHA256(COUNTED(records)), no domain.
    return hashlib.sha256(counted(encoded)).digest()


def _table_descriptor(connection: sqlite3.Connection, table_name: str) -> bytes:
    listed = [
        item for item in connection.execute("PRAGMA main.table_list").fetchall()
        if item[0] == "main" and item[1] == table_name
    ]
    if len(listed) != 1:
        raise RuntimeError(f"table_list pairing mismatch: {table_name}")
    item = listed[0]
    columns = _table_columns(connection, table_name)
    if item[3] != len(columns):
        raise RuntimeError(f"table column count mismatch: {table_name}")
    return record((
        ("schema_name", item[0]),
        ("table_name", table_name),
        ("strict", item[5]),
        ("column_count", item[3]),
        ("column_inventory_sha256", _column_inventory_digest(connection, table_name).hex()),
    ))


def build_source_inventory(connection: sqlite3.Connection) -> dict:
    """Derive source inventory exclusively from the live database and C1 rows."""
    source_rows = connection.execute(
        "SELECT inventory_id, source_object_name, source_object_type, "
        "source_schema_sql_sha256, row_count, typed_content_digest_sha256, "
        "inventory_format_version, inventory_digest_sha256 "
        "FROM main.c1_source_inventory"
    ).fetchall()
    if source_rows:
        raise RuntimeError(
            "non-empty source inventory is outside the admitted fresh-baseline profile"
        )
    pairs = []
    seen = set()
    for item in source_rows:
        (inventory_id, name, kind, schema_hash, stored_count, stored_content,
         format_version, aggregate_hash) = item
        identity = (kind, name)
        if identity in seen or kind not in {"table", "index", "trigger", "view"}:
            raise RuntimeError("duplicate or unrecognized source inventory object")
        seen.add(identity)
        live = connection.execute(
            "SELECT type, name, tbl_name, sql FROM main.sqlite_schema WHERE type=? AND name=?",
            (kind, name),
        ).fetchall()
        if len(live) != 1 or live[0][3] is None:
            raise RuntimeError(f"source object missing or has NULL SQL: {name}")
        sql_bytes = live[0][3].encode("utf-8", "strict")
        actual_schema_hash = hashlib.sha256(sql_bytes).hexdigest()
        if schema_hash != actual_schema_hash:
            raise RuntimeError(f"source schema hash mismatch: {name}")
        if kind == "table":
            count, content_digest, _rows = _full_table_stream(connection, name)
            if stored_count != count:
                raise RuntimeError(f"source row count mismatch: {name}")
            if not isinstance(stored_content, str) or len(stored_content) != 64:
                raise RuntimeError(f"source typed digest invalid: {name}")
            live_digest = content_digest
        else:
            if stored_count is not None or stored_content is not None:
                raise RuntimeError(f"non-table source has table data fields: {name}")
            live_digest = digest("CLEA-SQLITE-SOURCE-SCHEMA", sql_bytes)
        descriptor = record((
            ("inventory_id", inventory_id),
            ("source_object_name", name),
            ("source_object_type", kind),
            ("source_schema_sql_sha256", schema_hash),
            ("row_count", stored_count),
            ("typed_content_digest_sha256", stored_content),
            ("inventory_format_version", format_version),
            ("inventory_digest_sha256", aggregate_hash),
        ))
        pairs.append((kind.encode("utf-8"), name.encode("utf-8"),
                      frame(descriptor) + live_digest, descriptor, live_digest))
    pairs.sort(key=lambda item: (item[0], item[1]))
    payload = counted(item[2] for item in pairs)
    return {
        "pair_count": len(pairs),
        "pairs": [{"descriptor_hex": item[3].hex(), "live_digest_hex": item[4].hex()}
                  for item in pairs],
        "payload": payload,
        "digest_preimage": digest_preimage("CLEA-SQLITE-SOURCE-INVENTORY", payload),
        "digest": digest("CLEA-SQLITE-SOURCE-INVENTORY", payload),
    }


def build_table_digest_nodes(table_descriptor: bytes, table_data_digest: bytes) -> dict:
    if type(table_descriptor) is not bytes or not table_descriptor:
        raise TypeError("table descriptor must be non-empty bytes")
    if type(table_data_digest) is not bytes or len(table_data_digest) != 32:
        raise ValueError("table data digest must be a raw 32-byte SHA-256 digest")
    descriptor_preimage = digest_preimage("CLEA-SQLITE-TABLE-DESCRIPTOR", table_descriptor)
    descriptor_digest = hashlib.sha256(descriptor_preimage).digest()
    table_payload = counted((table_descriptor, table_data_digest))
    table_preimage = digest_preimage("CLEA-SQLITE-TABLE", table_payload)
    return {
        "descriptor_preimage": descriptor_preimage,
        "descriptor_digest": descriptor_digest,
        "table_payload": table_payload,
        "table_preimage": table_preimage,
        "table_digest": hashlib.sha256(table_preimage).digest(),
    }


def build_active_inventory(connection: sqlite3.Connection, scope: str) -> dict:
    if scope == "ORDINAL_1_PRE":
        payload = counted([])
        return {"pair_count": 0, "pairs": [], "payload": payload,
                "digest_preimage": digest_preimage("CLEA-SQLITE-ACTIVE-INVENTORY", payload),
                "digest": digest("CLEA-SQLITE-ACTIVE-INVENTORY", payload)}
    if scope not in {"ORDINAL_2_POST", "ORDINAL_3_POST"}:
        raise ValueError("unknown fingerprint scope")
    active_tables = ORDINAL3_ACTIVE_TABLES if scope == "ORDINAL_3_POST" else ORDINAL2_ACTIVE_TABLES
    pairs = []
    for name in sorted(active_tables, key=lambda value: value.encode("utf-8")):
        descriptor = _table_descriptor(connection, name)
        stream = _projected_row_stream_evidence(
            connection, name, _column_names(connection, name)
        )
        count, table_digest = stream["row_count"], stream["table_data_digest"]
        active_descriptor = record((
            ("table_name", name),
            ("column_count", len(_table_columns(connection, name))),
            ("column_inventory_sha256", _column_inventory_digest(connection, name).hex()),
            ("row_count_decimal", str(count)),
        ))
        table_descriptor = _table_descriptor(connection, name)
        table_nodes = build_table_digest_nodes(table_descriptor, table_digest)
        descriptor_digest = table_nodes["descriptor_digest"]
        table_payload = table_nodes["table_payload"]
        table_node_digest = table_nodes["table_digest"]
        pair = frame(active_descriptor) + table_digest
        pairs.append((pair, name, descriptor, table_digest, count, stream,
                      active_descriptor, table_descriptor, descriptor_digest,
                      table_payload, table_node_digest))
    payload = counted(item[0] for item in pairs)
    return {
        "pair_count": len(pairs),
        "pairs": [{
            "table": item[1], "active_descriptor_hex": item[6].hex(),
            "table_descriptor_hex": item[7].hex(),
            "table_descriptor_preimage_hex": build_table_digest_nodes(item[7], item[3])["descriptor_preimage"].hex(),
            "table_descriptor_sha256": item[8].hex(),
            "table_data_payload_hex": item[5]["table_data_payload"].hex(),
            "row_hex": [value.hex() for value in item[5]["rows"]],
            "row_preimage_hex": [value.hex() for value in item[5]["row_preimages"]],
            "row_digest_hex": [value.hex() for value in item[5]["row_digests"]],
            "table_data_preimage_hex": item[5]["table_data_preimage"].hex(),
            "table_data_sha256": item[3].hex(), "row_count": item[4],
            "table_payload_hex": item[9].hex(),
            "table_preimage_hex": build_table_digest_nodes(item[7], item[3])["table_preimage"].hex(),
            "table_sha256": item[10].hex(),
        } for item in pairs],
        "payload": payload,
        "digest_preimage": digest_preimage("CLEA-SQLITE-ACTIVE-INVENTORY", payload),
        "digest": digest("CLEA-SQLITE-ACTIVE-INVENTORY", payload),
    }


ORACLE_RUNTIME_INSTALLATION_ID = "$CLEA_RUNTIME_INSTALLATION_ID_V2$"
ORACLE_RUNTIME_DATABASE_CREATED_AT = "$CLEA_RUNTIME_DATABASE_CREATED_AT_UTC_V2$"
ORACLE_RUNTIME_UPDATED_AT = "$CLEA_RUNTIME_UPDATED_AT_UTC_V2$"
ORACLE_INSTALLATION_METADATA_KEYS = {
    "installation_id", "database_created_at_utc", "last_event_sequence",
    "last_event_hash", "genesis_version", "canonicalization_version",
    "hash_algorithm_version",
    "audit_hash_profile_range:0000000000000000001",
    "schema_format_version",
}


def _normalized_installation_metadata_rows(connection: sqlite3.Connection) -> tuple[list[tuple], dict]:
    """Independently validate runtime metadata and emit normalized profile-v2 rows."""
    rows = connection.execute(
        "SELECT key, value, updated_at_utc FROM main.installation_metadata ORDER BY key"
    ).fetchall()
    if len(rows) != 9 or {item[0] for item in rows} != ORACLE_INSTALLATION_METADATA_KEYS:
        raise ValueError("ORDINAL_2_POST requires the exact nine installation metadata keys")
    metadata = {key: (value, updated_at) for key, value, updated_at in rows}
    installation_id = metadata["installation_id"][0]
    if type(installation_id) is not str:
        raise ValueError("installation_id must be canonical UUIDv4 text")
    try:
        parsed_id = uuid.UUID(installation_id)
    except (ValueError, AttributeError) as exc:
        raise ValueError("installation_id must be canonical UUIDv4 text") from exc
    if parsed_id.version != 4 or str(parsed_id) != installation_id:
        raise ValueError("installation_id must be canonical UUIDv4 text")
    created_at = metadata["database_created_at_utc"][0]
    if type(created_at) is not str or re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}[.][0-9]{3}Z",
        created_at,
    ) is None:
        raise ValueError("database_created_at_utc must be canonical UTC millisecond text")
    try:
        dt.datetime.fromisoformat(created_at[:-1] + "+00:00")
    except ValueError as exc:
        raise ValueError("database_created_at_utc must be a valid UTC timestamp") from exc
    if any(updated_at != created_at for _key, _value, updated_at in rows):
        raise ValueError("installation_metadata updated_at_utc values must equal database creation time")
    fixed_values = {
        "last_event_sequence": "0",
        "last_event_hash": "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8",
        "genesis_version": "clea-audit-genesis-v1",
        "canonicalization_version": "clea-event-jcs-v1",
        "hash_algorithm_version": "clea-event-hash-v1",
        "audit_hash_profile_range:0000000000000000001": (
            '{"canonicalization_version":"clea-event-jcs-v1",'
            '"hash_algorithm_version":"clea-event-hash-v1","start_sequence":1}'
        ),
        "schema_format_version": "c1/clea-c1-lineage-v1/2",
    }
    for key, expected in fixed_values.items():
        if metadata[key][0] != expected:
            raise ValueError("installation_metadata fixed seed value mismatch: " + key)
    normalized = []
    for key, value, _updated_at in rows:
        if key == "installation_id":
            value = ORACLE_RUNTIME_INSTALLATION_ID
        elif key == "database_created_at_utc":
            value = ORACLE_RUNTIME_DATABASE_CREATED_AT
        normalized.append((key, value, ORACLE_RUNTIME_UPDATED_AT))
    runtime = {
        "installation_id": installation_id,
        "database_created_at_utc": created_at,
        "updated_at_utc": created_at,
    }
    return normalized, runtime


def build_metadata_inventory(connection: sqlite3.Connection, scope: str) -> dict:
    if scope == "ORDINAL_1_PRE":
        names = ORDINAL1_METADATA_TABLES
    elif scope == "ORDINAL_2_POST":
        names = ORDINAL2_METADATA_TABLES
    elif scope == "ORDINAL_3_POST":
        names = ORDINAL3_METADATA_TABLES
    else:
        raise ValueError("unknown fingerprint scope")
    pairs = []
    child_digests = {}
    table_streams = {}
    for name in sorted(names, key=lambda value: value.encode("utf-8")):
        if name == "installation_metadata":
            normalized_rows, runtime_metadata = _normalized_installation_metadata_rows(connection)
            encoded_rows = sorted(row(item) for item in normalized_rows)
            row_preimages = [digest_preimage("CLEA-SQLITE-ROW", encoded) for encoded in encoded_rows]
            row_digests = [hashlib.sha256(preimage).digest() for preimage in row_preimages]
            table_payload = counted(row_digests)
            table_preimage = digest_preimage("CLEA-SQLITE-TABLE-DATA", table_payload)
            stream = {
                "row_count": len(normalized_rows), "rows": encoded_rows,
                "row_preimages": row_preimages, "row_digests": row_digests,
                "table_data_payload": table_payload,
                "table_data_preimage": table_preimage,
                "table_data_digest": hashlib.sha256(table_preimage).digest(),
            }
        else:
            columns = CONTROL_PROJECTIONS[name]
            stream = _projected_row_stream_evidence(connection, name, columns)
        count, table_digest = stream["row_count"], stream["table_data_digest"]
        pair = frame(name.encode("utf-8")) + u64(count) + table_digest
        pairs.append(pair)
        child_digests[name] = table_digest
        table_streams[name] = {
            "row_hex": [value.hex() for value in stream["rows"]],
            "row_preimage_hex": [value.hex() for value in stream["row_preimages"]],
            "row_digest_hex": [value.hex() for value in stream["row_digests"]],
            "table_data_payload_hex": stream["table_data_payload"].hex(),
            "table_data_preimage_hex": stream["table_data_preimage"].hex(),
            "table_data_sha256": table_digest.hex(),
            "row_count": count,
        }
    payload = counted(pairs)
    return {
        "pair_count": len(pairs),
        "pairs_hex": [item.hex() for item in pairs],
        "child_digests": {name: value.hex() for name, value in child_digests.items()},
        "table_streams": table_streams,
        "payload": payload,
        "digest_preimage": digest_preimage("CLEA-SQLITE-METADATA-INVENTORY", payload),
        "digest": digest("CLEA-SQLITE-METADATA-INVENTORY", payload),
        "ledger_projection_digest": child_digests["c1_migration_ledger"],
        "runtime_installation_metadata": runtime_metadata if scope in {"ORDINAL_2_POST", "ORDINAL_3_POST"} else None,
    }


def build_ledger_projection(connection: sqlite3.Connection) -> dict:
    stream = _projected_row_stream_evidence(
        connection, "c1_migration_ledger", CONTROL_PROJECTIONS["c1_migration_ledger"]
    )
    return {
        "row_count": stream["row_count"],
        "row_hex": [item.hex() for item in stream["rows"]],
        "row_preimage_hex": [item.hex() for item in stream["row_preimages"]],
        "row_digest_hex": [item.hex() for item in stream["row_digests"]],
        "table_data_payload_hex": stream["table_data_payload"].hex(),
        "table_data_preimage_hex": stream["table_data_preimage"].hex(),
        "digest": stream["table_data_digest"],
    }


def build_schema_inventory_digest(schema_object_stream: bytes,
                                  introspection_group_stream: bytes) -> bytes:
    return digest(
        "CLEA-SQLITE-SCHEMA-INVENTORY",
        counted((schema_object_stream, introspection_group_stream)),
    )



# This envelope has a deliberately narrower JCS data model than
# general JSON: fixed ASCII property names and string values only.
# Serialize strings using RFC 8785 escaping rules, then sort property
# names by their ASCII/UTF-16 order (identical for this fixed key set).
def _jcs_quote_string(value: str) -> str:
    if type(value) is not str or any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        raise ValueError("JCS strings must contain Unicode scalar values")
    out = ['"']
    short_escapes = {8: r"\b", 9: r"\t", 10: r"\n",
                     12: r"\f", 13: r"\r"}
    for ch in value:
        codepoint = ord(ch)
        if ch == '"':
            out.append(r'\"')
        elif ch == "\\":
            out.append(r"\\")
        elif codepoint in short_escapes:
            out.append(short_escapes[codepoint])
        elif codepoint < 0x20:
            out.append("\\u%04x" % codepoint)
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)

def _jcs_serialize_string_object(obj: dict) -> str:
    if type(obj) is not dict or any(type(k) is not str for k in obj):
        raise ValueError("JCS envelope objects must be string-keyed objects")
    if any(not key.isascii() for key in obj):
        raise ValueError("envelope property names must be ASCII")
    if any(type(value) is not str for value in obj.values()):
        raise ValueError("JCS envelope values must be strings")
    return "{" + ",".join(
        _jcs_quote_string(key) + ":" + _jcs_quote_string(obj[key])
        for key in sorted(obj)
    ) + "}"


def build_semantic_envelope(
    *, scope: str, lineage_id: str, ordinal: int, user_version: int,
    source_disposition: str, schema_digest: bytes, source_digest: bytes,
    active_digest: bytes, metadata_digest: bytes, ledger_digest: bytes,
    active_business_table_count: int,
) -> tuple[bytes, bytes]:
    if scope not in {"ORDINAL_1_PRE", "ORDINAL_2_POST", "ORDINAL_3_POST"}:
        raise ValueError("unknown fingerprint scope")
    expected_ordinal = {"ORDINAL_1_PRE": 1, "ORDINAL_2_POST": 2, "ORDINAL_3_POST": 3}[scope]
    if ordinal != expected_ordinal or user_version != expected_ordinal:
        raise ValueError("ordinal and user_version must match the selected scope")
    expected_active_count = {"ORDINAL_1_PRE": 0, "ORDINAL_2_POST": 20, "ORDINAL_3_POST": 21}[scope]
    if active_business_table_count != expected_active_count:
        raise ValueError("active business table count does not match scope")
    if source_disposition != "NO_LEGACY_SOURCE":
        raise ValueError("unsupported source disposition for v1 fresh baseline")
    for name, value in (
        ("schema_digest", schema_digest), ("source_digest", source_digest),
        ("active_digest", active_digest), ("metadata_digest", metadata_digest),
        ("ledger_digest", ledger_digest),
    ):
        if type(value) is not bytes or len(value) != 32:
            raise ValueError(name + " must be a raw 32-byte SHA-256 digest")
    if type(lineage_id) is not str or not lineage_id:
        raise ValueError("lineage_id must be a non-empty string")
    if any(0xD800 <= ord(char) <= 0xDFFF for char in lineage_id):
        raise ValueError("lineage_id contains an invalid Unicode surrogate")
    values = {
        "active_business_table_count_decimal": str(active_business_table_count),
        "active_inventory_sha256": active_digest.hex(),
        "database_encoding": "UTF-8",
        "envelope_version": "clea-sqlite-semantic-fingerprint-envelope/1",
        "integrity_results": {"foreign_key_check": "PASS", "quick_check": "ok"},
        "ledger_projection_sha256": ledger_digest.hex(),
        "lineage_id": lineage_id,
        "metadata_inventory_sha256": metadata_digest.hex(),
        "ordinal_decimal": str(ordinal),
        "profile_id": "clea-sqlite-semantic-fingerprint/3" if scope == "ORDINAL_3_POST" else "clea-sqlite-semantic-fingerprint/2",
        "schema_inventory_sha256": schema_digest.hex(),
        "scope": scope,
        "source_disposition": source_disposition,
        "source_inventory_sha256": source_digest.hex(),
        "user_version_decimal": str(user_version),
    }
    if len(values) != 15 or any(not isinstance(value, str) for key, value in values.items()
                                if key != "integrity_results"):
        raise RuntimeError("semantic envelope shape/type violation")
    outer = dict(values)
    outer["integrity_results"] = _jcs_serialize_string_object(values["integrity_results"])
    canonical_text = "{" + ",".join(
        _jcs_quote_string(key) + ":" + (
            outer[key] if key == "integrity_results"
            else _jcs_quote_string(outer[key])
        )
        for key in sorted(outer)
    ) + "}"
    canonical = canonical_text.encode("utf-8", errors="strict")
    return canonical, digest("CLEA-SQLITE-SEMANTIC-FINGERPRINT", canonical)



def encode_evidence_tree(value):
    """Convert byte-bearing oracle evidence to deterministic JSON-safe values.

    Every byte string is represented by both its exact hex and byte length.
    Mapping keys and non-byte scalar values are preserved without coercion.
    """
    if type(value) is bytes:
        return {"hex": value.hex(), "byte_length": len(value)}
    if type(value) is list:
        return [encode_evidence_tree(item) for item in value]
    if type(value) is tuple:
        return [encode_evidence_tree(item) for item in value]
    if type(value) is dict:
        if any(type(key) is not str for key in value):
            raise TypeError("oracle evidence mapping keys must be strings")
        return {
            key: encode_evidence_tree(value[key])
            for key in sorted(value, key=lambda item: item.encode("utf-8", "strict"))
        }
    if value is None or type(value) in (str, int, float, bool):
        return value
    raise TypeError("unsupported oracle evidence value: " + type(value).__name__)

def build_inventory_components(connection: sqlite3.Connection, scope: str) -> dict:
    """Build independent source/active/metadata/ledger inventory components.

    Caller must have admitted the database and hold a read-only snapshot.
    """
    source = build_source_inventory(connection)
    active = build_active_inventory(connection, scope)
    metadata = build_metadata_inventory(connection, scope)
    ledger = build_ledger_projection(connection)
    if ledger["digest"] != metadata["ledger_projection_digest"]:
        raise RuntimeError("ledger projection and metadata child digest diverged")
    components = {
        "source_inventory": source,
        "active_inventory": active,
        "metadata_inventory": metadata,
        "ledger_projection": ledger,
    }
    return {
        **components,
        "json_evidence": encode_evidence_tree(components),
        "complete_c1_fingerprint": False,
    }


def build_ordinal3_schema_inventory(connection: sqlite3.Connection) -> dict:
    """Independently serialize schema objects and SQLite introspection for Ordinal 3."""
    schema_rows = connection.execute(
        "SELECT type, name, tbl_name, sql FROM main.sqlite_schema"
    ).fetchall()
    schema_rows.sort(key=lambda item: tuple(
        (value or "").encode("utf-8") for value in (item[0], item[1], item[2])
    ))
    schema_stream = counted(_records(("type", "name", "tbl_name", "sql"), schema_rows))
    group_outputs = []
    tables = sorted(
        (name for kind, name, _parent, _sql in schema_rows if kind == "table"),
        key=lambda value: value.encode("utf-8"),
    )
    table_list = connection.execute("PRAGMA main.table_list").fetchall()
    for table in tables:
        table_list_rows = [item for item in table_list if item[0] == "main" and item[1] == table]
        groups = (
            ("table_list", table, table_list_rows),
            ("table_xinfo", table, connection.execute(f"PRAGMA main.table_xinfo({_quote(table)})").fetchall()),
            ("index_list", table, connection.execute(f"PRAGMA main.index_list({_quote(table)})").fetchall()),
            ("foreign_key_list", table, connection.execute(f"PRAGMA main.foreign_key_list({_quote(table)})").fetchall()),
        )
        for group_name, parent_name, rows in groups:
            group_outputs.append((table, group_name, parent_name, counted(_records(GROUPS[group_name], rows))))
        for index_row in connection.execute(f"PRAGMA main.index_list({_quote(table)})").fetchall():
            index_name = index_row[1]
            rows = connection.execute(f"PRAGMA main.index_xinfo({_quote(index_name)})").fetchall()
            group_outputs.append((table, "index_xinfo", index_name, counted(_records(GROUPS["index_xinfo"], rows))))
    group_outputs.sort(key=lambda item: (
        item[0].encode("utf-8"),
        ("table_list", "table_xinfo", "index_list", "index_xinfo", "foreign_key_list").index(item[1]),
        item[2].encode("utf-8"),
    ))
    group_bundle = counted(
        frame(group.encode("ascii")) + frame(b"main") + frame(parent.encode("utf-8")) + stream
        for _table, group, parent, stream in group_outputs
    )
    payload = counted((schema_stream, group_bundle))
    return {
        "schema_object_count": len(schema_rows),
        "introspection_group_count": len(group_outputs),
        "schema_object_stream": schema_stream,
        "introspection_group_bundle": group_bundle,
        "payload": payload,
        "digest_preimage": digest_preimage("CLEA-SQLITE-SCHEMA-INVENTORY", payload),
        "digest": digest("CLEA-SQLITE-SCHEMA-INVENTORY", payload),
    }


def build_ordinal3_inventory_components(connection: sqlite3.Connection) -> dict:
    """Build independent Ordinal-3 schema, active and metadata inventories."""
    admission = admit_ordinal3_schema(connection)
    source = build_source_inventory(connection)
    if source["pair_count"] != 0:
        raise RuntimeError("Ordinal-3 fresh baseline source inventory must be empty")
    schema = build_ordinal3_schema_inventory(connection)
    active = build_active_inventory(connection, "ORDINAL_3_POST")
    metadata = build_metadata_inventory(connection, "ORDINAL_3_POST")
    ledger = build_ledger_projection(connection)
    if ledger["row_count"] != 3:
        raise RuntimeError("Ordinal-3 ledger must contain exactly three rows")
    if ledger["digest"] != metadata["ledger_projection_digest"]:
        raise RuntimeError("Ordinal-3 ledger projection differs from metadata child digest")
    return {
        "admission": admission, "schema_inventory": schema,
        "source_inventory": source, "active_inventory": active,
        "metadata_inventory": metadata, "ledger_projection": ledger,
        "complete_c1_fingerprint": True,
    }


def admit_ordinal3_scope(connection: sqlite3.Connection, expected: dict) -> dict:
    """Validate all three committed physical ledger rows and excluded evidence.

    expected must be sourced from independently admitted manifests and operation
    records; the oracle never treats database-resident excluded values as authority.
    """
    schema = admit_ordinal3_schema(connection)
    required = {
        "lineage_state_row", "source_disposition_row",
        "source_disposition_history_row", "ledger_rows",
        "installation_metadata_rows",
    }
    if type(expected) is not dict or set(expected) != required:
        raise RuntimeError("Ordinal-3 expected evidence keys are incomplete or unexpected")
    for table, count in (
        ("c1_lineage_state", 1), ("c1_source_disposition", 1),
        ("c1_source_disposition_history", 1), ("c1_source_inventory", 0),
        ("installation_metadata", 9),
    ):
        if connection.execute(
            f"SELECT count(*) FROM main.{_quote(table)}"
        ).fetchone()[0] != count:
            raise RuntimeError("Ordinal-3 control table cardinality mismatch: " + table)
    lineage = connection.execute(
        "SELECT state_id, lineage_id, lineage_contract_version, manifest_format_version, "
        "manifest_digest_sha256, bootstrap_artifact_id, baseline_id, "
        "pre_bootstrap_fingerprint_sha256, post_bootstrap_fingerprint_sha256, status, created_at_utc "
        "FROM main.c1_lineage_state"
    ).fetchone()
    disposition = connection.execute(
        "SELECT state_id, disposition, inventory_digest_sha256, baseline_id, "
        "classified_at_utc, contract_version FROM main.c1_source_disposition"
    ).fetchone()
    history = connection.execute(
        "SELECT transition_id, from_disposition, to_disposition, inventory_digest_sha256, "
        "contract_id, operation_id, occurred_at_utc FROM main.c1_source_disposition_history"
    ).fetchone()
    if tuple(lineage or ()) != tuple(expected["lineage_state_row"]):
        raise RuntimeError("Ordinal-3 lineage identity or excluded evidence mismatch")
    if tuple(disposition or ()) != tuple(expected["source_disposition_row"]):
        raise RuntimeError("Ordinal-3 source disposition identity or timestamp mismatch")
    if tuple(history or ()) != tuple(expected["source_disposition_history_row"]):
        raise RuntimeError("Ordinal-3 disposition history evidence mismatch")
    if lineage[0] != 1 or lineage[9] != "ACTIVE" or disposition[1] != "NO_LEGACY_SOURCE":
        raise RuntimeError("Ordinal-3 lineage/disposition state is not admitted")
    if disposition[3] != lineage[6] or history[1] is not None or history[2] != "NO_LEGACY_SOURCE":
        raise RuntimeError("Ordinal-3 lineage/disposition relationship mismatch")
    if history[3] != disposition[2] or history[4] != disposition[5] or history[6] != disposition[4]:
        raise RuntimeError("Ordinal-3 disposition history does not bind disposition")
    ledger = connection.execute(
        "SELECT lineage_id, ordinal, artifact_id, artifact_sha256, predecessor_ordinal, "
        "predecessor_artifact_id, predecessor_artifact_sha256, pre_fingerprint_sha256, "
        "post_fingerprint_sha256, applied_at_utc, manifest_digest_sha256 "
        "FROM main.c1_migration_ledger ORDER BY ordinal"
    ).fetchall()
    expected_ledger = [tuple(item) for item in expected["ledger_rows"]]
    if len(expected_ledger) != 3 or ledger != expected_ledger:
        raise RuntimeError("Ordinal-3 three-row ledger or excluded operational fields mismatch")
    if [item[1] for item in ledger] != [1, 2, 3]:
        raise RuntimeError("Ordinal-3 ledger ordinals are not contiguous")
    if any(item[0] != lineage[1] for item in ledger):
        raise RuntimeError("Ordinal-3 ledger lineage identity mismatch")
    if ledger[0][4:7] != (None, None, None):
        raise RuntimeError("Ordinal-1 predecessor must be NULL")
    if ledger[1][2] != "c1_0002_core_schema_baseline_v1" or ledger[1][4:7] != (
        1, ledger[0][2], ledger[0][3]
    ):
        raise RuntimeError("Ordinal-2 predecessor chain mismatch")
    if ledger[2][2] != "c1_0003_process_creation_observation_v1" or ledger[2][4:7] != (
        2, ledger[1][2], ledger[1][3]
    ):
        raise RuntimeError("Ordinal-3 predecessor chain mismatch")
    for row_value in ledger:
        for digest_value in (row_value[3], row_value[7], row_value[8], row_value[10]):
            if type(digest_value) is not str or re.fullmatch(r"[0-9a-f]{64}", digest_value) is None:
                raise RuntimeError("Ordinal-3 ledger digest field is not lowercase SHA-256")
    if ledger[1][7] != ledger[0][8] or ledger[2][7] != ledger[1][8]:
        raise RuntimeError("Ordinal-3 ledger pre-fingerprint chain mismatch")
    if ledger[0][10] != lineage[4] or ledger[0][7] != lineage[7] or ledger[0][8] != lineage[8]:
        raise RuntimeError("Ordinal-1 ledger does not bind lineage state")
    if not (lineage[10] == disposition[4] == history[6] == ledger[0][9]):
        raise RuntimeError("Ordinal-1 operation timestamps do not agree")
    metadata = connection.execute(
        "SELECT key, value, updated_at_utc FROM main.installation_metadata ORDER BY key"
    ).fetchall()
    expected_metadata = [tuple(item) for item in expected["installation_metadata_rows"]]
    if metadata != expected_metadata or len(metadata) != 9:
        raise RuntimeError("Ordinal-3 installation metadata rows mismatch")
    if any(item[2] != ledger[1][9] for item in metadata):
        raise RuntimeError("Installation metadata timestamp does not bind Ordinal-2 operation")
    if connection.execute(
        "SELECT singleton, last_sequence FROM main.process_creation_observation_state"
    ).fetchall() != [(1, 0)]:
        raise RuntimeError("Ordinal-3 sequence state must be exactly singleton (1, 0)")
    return {
        "scope": "ORDINAL_3_POST", "ordinal": 3, "lineage_id": lineage[1],
        "ledger_row_count": 3, "source_inventory_row_count": 0,
        "excluded_physical_fields_validated": True,
        "schema": schema, "sequence_state": [1, 0],
    }


def fingerprint_ordinal3_independent(
    connection: sqlite3.Connection, expected: dict
) -> dict:
    """Produce the independent 15-key Ordinal-3 fingerprint from a committed snapshot."""
    if connection.execute("PRAGMA query_only").fetchone()[0] != 1:
        raise RuntimeError("Ordinal-3 oracle requires query_only read-only connection")
    if not connection.in_transaction:
        raise RuntimeError("Ordinal-3 oracle requires an active read transaction")
    admission = admit_ordinal3_scope(connection, expected)
    components = build_ordinal3_inventory_components(connection)
    canonical, fingerprint = build_semantic_envelope(
        scope="ORDINAL_3_POST",
        lineage_id=admission["lineage_id"],
        ordinal=3,
        user_version=3,
        source_disposition="NO_LEGACY_SOURCE",
        schema_digest=components["schema_inventory"]["digest"],
        source_digest=components["source_inventory"]["digest"],
        active_digest=components["active_inventory"]["digest"],
        metadata_digest=components["metadata_inventory"]["digest"],
        ledger_digest=components["ledger_projection"]["digest"],
        active_business_table_count=components["active_inventory"]["pair_count"],
    )
    envelope = json.loads(canonical.decode("utf-8", "strict"))
    if envelope.get("profile_id") != "clea-sqlite-semantic-fingerprint/3":
        raise RuntimeError("Ordinal-3 oracle emitted an incorrect profile id")
    if envelope.get("ledger_projection_sha256") != components["metadata_inventory"]["ledger_projection_digest"].hex():
        raise RuntimeError("Ordinal-3 oracle ledger projection child digest mismatch")
    return {
        "scope": "ORDINAL_3_POST",
        "profile_id": "clea-sqlite-semantic-fingerprint/3",
        "envelope": envelope,
        "canonical_envelope_bytes": canonical,
        "fingerprint_sha256": fingerprint.hex(),
        "components": components,
        "admission": admission,
        "complete_c1_fingerprint": True,
    }
