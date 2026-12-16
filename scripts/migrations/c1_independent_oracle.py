"""Independent read-only SQLite introspection oracle (foundation stage).

No CLEA production module is imported. This stage verifies the SQLite input
boundary and independently emits typed schema/introspection bytes. It is not
the complete C1 fingerprint oracle: source/active/metadata inventories and
the normative 15-key JCS envelope are deliberately not claimed here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sqlite3
import struct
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


def digest(domain: str, payload: bytes) -> bytes:
    if type(domain) is not str or not domain or not domain.isascii():
        raise ValueError("digest domain must be non-empty ASCII")
    if type(payload) is not bytes:
        raise TypeError("digest payload must be bytes")
    preimage = domain.encode("ascii") + b"\x00v1\x00" + u64(len(payload)) + payload
    return hashlib.sha256(preimage).digest()


def _quote(identifier: str) -> str:
    if type(identifier) is not str or "\x00" in identifier:
        raise ValueError("invalid SQLite identifier")
    return '"' + identifier.replace('"', '""') + '"'


def _records(columns: Sequence[str], rows: Sequence[Sequence[object]]) -> list[bytes]:
    encoded = [record(tuple(zip(columns, values, strict=True))) for values in rows]
    return sorted(encoded)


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


def admit_ordinal2_schema(connection: sqlite3.Connection, expected_user_version: int = 1) -> dict:
    """Independently enforce the frozen Ordinal-2 application-object boundary."""
    if expected_user_version not in (1, 2):
        raise ValueError("only physical user_version 1 or 2 is admissible")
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

    if tables != ORDINAL2_TABLES:
        raise RuntimeError("application table inventory mismatch")
    if indexes - {name for name in indexes if name.startswith("sqlite_autoindex_")} != ORDINAL2_INDEXES:
        raise RuntimeError("explicit index inventory mismatch")
    if triggers != ORDINAL2_TRIGGERS:
        raise RuntimeError("trigger inventory mismatch")
    if views:
        raise RuntimeError("views are not admitted")

    for kind, names in (("table", tables), ("index", indexes)):
        if kind == "index":
            for _kind, index_name, parent, _sql in objects:
                if _kind == "index" and index_name.startswith("sqlite_autoindex_") and parent not in ORDINAL2_TABLES:
                    raise RuntimeError("autoindex parent is not an admitted table")

    listed = connection.execute("PRAGMA main.table_list").fetchall()
    app_listed = [item for item in listed if item[0] == "main" and item[1] in ORDINAL2_TABLES]
    if len(app_listed) != len(ORDINAL2_TABLES) or {item[1] for item in app_listed} != ORDINAL2_TABLES:
        raise RuntimeError("table_list does not pair exactly with admitted tables")
    if any(item[2] != "table" or item[5] != 1 for item in app_listed):
        raise RuntimeError("all admitted application tables must be STRICT")
    for item in app_listed:
        columns = connection.execute(
            f"PRAGMA main.table_xinfo({_quote(item[1])})"
        ).fetchall()
        if not columns or len(columns) != item[3]:
            raise RuntimeError("table_xinfo does not match table_list column count")
    for table in ORDINAL2_ACTIVE_TABLES:
        if connection.execute(f"SELECT 1 FROM main.{_quote(table)} LIMIT 1").fetchone() is not None:
            raise RuntimeError("active business table is not empty: " + table)
    return {
        "application_table_count": len(tables),
        "active_business_table_count": len(ORDINAL2_ACTIVE_TABLES),
        "explicit_index_count": len(ORDINAL2_INDEXES),
        "trigger_count": len(triggers),
        "physical_user_version": expected_user_version,
        "admission": "ORDINAL_2_SCHEMA_ACCEPTED",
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
                    "parent_object": parent_name, "hex": stream.hex(),
                    "byte_length": len(stream),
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
                    "parent_object": index_name, "hex": stream.hex(),
                    "byte_length": len(stream),
                })

        group_outputs.sort(key=lambda item: (
            item["parent_table"].encode("utf-8"),
            ("table_list", "table_xinfo", "index_list", "index_xinfo", "foreign_key_list").index(item["group"]),
            item["parent_object"].encode("utf-8"),
        ))
        group_bundle = counted(
            frame(item["parent_table"].encode("utf-8"))
            + frame(item["group"].encode("ascii"))
            + frame(item["parent_object"].encode("utf-8"))
            + frame(bytes.fromhex(item["hex"]))
            for item in group_outputs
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("database", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect_database(args.database), separators=(",", ":"), sort_keys=True))


if __name__ == "__main__":
    main()
