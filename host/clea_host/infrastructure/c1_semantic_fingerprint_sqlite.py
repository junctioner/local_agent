"""SQLite 3.37-compatible C1 semantic fingerprint collector (ordinal-1 scope).

The collector is intentionally fail-closed. It accepts an already-open SQLite
connection, validates the exact ordinal-1 C1 object set and integrity predicates,
then builds the v1 canonical inventory/envelope. It never mutates the database.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import sqlite3
import uuid
from collections.abc import Iterable, Sequence
from typing import Any

import rfc8785

from .c1_semantic_fingerprint import (
    domain_digest,
    frame,
    record,
    row,
    sqlite_value,
    u64be,
)

PROFILE_ID = "clea-sqlite-semantic-fingerprint/2"
ENVELOPE_VERSION = "clea-sqlite-semantic-fingerprint-envelope/1"
LINEAGE_ID = "clea-c1-lineage-v1"
SCOPE_ORDINAL_1_PRE = "ORDINAL_1_PRE"
EXPECTED_EMPTY_BASELINE_FINGERPRINT = "8238ae3fe9a93fdc835775a54f2a10a3246cd07848358a531eed253cbd93e2db"
EXPECTED_EMPTY_SOURCE_INVENTORY_DIGEST = "bb578787d292cc9e7fc6a5f0c6127273e11102997a8b0ec9edd74519bada7cce"

CONTROL_TABLES = (
    "c1_lineage_state",
    "c1_migration_ledger",
    "c1_source_disposition",
    "c1_source_disposition_history",
    "c1_source_inventory",
)
EXPECTED_TABLES = set(CONTROL_TABLES)
EXPECTED_TRIGGERS = {
    "c1_lineage_state_immutable_fields",
    "c1_lineage_state_status_monotonic",
    "c1_lineage_state_no_delete",
    "c1_migration_ledger_no_update",
    "c1_migration_ledger_no_delete",
    "c1_source_inventory_no_update",
    "c1_source_inventory_no_delete",
    "c1_source_disposition_no_update",
    "c1_source_disposition_no_delete",
    "c1_source_disposition_history_no_update",
    "c1_source_disposition_history_no_delete",
}
PROJECTIONS: dict[str, tuple[str, ...]] = {
    "c1_lineage_state": (
        "state_id", "lineage_id", "lineage_contract_version",
        "manifest_format_version", "bootstrap_artifact_id", "baseline_id",
        "status",
    ),
    "c1_migration_ledger": (
        "lineage_id", "ordinal", "artifact_id", "artifact_sha256",
        "predecessor_ordinal", "predecessor_artifact_id",
        "predecessor_artifact_sha256",
    ),
    "c1_source_inventory": (
        "inventory_id", "source_object_name", "source_object_type",
        "source_schema_sql_sha256", "row_count",
        "typed_content_digest_sha256", "inventory_format_version",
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
GROUP_COLUMNS = {
    "table_list": ("schema", "name", "type", "ncol", "wr", "strict"),
    "table_xinfo": ("cid", "name", "type", "notnull", "dflt_value", "pk", "hidden"),
    "index_list": ("seq", "name", "unique", "origin", "partial"),
    "index_xinfo": ("seqno", "cid", "name", "desc", "coll", "key"),
    "foreign_key_list": (
        "id", "seq", "table", "from", "to", "on_update", "on_delete", "match",
    ),
}
GROUP_ORDER = ("table_list", "table_xinfo", "index_list", "index_xinfo", "foreign_key_list")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")


class FingerprintRejected(ValueError):
    """The database does not satisfy the exact v1 ordinal-1 admission contract."""


_ORDINAL1_ADMISSION_SEAL = object()


class Ordinal1Admission(dict):
    """Immutable in-process evidence emitted only by a successful strict Ordinal-1 collector."""

    __slots__ = ("_seal", "fingerprint_sha256")

    def __init__(self, fields: dict[str, str], fingerprint_sha256: str, *, _seal: object):
        if _seal is not _ORDINAL1_ADMISSION_SEAL:
            raise FingerprintRejected("Ordinal-1 admission evidence must come from the strict collector")
        dict.__init__(self, fields)
        object.__setattr__(self, "_seal", _seal)
        object.__setattr__(self, "fingerprint_sha256", fingerprint_sha256)

    def __setattr__(self, name, value):
        raise TypeError("Ordinal-1 admission evidence is immutable")

    def __setitem__(self, key, value):
        raise TypeError("Ordinal-1 admission evidence is immutable")

    def __delitem__(self, key):
        raise TypeError("Ordinal-1 admission evidence is immutable")

    def clear(self):
        raise TypeError("Ordinal-1 admission evidence is immutable")

    def pop(self, key, default=None):
        raise TypeError("Ordinal-1 admission evidence is immutable")

    def popitem(self):
        raise TypeError("Ordinal-1 admission evidence is immutable")

    def setdefault(self, key, default=None):
        raise TypeError("Ordinal-1 admission evidence is immutable")

    def update(self, *args, **kwargs):
        raise TypeError("Ordinal-1 admission evidence is immutable")


def _digest(domain: str, payload: bytes) -> bytes:
    return domain_digest(domain, payload)


def _counted(items: Iterable[bytes]) -> bytes:
    values = tuple(items)
    return u64be(len(values)) + b"".join(frame(item) for item in values)


def _quote(identifier: str) -> str:
    if type(identifier) is not str or "\x00" in identifier:
        raise FingerprintRejected("Invalid SQLite identifier")
    return '"' + identifier.replace('"', '""') + '"'


def _fetch_rows(connection: sqlite3.Connection, sql: str, params: Sequence[Any] = ()) -> list[tuple[Any, ...]]:
    return [tuple(item) for item in connection.execute(sql, params).fetchall()]


def _record_rows(columns: Sequence[str], values: Iterable[Sequence[Any]]) -> list[bytes]:
    result = []
    for values_row in values:
        if len(values_row) != len(columns):
            raise FingerprintRejected("SQLite introspection result width mismatch")
        result.append(record(list(zip(columns, values_row, strict=True))))
    return result


def _table_data_digest(rows: Iterable[bytes]) -> tuple[int, bytes]:
    ordered = sorted(rows)
    row_digests = [_digest("CLEA-SQLITE-ROW", item) for item in ordered]
    return len(ordered), _digest("CLEA-SQLITE-TABLE-DATA", _counted(row_digests))


def _column_inventory_sha256(columns: Iterable[Sequence[Any]]) -> str:
    """Return the v1 raw SHA-256 of COUNTED ordered table_xinfo RECORDs."""
    records = _record_rows(GROUP_COLUMNS["table_xinfo"], columns)
    return hashlib.sha256(_counted(records)).hexdigest()


def _table_columns(connection: sqlite3.Connection, table: str) -> list[tuple[Any, ...]]:
    return _fetch_rows(connection, f"PRAGMA main.table_xinfo({_quote(table)})")


def _table_rows(connection: sqlite3.Connection, table: str) -> list[tuple[Any, ...]]:
    return _fetch_rows(connection, f"SELECT * FROM main.{_quote(table)}")


def _validate_utc_timestamp(value: Any) -> None:
    if type(value) is not str or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z", value
    ):
        raise FingerprintRejected("Operation timestamp is not canonical UTC millisecond form")


def _validate_uuid4(value: Any) -> None:
    if type(value) is not str:
        raise FingerprintRejected("UUID field is not TEXT")
    try:
        parsed = uuid.UUID(value)
    except (ValueError, AttributeError) as exc:
        raise FingerprintRejected("Invalid operation UUID") from exc
    if parsed.version != 4 or str(parsed) != value:
        raise FingerprintRejected("UUID is not canonical lowercase UUIDv4")


def _validate_operational_exclusions(
    connection: sqlite3.Connection,
    expected: dict[str, str] | None,
    *,
    allow_committed_ordinal2: bool = False,
    allow_committed_ordinal3: bool = False,
) -> None:
    """Validate every excluded physical field; caller supplies trusted operation values."""
    if expected is None:
        raise FingerprintRejected("Expected operation/Manifest predicates are required")
    required = {
        "manifest_digest_sha256", "pre_fingerprint_sha256",
        "post_fingerprint_sha256", "operation_timestamp_utc",
        "inventory_digest_sha256", "transition_id", "operation_id",
    }
    if set(expected) != required:
        raise FingerprintRejected("Operational predicate key set mismatch")
    for key in ("manifest_digest_sha256", "pre_fingerprint_sha256", "post_fingerprint_sha256", "inventory_digest_sha256"):
        if type(expected[key]) is not str or HEX64.fullmatch(expected[key]) is None:
            raise FingerprintRejected(f"Invalid expected digest: {key}")
    _validate_uuid4(expected["transition_id"])
    _validate_uuid4(expected["operation_id"])
    timestamp = expected["operation_timestamp_utc"]
    _validate_utc_timestamp(timestamp)
    try:
        dt.datetime.fromisoformat(timestamp[:-1] + "+00:00")
    except ValueError as exc:
        raise FingerprintRejected("Operation timestamp is not a valid UTC date-time") from exc
    if expected["pre_fingerprint_sha256"] != EXPECTED_EMPTY_BASELINE_FINGERPRINT:
        raise FingerprintRejected("Ordinal-1 pre-fingerprint does not match the frozen empty baseline")
    if expected["inventory_digest_sha256"] != EXPECTED_EMPTY_SOURCE_INVENTORY_DIGEST:
        raise FingerprintRejected("Empty source inventory digest does not match the frozen contract")

    lineage = _fetch_rows(
        connection,
        "SELECT state_id, lineage_id, lineage_contract_version, manifest_format_version, "
        "bootstrap_artifact_id, baseline_id, status, manifest_digest_sha256, "
        "pre_bootstrap_fingerprint_sha256, post_bootstrap_fingerprint_sha256, created_at_utc "
        "FROM c1_lineage_state",
    )
    if len(lineage) != 1 or lineage[0] != (
        1, LINEAGE_ID, "clea-migration-lineage/1", "clea-migration-manifest-jcs/1",
        "c1_0001_lineage_bootstrap_v1", "c1-fresh-empty-sqlite-utf8-v1", "ACTIVE",
        expected["manifest_digest_sha256"], expected["pre_fingerprint_sha256"],
        expected["post_fingerprint_sha256"], timestamp,
    ):
        raise FingerprintRejected("Lineage identity or excluded fields do not match operation evidence")

    ledger = _fetch_rows(
        connection,
        "SELECT lineage_id, ordinal, artifact_id, artifact_sha256, predecessor_ordinal, "
        "predecessor_artifact_id, predecessor_artifact_sha256, pre_fingerprint_sha256, "
        "post_fingerprint_sha256, applied_at_utc, manifest_digest_sha256 "
        "FROM c1_migration_ledger",
    )
    expected_ledger_count = 3 if allow_committed_ordinal3 else (2 if allow_committed_ordinal2 else 1)
    if len(ledger) != expected_ledger_count or ledger[0] != (
        LINEAGE_ID, 1, "c1_0001_lineage_bootstrap_v1",
        "1f63b94d5b428db4be67bb06140c5f0495f06bc72e124c05d93a96d211f43e0f",
        None, None, None, expected["pre_fingerprint_sha256"],
        expected["post_fingerprint_sha256"], timestamp,
        expected["manifest_digest_sha256"],
    ):
        raise FingerprintRejected("Ledger identity or excluded fields do not match operation evidence")

    inventory = _fetch_rows(connection, "SELECT inventory_digest_sha256 FROM c1_source_inventory")
    if inventory:
        raise FingerprintRejected("Fresh-empty ordinal-1 scope must have no source inventory rows")
    disposition = _fetch_rows(
        connection,
        "SELECT state_id, disposition, inventory_digest_sha256, baseline_id, "
        "classified_at_utc, contract_version FROM c1_source_disposition",
    )
    if len(disposition) != 1 or disposition[0] != (
        1, "NO_LEGACY_SOURCE", expected["inventory_digest_sha256"],
        "c1-fresh-empty-sqlite-utf8-v1", timestamp, "clea-source-disposition/1",
    ):
        raise FingerprintRejected("Disposition identity/digest/timestamp mismatch")
    history = _fetch_rows(
        connection,
        "SELECT transition_id, from_disposition, to_disposition, inventory_digest_sha256, "
        "contract_id, operation_id, occurred_at_utc FROM c1_source_disposition_history",
    )
    if len(history) != 1:
        raise FingerprintRejected("Expected exactly one source disposition history row")
    _validate_uuid4(history[0][0])
    _validate_uuid4(history[0][5])
    if history[0] != (
        expected["transition_id"], None, "NO_LEGACY_SOURCE",
        expected["inventory_digest_sha256"], "clea-source-disposition/1",
        expected["operation_id"], timestamp,
    ):
        raise FingerprintRejected("Disposition history identity/digest/timestamp mismatch")



ORDINAL_2_PENDING_PROJECTION_FIELDS = PROJECTIONS["c1_migration_ledger"]
ORDINAL_2_ARTIFACT_ID = "c1_0002_core_schema_baseline_v1"
ORDINAL_2_ARTIFACT_SHA256 = "26c09f7377a4a45c214ccc9a16af6e865e24b87149adcf35c12af47b3c17fd8a"
ORDINAL_1_ARTIFACT_ID = "c1_0001_lineage_bootstrap_v1"
ORDINAL_1_ARTIFACT_SHA256 = "1f63b94d5b428db4be67bb06140c5f0495f06bc72e124c05d93a96d211f43e0f"


def build_ordinal2_pending_ledger_projection(
    connection: sqlite3.Connection,
    *,
    pending_ledger_projection: dict[str, Any],
    expected_final_user_version: int,
) -> dict[str, Any]:
    """Build the explicit two-row stable ledger stream for Phase A.

    The pending ordinal-2 row is caller-supplied candidate data, never represented
    as a row read from SQLite. Only its seven stable projection fields are accepted.
    The physical connection must still be at the ordinal-1 pre-state.
    """
    if not isinstance(connection, sqlite3.Connection):
        raise TypeError("connection must be sqlite3.Connection")
    if expected_final_user_version != 2:
        raise FingerprintRejected("ORDINAL_2_POST requires declared final user_version=2")
    if connection.execute("PRAGMA user_version").fetchone()[0] != 1:
        raise FingerprintRejected("Phase A candidate must be built from physical user_version=1")
    if connection.execute("PRAGMA query_only").fetchone()[0] != 0:
        # The collector can read a query-only transaction too; this check is not
        # a security boundary and is intentionally not used to infer write access.
        pass
    required = set(ORDINAL_2_PENDING_PROJECTION_FIELDS)
    if type(pending_ledger_projection) is not dict or set(pending_ledger_projection) != required:
        raise FingerprintRejected("Pending ordinal-2 ledger projection key set mismatch")
    expected = {
        "lineage_id": LINEAGE_ID,
        "ordinal": 2,
        "artifact_id": ORDINAL_2_ARTIFACT_ID,
        "artifact_sha256": ORDINAL_2_ARTIFACT_SHA256,
        "predecessor_ordinal": 1,
        "predecessor_artifact_id": ORDINAL_1_ARTIFACT_ID,
        "predecessor_artifact_sha256": ORDINAL_1_ARTIFACT_SHA256,
    }
    if pending_ledger_projection != expected:
        raise FingerprintRejected("Pending ordinal-2 ledger identity/chain mismatch")
    actual = _fetch_rows(
        connection,
        "SELECT lineage_id, ordinal, artifact_id, artifact_sha256, predecessor_ordinal, "
        "predecessor_artifact_id, predecessor_artifact_sha256 "
        "FROM c1_migration_ledger ORDER BY ordinal",
    )
    ordinal1 = (
        LINEAGE_ID, 1, ORDINAL_1_ARTIFACT_ID, ORDINAL_1_ARTIFACT_SHA256,
        None, None, None,
    )
    if actual != [ordinal1]:
        raise FingerprintRejected("Phase A requires exactly the admitted ordinal-1 ledger projection")
    return {
        "ledger_rows": [list(ordinal1), [pending_ledger_projection[name] for name in ORDINAL_2_PENDING_PROJECTION_FIELDS]],
        "pending_ledger_projection": dict(pending_ledger_projection),
        "expected_final_user_version": "2",
        "physical_user_version": "1",
    }



ORDINAL_2_METADATA_TABLES = (
    "c1_lineage_state",
    "c1_migration_ledger",
    "c1_source_disposition",
    "c1_source_disposition_history",
    "c1_source_inventory",
    "installation_metadata",
)


ORDINAL2_INSTALLATION_METADATA_KEYS = {
    "installation_id",
    "database_created_at_utc",
    "last_event_sequence",
    "last_event_hash",
    "genesis_version",
    "canonicalization_version",
    "hash_algorithm_version",
    "audit_hash_profile_range:0000000000000000001",
    "schema_format_version",
}
ORDINAL2_METADATA_RUNTIME_INSTALLATION_ID = "$CLEA_RUNTIME_INSTALLATION_ID_V2$"
ORDINAL2_METADATA_RUNTIME_DATABASE_CREATED_AT = "$CLEA_RUNTIME_DATABASE_CREATED_AT_UTC_V2$"
ORDINAL2_METADATA_RUNTIME_UPDATED_AT = "$CLEA_RUNTIME_UPDATED_AT_UTC_V2$"


def _normalized_ordinal2_installation_metadata_rows(
    connection: sqlite3.Connection,
    *,
    expected_installation_id: str,
    expected_database_created_at_utc: str,
) -> list[tuple[str, str, str]]:
    """Validate runtime-generated values, then normalize them for stable v2 hashing."""
    _validate_uuid4(expected_installation_id)
    _validate_utc_timestamp(expected_database_created_at_utc)
    rows = _fetch_rows(
        connection,
        "SELECT key, value, updated_at_utc FROM main.installation_metadata ORDER BY key",
    )
    if len(rows) != 9 or {row[0] for row in rows} != ORDINAL2_INSTALLATION_METADATA_KEYS:
        raise FingerprintRejected("ORDINAL_2_POST requires the exact nine installation metadata keys")
    metadata = {key: (value, updated_at) for key, value, updated_at in rows}
    if metadata["installation_id"] != (expected_installation_id, expected_database_created_at_utc):
        raise FingerprintRejected("installation_id differs from admitted ordinal-2 operation values")
    if metadata["database_created_at_utc"] != (
        expected_database_created_at_utc, expected_database_created_at_utc
    ):
        raise FingerprintRejected("database_created_at_utc differs from admitted ordinal-2 operation timestamp")
    if any(updated_at != expected_database_created_at_utc for _key, _value, updated_at in rows):
        raise FingerprintRejected("installation_metadata updated_at_utc values are inconsistent")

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
        "schema_format_version": f"c1/{LINEAGE_ID}/2",
    }
    for key, expected_value in fixed_values.items():
        if metadata[key][0] != expected_value:
            raise FingerprintRejected(f"installation_metadata fixed seed value mismatch: {key}")

    normalized = []
    for key, value, _updated_at in rows:
        if key == "installation_id":
            value = ORDINAL2_METADATA_RUNTIME_INSTALLATION_ID
        elif key == "database_created_at_utc":
            value = ORDINAL2_METADATA_RUNTIME_DATABASE_CREATED_AT
        normalized.append((key, value, ORDINAL2_METADATA_RUNTIME_UPDATED_AT))
    return normalized


def ordinal2_candidate_metadata_inventory(
    connection: sqlite3.Connection,
    *,
    pending_ledger_projection: dict[str, Any],
    expected_final_user_version: int,
    expected_installation_id: str,
    expected_database_created_at_utc: str,
) -> dict[str, Any]:
    """Compute the six-table ORDINAL_2_POST metadata candidate for Phase A.

    The ordinal-2 ledger row is supplied explicitly and is never fetched from
    SQLite. Runtime-generated installation metadata is validated against the
    operation context and normalized to fixed profile-v2 sentinels before hashing.
    """
    candidate = build_ordinal2_pending_ledger_projection(
        connection,
        pending_ledger_projection=pending_ledger_projection,
        expected_final_user_version=expected_final_user_version,
    )
    if connection.execute(
        "SELECT count(*) FROM main.installation_metadata"
    ).fetchone()[0] != 9:
        raise FingerprintRejected("ORDINAL_2_POST requires exactly nine installation metadata rows")

    pairs: list[tuple[bytes, bytes]] = []
    component_digests: dict[str, str] = {}
    row_counts: dict[str, str] = {}
    for table_name in ORDINAL_2_METADATA_TABLES:
        if table_name == "c1_migration_ledger":
            projected_rows = candidate["ledger_rows"]
        else:
            projected_names = (
                ("key", "value", "updated_at_utc")
                if table_name == "installation_metadata"
                else PROJECTIONS[table_name]
            )
            physical_names = tuple(item[1] for item in _table_columns(connection, table_name))
            if any(name not in physical_names for name in projected_names):
                raise FingerprintRejected(f"Projection columns missing from {table_name}")
            if table_name == "installation_metadata":
                projected_rows = _normalized_ordinal2_installation_metadata_rows(
                    connection,
                    expected_installation_id=expected_installation_id,
                    expected_database_created_at_utc=expected_database_created_at_utc,
                )
            else:
                projected_rows = _fetch_rows(
                    connection,
                    "SELECT " + ", ".join(_quote(name) for name in projected_names)
                    + " FROM main." + _quote(table_name),
                )
        encoded_rows = [row(values) for values in projected_rows]
        row_count, table_digest = _table_data_digest(encoded_rows)
        name_bytes = table_name.encode("utf-8")
        pairs.append((name_bytes, frame(name_bytes) + u64be(row_count) + table_digest))
        component_digests[table_name] = table_digest.hex()
        row_counts[table_name] = str(row_count)

    pairs.sort(key=lambda item: item[0])
    metadata_digest = _digest(
        "CLEA-SQLITE-METADATA-INVENTORY",
        _counted(item[1] for item in pairs),
    )
    return {
        "metadata_inventory_sha256": metadata_digest.hex(),
        "ledger_projection_sha256": component_digests["c1_migration_ledger"],
        "component_table_digests": component_digests,
        "row_counts": row_counts,
        "metadata_tables": list(ORDINAL_2_METADATA_TABLES),
        "candidate_ledger_rows": candidate["ledger_rows"],
        "expected_final_user_version": candidate["expected_final_user_version"],
        "physical_user_version": candidate["physical_user_version"],
    }



def ordinal2_committed_metadata_inventory(
    connection: sqlite3.Connection,
    *,
    expected_installation_id: str,
    expected_database_created_at_utc: str,
) -> dict[str, Any]:
    """Rebuild the six-table metadata inventory exclusively from committed rows."""
    if connection.execute("PRAGMA user_version").fetchone()[0] != 2:
        raise FingerprintRejected("Committed metadata inventory requires physical user_version=2")
    if connection.execute("SELECT count(*) FROM main.installation_metadata").fetchone()[0] != 9:
        raise FingerprintRejected("ORDINAL_2_POST requires exactly nine installation metadata rows")
    ledger_rows = _fetch_rows(
        connection,
        "SELECT lineage_id, ordinal, artifact_id, artifact_sha256, predecessor_ordinal, "
        "predecessor_artifact_id, predecessor_artifact_sha256 "
        "FROM main.c1_migration_ledger ORDER BY ordinal",
    )
    if len(ledger_rows) != 2:
        raise FingerprintRejected("Committed ledger projection must contain exactly two rows")
    pairs: list[tuple[bytes, bytes]] = []
    component_digests: dict[str, str] = {}
    row_counts: dict[str, str] = {}
    for table_name in ORDINAL_2_METADATA_TABLES:
        projected_names = (
            ("key", "value", "updated_at_utc")
            if table_name == "installation_metadata"
            else PROJECTIONS[table_name]
        )
        physical_names = tuple(item[1] for item in _table_columns(connection, table_name))
        if any(name not in physical_names for name in projected_names):
            raise FingerprintRejected(f"Projection columns missing from {table_name}")
        if table_name == "c1_migration_ledger":
            projected_rows = ledger_rows
        elif table_name == "installation_metadata":
            projected_rows = _normalized_ordinal2_installation_metadata_rows(
                connection,
                expected_installation_id=expected_installation_id,
                expected_database_created_at_utc=expected_database_created_at_utc,
            )
        else:
            projected_rows = _fetch_rows(
                connection,
                "SELECT " + ", ".join(_quote(name) for name in projected_names)
                + " FROM main." + _quote(table_name),
            )
        encoded_rows = [row(values) for values in projected_rows]
        row_count, table_digest = _table_data_digest(encoded_rows)
        name_bytes = table_name.encode("utf-8")
        pairs.append((name_bytes, frame(name_bytes) + u64be(row_count) + table_digest))
        component_digests[table_name] = table_digest.hex()
        row_counts[table_name] = str(row_count)
    pairs.sort(key=lambda item: item[0])
    metadata_digest = _digest(
        "CLEA-SQLITE-METADATA-INVENTORY", _counted(item[1] for item in pairs)
    )
    return {
        "metadata_inventory_sha256": metadata_digest.hex(),
        "ledger_projection_sha256": component_digests["c1_migration_ledger"],
        "component_table_digests": component_digests,
        "row_counts": row_counts,
        "metadata_tables": list(ORDINAL_2_METADATA_TABLES),
        "candidate_ledger_rows": [
            [*ledger_rows[0]], [*ledger_rows[1]]
        ],
        "expected_final_user_version": "2",
        "physical_user_version": "2",
    }


def fingerprint_ordinal2_post_committed(
    connection: sqlite3.Connection,
    *,
    phase_a_candidate: dict[str, Any],
    ordinal1_operational_fields: dict[str, str],
    ordinal2_operational_fields: dict[str, str],
    admitted_ordinal1_manifest_digest_sha256: str,
    admitted_ordinal1_operation_timestamp_utc: str,
    admitted_final_manifest_digest_sha256: str,
    admitted_operation_timestamp_utc: str,
    admitted_installation_id: str,
    admitted_database_created_at_utc: str,
) -> dict[str, Any]:
    """Independently reproduce ORDINAL_2_POST from a fresh committed read-only DB.

    admitted_final_manifest_digest_sha256 must come from the separately validated
    final ordinal-2 Manifest, not from the ledger row or operational-fields map.
    admitted_operation_timestamp_utc must come from the single ordinal-2 operation
    context, not from the ledger row or operational-fields map. The ordinal-1
    Manifest digest and operation timestamp are likewise separately admitted from
    the successful ordinal-1 runner result.
    """
    if not isinstance(connection, sqlite3.Connection):
        raise TypeError("connection must be sqlite3.Connection")
    if connection.execute("PRAGMA query_only").fetchone()[0] != 1:
        raise FingerprintRejected("Phase B requires a fresh query_only read-only connection")
    if connection.execute("PRAGMA user_version").fetchone()[0] != 2:
        raise FingerprintRejected("Phase B requires physical user_version=2")
    if connection.execute("PRAGMA encoding").fetchone()[0] != "UTF-8":
        raise FingerprintRejected("Database encoding must be exact UTF-8")
    if connection.execute("PRAGMA application_id").fetchone()[0] != 0:
        raise FingerprintRejected("ORDINAL_2_POST requires application_id=0")
    if connection.execute("PRAGMA foreign_key_check").fetchall():
        raise FingerprintRejected("ORDINAL_2_POST foreign_key_check failed")
    if connection.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
        raise FingerprintRejected("ORDINAL_2_POST quick_check failed")
    if type(phase_a_candidate) is not dict or not {
        "canonical_envelope_bytes", "fingerprint_sha256", "envelope",
    }.issubset(phase_a_candidate):
        raise FingerprintRejected("Phase B requires the complete Phase-A candidate")
    for value, label in (
        (admitted_ordinal1_manifest_digest_sha256, "ordinal-1 Manifest"),
        (admitted_final_manifest_digest_sha256, "ordinal-2 Manifest"),
    ):
        if type(value) is not str or HEX64.fullmatch(value) is None:
            raise FingerprintRejected(f"Invalid separately admitted {label} digest")
    if (
        type(ordinal1_operational_fields) is not Ordinal1Admission
        or ordinal1_operational_fields._seal is not _ORDINAL1_ADMISSION_SEAL
        or ordinal1_operational_fields.fingerprint_sha256
        != ordinal1_operational_fields.get("post_fingerprint_sha256")
    ):
        raise FingerprintRejected("Ordinal-1 evidence was not emitted by a successful strict postflight collector")
    _validate_utc_timestamp(admitted_ordinal1_operation_timestamp_utc)
    _validate_utc_timestamp(admitted_operation_timestamp_utc)
    if ordinal1_operational_fields.get("manifest_digest_sha256") != admitted_ordinal1_manifest_digest_sha256:
        raise FingerprintRejected("Ordinal-1 evidence does not match the separately admitted Manifest digest")
    if ordinal1_operational_fields.get("operation_timestamp_utc") != admitted_ordinal1_operation_timestamp_utc:
        raise FingerprintRejected("Ordinal-1 evidence does not match the separately admitted operation timestamp")
    ordinal2_required = {
        "pre_fingerprint_sha256", "post_fingerprint_sha256",
        "manifest_digest_sha256", "operation_timestamp_utc",
    }
    if type(ordinal2_operational_fields) is not dict or set(ordinal2_operational_fields) != ordinal2_required:
        raise FingerprintRejected("Ordinal-2 operational evidence key set mismatch")
    for key in ("pre_fingerprint_sha256", "post_fingerprint_sha256", "manifest_digest_sha256"):
        value = ordinal2_operational_fields[key]
        if type(value) is not str or HEX64.fullmatch(value) is None:
            raise FingerprintRejected(f"Invalid ordinal-2 operational digest: {key}")
    if ordinal2_operational_fields["manifest_digest_sha256"] != admitted_final_manifest_digest_sha256:
        raise FingerprintRejected("Ordinal-2 ledger evidence does not match the separately admitted final Manifest digest")
    if ordinal2_operational_fields["operation_timestamp_utc"] != admitted_operation_timestamp_utc:
        raise FingerprintRejected("Ordinal-2 timestamp differs from the separately admitted operation timestamp")
    _validate_utc_timestamp(ordinal2_operational_fields["operation_timestamp_utc"])
    try:
        dt.datetime.fromisoformat(ordinal2_operational_fields["operation_timestamp_utc"][:-1] + "+00:00")
    except ValueError as exc:
        raise FingerprintRejected("Ordinal-2 operation timestamp is not a valid UTC date-time") from exc

    ledger = _fetch_rows(
        connection,
        "SELECT lineage_id, ordinal, artifact_id, artifact_sha256, predecessor_ordinal, "
        "predecessor_artifact_id, predecessor_artifact_sha256, pre_fingerprint_sha256, "
        "post_fingerprint_sha256, applied_at_utc, manifest_digest_sha256 "
        "FROM main.c1_migration_ledger ORDER BY ordinal",
    )
    if len(ledger) != 2:
        raise FingerprintRejected("Phase B requires exactly two physical ledger rows")
    ordinal2_expected = (
        LINEAGE_ID, 2, ORDINAL_2_ARTIFACT_ID, ORDINAL_2_ARTIFACT_SHA256,
        1, ORDINAL_1_ARTIFACT_ID, ORDINAL_1_ARTIFACT_SHA256,
        ordinal2_operational_fields["pre_fingerprint_sha256"],
        ordinal2_operational_fields["post_fingerprint_sha256"],
        ordinal2_operational_fields["operation_timestamp_utc"],
        ordinal2_operational_fields["manifest_digest_sha256"],
    )
    if ledger[1] != ordinal2_expected:
        raise FingerprintRejected("Ordinal-2 ledger identity or excluded operational fields mismatch")
    if ordinal2_operational_fields["post_fingerprint_sha256"] != phase_a_candidate["fingerprint_sha256"]:
        raise FingerprintRejected("Ordinal-2 ledger post-fingerprint differs from Phase-A candidate")
    if ordinal1_operational_fields.get("post_fingerprint_sha256") != ordinal2_operational_fields["pre_fingerprint_sha256"]:
        raise FingerprintRejected("Ordinal-2 pre-fingerprint does not bind admitted ORDINAL_1_PRE evidence")

    _validate_operational_exclusions(
        connection, ordinal1_operational_fields, allow_committed_ordinal2=True
    )
    metadata = ordinal2_committed_metadata_inventory(
        connection,
        expected_installation_id=admitted_installation_id,
        expected_database_created_at_utc=admitted_database_created_at_utc,
    )
    schema_active = ordinal2_candidate_schema_and_active_inventory(
        connection, expected_physical_user_version=2
    )
    source_rows = _fetch_rows(
        connection,
        "SELECT inventory_id, source_object_name, source_object_type, "
        "source_schema_sql_sha256, row_count, typed_content_digest_sha256, "
        "inventory_format_version, inventory_digest_sha256 FROM main.c1_source_inventory",
    )
    if source_rows:
        raise FingerprintRejected("Fresh-empty ORDINAL_2_POST requires empty source inventory")
    source_digest = _digest("CLEA-SQLITE-SOURCE-INVENTORY", _counted([]))
    disposition_rows = _fetch_rows(
        connection,
        "SELECT disposition, inventory_digest_sha256, baseline_id, contract_version "
        "FROM main.c1_source_disposition",
    )
    if disposition_rows != [(
        "NO_LEGACY_SOURCE", EXPECTED_EMPTY_SOURCE_INVENTORY_DIGEST,
        "c1-fresh-empty-sqlite-utf8-v1", "clea-source-disposition/1",
    )]:
        raise FingerprintRejected("ORDINAL_2_POST source disposition is not the admitted empty baseline")

    envelope = {
        "active_inventory_sha256": schema_active["active_inventory_sha256"],
        "database_encoding": "UTF-8",
        "envelope_version": ENVELOPE_VERSION,
        "integrity_results": {"foreign_key_check": "PASS", "quick_check": "ok"},
        "ledger_projection_sha256": metadata["ledger_projection_sha256"],
        "lineage_id": LINEAGE_ID,
        "metadata_inventory_sha256": metadata["metadata_inventory_sha256"],
        "ordinal_decimal": "2",
        "profile_id": PROFILE_ID,
        "schema_inventory_sha256": schema_active["schema_inventory_sha256"],
        "scope": SCOPE_ORDINAL_2_POST,
        "source_disposition": "NO_LEGACY_SOURCE",
        "source_inventory_sha256": source_digest.hex(),
        "user_version_decimal": "2",
        "active_business_table_count_decimal": str(len(ORDINAL_2_ACTIVE_TABLES)),
    }
    canonical = rfc8785.dumps(envelope)
    if canonical != phase_a_candidate["canonical_envelope_bytes"]:
        raise FingerprintRejected("Phase-B canonical envelope bytes differ from Phase A")
    fingerprint = _digest("CLEA-SQLITE-SEMANTIC-FINGERPRINT", canonical)
    if fingerprint.hex() != phase_a_candidate["fingerprint_sha256"]:
        raise FingerprintRejected("Phase-B semantic fingerprint differs from Phase A")
    if metadata["ledger_projection_sha256"] != metadata["component_table_digests"]["c1_migration_ledger"]:
        raise FingerprintRejected("Phase-B ledger projection digest mismatch")
    return {
        "envelope": envelope,
        "canonical_envelope_bytes": canonical,
        "fingerprint_sha256": fingerprint.hex(),
        "metadata_inventory": metadata,
        "schema_and_active_inventory": schema_active,
        "component_digests": {
            "active_inventory_sha256": schema_active["active_inventory_sha256"],
            "ledger_projection_sha256": metadata["ledger_projection_sha256"],
            "metadata_inventory_sha256": metadata["metadata_inventory_sha256"],
            "schema_inventory_sha256": schema_active["schema_inventory_sha256"],
            "source_inventory_sha256": source_digest.hex(),
        },
        "physical_user_version": "2",
        "acceptance": "PHASE_B_REPRODUCED",
    }


ORDINAL_2_ACTIVE_TABLES = (
    "tasks", "task_revisions", "task_conflicts", "authorization_requests",
    "risk_notice_snapshots", "confirmation_views", "capability_tokens",
    "execution_attempts", "idempotency_keys", "audit_transactions",
    "audit_events", "results", "evidence", "task_state_projection",
    "authorization_state_projection", "attempt_state_projection",
    "result_state_projection", "evidence_state_projection",
    "recovery_sessions", "recovery_observations",
)
ORDINAL_2_APPLICATION_TABLES = set(CONTROL_TABLES) | {
    "installation_metadata", *ORDINAL_2_ACTIVE_TABLES,
}
ORDINAL_2_EXPLICIT_INDEXES = {
    "idx_task_revisions_task_revision_desc",
    "idx_authorization_requests_task_created",
    "idx_capability_tokens_state_expiry",
    "idx_execution_attempts_task_no",
    "idx_execution_attempts_authorization",
    "idx_idempotency_keys_task_created",
    "idx_audit_events_task_sequence",
    "idx_audit_events_auth_sequence",
    "idx_audit_events_attempt_sequence",
    "idx_audit_events_type_sequence",
    "idx_results_task_recorded",
    "idx_evidence_attempt_recorded",
    "idx_recovery_observations_session_recorded",
}
ORDINAL_2_TRIGGERS = {
    "tasks_identity_immutable", "tasks_no_delete",
    "task_revisions_no_update", "task_revisions_no_delete",
    "task_conflicts_no_update", "task_conflicts_no_delete",
    "authorization_requests_no_update", "authorization_requests_no_delete",
    "risk_notice_snapshots_no_update", "risk_notice_snapshots_no_delete",
    "confirmation_views_no_update", "confirmation_views_no_delete",
    "capability_tokens_identity_immutable", "capability_tokens_transition_guard",
    "capability_tokens_no_delete", "execution_attempts_no_update",
    "execution_attempts_no_delete", "idempotency_keys_no_update",
    "idempotency_keys_no_delete", "audit_events_no_update",
    "audit_events_no_delete", "audit_transactions_no_update",
    "audit_transactions_no_delete", "results_no_update", "results_no_delete",
    "evidence_no_update", "evidence_no_delete",
    "recovery_observations_no_update", "recovery_observations_no_delete",
    "recovery_sessions_identity_immutable", "recovery_sessions_no_delete",
    "installation_metadata_key_immutable", "installation_metadata_no_delete",
    "installation_metadata_hash_profile_no_update",
}


def ordinal2_candidate_schema_and_active_inventory(
    connection: sqlite3.Connection,
    *,
    expected_physical_user_version: int = 1,
) -> dict[str, Any]:
    """Collect live Ordinal-3 schema and active-table inventories.

    Phase A runs after S001-S008 and before S009, while physical user_version
    remains 2. Phase B runs after commit with physical user_version=3.
    All 21 active business tables must remain empty for this baseline profile.
    """
    if not isinstance(connection, sqlite3.Connection):
        raise TypeError("connection must be sqlite3.Connection")
    if expected_physical_user_version not in {1, 2}:
        raise FingerprintRejected("ORDINAL_3_POST accepts only physical user_version 2 or 3")
    if connection.execute("PRAGMA user_version").fetchone()[0] != expected_physical_user_version:
        raise FingerprintRejected("Schema inventory physical user_version mismatch")
    if connection.execute("PRAGMA encoding").fetchone()[0] != "UTF-8":
        raise FingerprintRejected("Database encoding must be exact UTF-8")
    if connection.execute("PRAGMA application_id").fetchone()[0] != 0:
        raise FingerprintRejected("ORDINAL_2_POST requires application_id=0")
    if connection.execute("PRAGMA foreign_key_check").fetchall():
        raise FingerprintRejected("ORDINAL_2_POST foreign_key_check failed")
    if connection.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
        raise FingerprintRejected("ORDINAL_2_POST quick_check failed")
    if _fetch_rows(connection, "SELECT type, name, tbl_name, sql FROM temp.sqlite_schema"):
        raise FingerprintRejected("Temporary schema objects are not admitted")

    schema_rows = _fetch_rows(
        connection,
        "SELECT type, name, tbl_name, sql FROM main.sqlite_schema "
        "ORDER BY CAST(type AS BLOB), CAST(name AS BLOB), CAST(tbl_name AS BLOB)",
    )
    for object_type, name, tbl_name, sql in schema_rows:
        if type(name) is not str or type(tbl_name) is not str:
            raise FingerprintRejected("Non-text schema object identity")
        if object_type not in {"table", "index", "trigger", "view"}:
            raise FingerprintRejected("Unexpected schema object type")
        if name.startswith("sqlite_") and not name.startswith("sqlite_autoindex_"):
            raise FingerprintRejected("Unexpected SQLite internal schema object")
        if object_type != "index" and sql is None:
            raise FingerprintRejected("Unexpected NULL SQL for non-index schema object")
        if object_type == "index" and sql is None and not name.startswith("sqlite_autoindex_"):
            raise FingerprintRejected("Unexpected NULL SQL for explicit index")

    tables = {name for typ, name, _tbl, _sql in schema_rows if typ == "table"}
    triggers = {name for typ, name, _tbl, _sql in schema_rows if typ == "trigger"}
    explicit_indexes = {
        name for typ, name, _tbl, _sql in schema_rows
        if typ == "index" and not name.startswith("sqlite_autoindex_")
    }
    if tables != ORDINAL_2_APPLICATION_TABLES:
        raise FingerprintRejected("ORDINAL_2_POST application table inventory mismatch")
    if triggers != EXPECTED_TRIGGERS | ORDINAL_2_TRIGGERS:
        raise FingerprintRejected("ORDINAL_2_POST trigger inventory mismatch")
    if explicit_indexes != ORDINAL_2_EXPLICIT_INDEXES:
        raise FingerprintRejected("ORDINAL_2_POST explicit index inventory mismatch")
    if any(typ == "view" for typ, *_ in schema_rows):
        raise FingerprintRejected("Views are not admitted in ORDINAL_2_POST")
    autoindexes = [
        (name, tbl_name) for typ, name, tbl_name, _sql in schema_rows
        if typ == "index" and name.startswith("sqlite_autoindex_")
    ]
    if any(tbl_name not in ORDINAL_2_APPLICATION_TABLES for _name, tbl_name in autoindexes):
        raise FingerprintRejected("Autoindex is attached to an unknown application table")

    table_list_all = _fetch_rows(connection, "PRAGMA main.table_list")
    table_list = []
    for item in table_list_all:
        schema_name, object_name = item[0], item[1]
        if schema_name == "main" and object_name == "sqlite_schema":
            continue
        if schema_name == "temp" and object_name in {"sqlite_schema", "sqlite_temp_schema"}:
            continue
        if schema_name != "main" or object_name not in ORDINAL_2_APPLICATION_TABLES:
            raise FingerprintRejected("Unexpected table_list application object")
        table_list.append(item)
    if len(table_list) != len(ORDINAL_2_APPLICATION_TABLES):
        raise FingerprintRejected("table_list does not pair exactly with application tables")
    table_list_by_name = {r[1]: r for r in table_list}
    if set(table_list_by_name) != ORDINAL_2_APPLICATION_TABLES:
        raise FingerprintRejected("Duplicate or missing table_list object")
    if any(r[2] != "table" or r[5] != 1 for r in table_list):
        raise FingerprintRejected("All C1 application tables must be STRICT")

    schema_object_records = _record_rows(
        ("type", "name", "tbl_name", "sql"), schema_rows
    )
    groups: list[tuple[bytes, str, bytes, int]] = []
    for table_name in sorted(ORDINAL_2_APPLICATION_TABLES, key=lambda s: s.encode("utf-8")):
        table_info = table_list_by_name[table_name]
        values_by_kind = {
            "table_list": [table_info],
            "table_xinfo": _fetch_rows(connection, f"PRAGMA main.table_xinfo({_quote(table_name)})"),
            "index_list": _fetch_rows(connection, f"PRAGMA main.index_list({_quote(table_name)})"),
            "foreign_key_list": _fetch_rows(connection, f"PRAGMA main.foreign_key_list({_quote(table_name)})"),
        }
        if len(values_by_kind["table_xinfo"]) != table_info[3]:
            raise FingerprintRejected("table_xinfo column count mismatch")
        for group_kind in GROUP_ORDER:
            if group_kind == "index_xinfo":
                for index_row in values_by_kind["index_list"]:
                    index_name = index_row[1]
                    ix_rows = _fetch_rows(
                        connection, f"PRAGMA main.index_xinfo({_quote(index_name)})"
                    )
                    recs = _record_rows(GROUP_COLUMNS[group_kind], ix_rows)
                    payload = (
                        frame(group_kind.encode("ascii")) + frame(b"main")
                        + frame(index_name.encode("utf-8")) + _counted(recs)
                    )
                    groups.append((table_name.encode("utf-8"), group_kind + "\\x00" + index_name, payload, len(recs)))
                continue
            recs = _record_rows(GROUP_COLUMNS[group_kind], values_by_kind[group_kind])
            payload = (
                frame(group_kind.encode("ascii")) + frame(b"main")
                + frame(table_name.encode("utf-8")) + _counted(recs)
            )
            groups.append((table_name.encode("utf-8"), group_kind, payload, len(recs)))
    groups.sort(key=lambda item: (
        item[0], GROUP_ORDER.index(item[1].split("\\x00", 1)[0]),
        item[1].encode("utf-8"),
    ))
    introspection_manifest = []
    for ordinal, (parent, kind, _payload, count) in enumerate(groups):
        is_index = "\\x00" in kind
        introspection_manifest.append({
            "group_kind": kind.split("\\x00", 1)[0],
            "parent_object_name": kind.split("\\x00", 1)[1] if is_index else parent.decode("utf-8"),
            "stream_ordinal": str(ordinal),
            "record_count": str(count),
        })
    schema_payload = _counted((
        _counted(schema_object_records),
        _counted(item[2] for item in groups),
    ))
    schema_digest = _digest("CLEA-SQLITE-SCHEMA-INVENTORY", schema_payload)

    active_pairs: list[tuple[bytes, bytes]] = []
    active_counts: dict[str, str] = {}
    active_table_digests: dict[str, str] = {}
    for table_name in sorted(ORDINAL_2_ACTIVE_TABLES, key=lambda s: s.encode("utf-8")):
        table_info = table_list_by_name[table_name]
        columns = _table_columns(connection, table_name)
        if len(columns) != table_info[3] or not columns:
            raise FingerprintRejected(f"Active table column inventory mismatch: {table_name}")
        column_digest = _column_inventory_sha256(columns)
        physical_rows = _table_rows(connection, table_name)
        row_bytes = [row(values) for values in physical_rows]
        row_count, data_digest = _table_data_digest(row_bytes)
        if row_count != 0:
            raise FingerprintRejected(f"ORDINAL_3_POST active table must be empty: {table_name}")
        descriptor = record([
            ("table_name", sqlite_value(table_name)),
            ("column_count", sqlite_value(len(columns))),
            ("column_inventory_sha256", sqlite_value(column_digest)),
            ("row_count_decimal", sqlite_value(str(row_count))),
        ])
        active_pairs.append((
            table_name.encode("utf-8"),
            frame(descriptor) + data_digest,
        ))
        active_counts[table_name] = str(row_count)
        active_table_digests[table_name] = data_digest.hex()
    active_digest = _digest(
        "CLEA-SQLITE-ACTIVE-INVENTORY",
        _counted(pair for _name, pair in active_pairs),
    )
    return {
        "schema_inventory_sha256": schema_digest.hex(),
        "active_inventory_sha256": active_digest.hex(),
        "active_business_table_count_decimal": "20",
        "schema_object_count": str(len(schema_object_records)),
        "introspection_groups": introspection_manifest,
        "active_table_row_counts": active_counts,
        "active_table_data_digests": active_table_digests,
        "explicit_index_count": str(len(explicit_indexes)),
        "trigger_count": str(len(triggers)),
        "application_table_count": str(len(tables)),
    }




ORDINAL_3_APPLICATION_TABLES = set(ORDINAL_2_APPLICATION_TABLES) | {
    "process_creation_observation_state", "process_creation_observations",
}
ORDINAL_3_ACTIVE_TABLES = tuple(ORDINAL_2_ACTIVE_TABLES) + (
    "process_creation_observations",
)
ORDINAL_3_EXPLICIT_INDEXES = set(ORDINAL_2_EXPLICIT_INDEXES) | {
    "idx_process_creation_observations_task_attempt",
}
ORDINAL_3_TRIGGERS = set(ORDINAL_2_TRIGGERS) | {
    "process_creation_observations_no_update",
    "process_creation_observations_no_delete",
}
ORDINAL_3_METADATA_TABLES = tuple(ORDINAL_2_METADATA_TABLES) + (
    "process_creation_observation_state",
)

def ordinal3_candidate_schema_and_active_inventory(
    connection: sqlite3.Connection,
    *,
    expected_physical_user_version: int = 2,
) -> dict[str, Any]:
    """Collect live Ordinal-2 schema and active-table inventories for Phase A.

    The connection is expected to contain S001-S077 effects and still have
    physical user_version=1. Only immutable schema/object inventories and empty
    active business tables are admitted by this first-release profile.
    """
    if not isinstance(connection, sqlite3.Connection):
        raise TypeError("connection must be sqlite3.Connection")
    if expected_physical_user_version not in {2, 3}:
        raise FingerprintRejected("ORDINAL_3_POST accepts only physical user_version 2 or 3")
    if connection.execute("PRAGMA user_version").fetchone()[0] != expected_physical_user_version:
        raise FingerprintRejected("Schema inventory physical user_version mismatch")
    if connection.execute("PRAGMA encoding").fetchone()[0] != "UTF-8":
        raise FingerprintRejected("Database encoding must be exact UTF-8")
    if connection.execute("PRAGMA application_id").fetchone()[0] != 0:
        raise FingerprintRejected("ORDINAL_3_POST requires application_id=0")
    if connection.execute("PRAGMA foreign_key_check").fetchall():
        raise FingerprintRejected("ORDINAL_3_POST foreign_key_check failed")
    if connection.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
        raise FingerprintRejected("ORDINAL_3_POST quick_check failed")
    if _fetch_rows(connection, "SELECT type, name, tbl_name, sql FROM temp.sqlite_schema"):
        raise FingerprintRejected("Temporary schema objects are not admitted")

    audit_columns = _fetch_rows(connection, "PRAGMA main.table_xinfo('audit_transactions')")
    if not audit_columns or audit_columns[-1][1:3] != ("process_creation_observation_sequence", "INTEGER"):
        raise FingerprintRejected("ORDINAL_3_POST audit_transactions observation column shape mismatch")
    if audit_columns[-1][3] != 0 or audit_columns[-1][5] != 0 or audit_columns[-1][6] != 0:
        raise FingerprintRejected("ORDINAL_3_POST audit_transactions observation column must be nullable, non-PK and non-hidden")
    audit_fks = _fetch_rows(connection, "PRAGMA main.foreign_key_list('audit_transactions')")
    if not any(row[2] == "process_creation_observations" and row[3] == "process_creation_observation_sequence" and row[4] == "observation_sequence" and row[6] == "RESTRICT" for row in audit_fks):
        raise FingerprintRejected("ORDINAL_3_POST audit observation FK action mismatch")
    observation_fks = _fetch_rows(connection, "PRAGMA main.foreign_key_list('process_creation_observations')")
    expected_observation_fks = {
        ("tasks", "task_id", "task_id", "RESTRICT"),
        ("execution_attempts", "execution_attempt_id", "execution_attempt_id", "RESTRICT"),
    }
    actual_observation_fks = {(row[2], row[3], row[4], row[6]) for row in observation_fks}
    if actual_observation_fks != expected_observation_fks:
        raise FingerprintRejected("ORDINAL_3_POST observation foreign-key inventory mismatch")

    schema_rows = _fetch_rows(
        connection,
        "SELECT type, name, tbl_name, sql FROM main.sqlite_schema "
        "ORDER BY CAST(type AS BLOB), CAST(name AS BLOB), CAST(tbl_name AS BLOB)",
    )
    for object_type, name, tbl_name, sql in schema_rows:
        if type(name) is not str or type(tbl_name) is not str:
            raise FingerprintRejected("Non-text schema object identity")
        if object_type not in {"table", "index", "trigger", "view"}:
            raise FingerprintRejected("Unexpected schema object type")
        if name.startswith("sqlite_") and not name.startswith("sqlite_autoindex_"):
            raise FingerprintRejected("Unexpected SQLite internal schema object")
        if object_type != "index" and sql is None:
            raise FingerprintRejected("Unexpected NULL SQL for non-index schema object")
        if object_type == "index" and sql is None and not name.startswith("sqlite_autoindex_"):
            raise FingerprintRejected("Unexpected NULL SQL for explicit index")

    tables = {name for typ, name, _tbl, _sql in schema_rows if typ == "table"}
    triggers = {name for typ, name, _tbl, _sql in schema_rows if typ == "trigger"}
    explicit_indexes = {
        name for typ, name, _tbl, _sql in schema_rows
        if typ == "index" and not name.startswith("sqlite_autoindex_")
    }
    if tables != ORDINAL_3_APPLICATION_TABLES:
        raise FingerprintRejected("ORDINAL_3_POST application table inventory mismatch")
    if triggers != EXPECTED_TRIGGERS | ORDINAL_3_TRIGGERS:
        raise FingerprintRejected("ORDINAL_3_POST trigger inventory mismatch")
    if explicit_indexes != ORDINAL_3_EXPLICIT_INDEXES:
        raise FingerprintRejected("ORDINAL_3_POST explicit index inventory mismatch")
    if any(typ == "view" for typ, *_ in schema_rows):
        raise FingerprintRejected("Views are not admitted in ORDINAL_3_POST")
    autoindexes = [
        (name, tbl_name) for typ, name, tbl_name, _sql in schema_rows
        if typ == "index" and name.startswith("sqlite_autoindex_")
    ]
    if any(tbl_name not in ORDINAL_3_APPLICATION_TABLES for _name, tbl_name in autoindexes):
        raise FingerprintRejected("Autoindex is attached to an unknown application table")

    table_list_all = _fetch_rows(connection, "PRAGMA main.table_list")
    table_list = []
    for item in table_list_all:
        schema_name, object_name = item[0], item[1]
        if schema_name == "main" and object_name == "sqlite_schema":
            continue
        if schema_name == "temp" and object_name in {"sqlite_schema", "sqlite_temp_schema"}:
            continue
        if schema_name != "main" or object_name not in ORDINAL_3_APPLICATION_TABLES:
            raise FingerprintRejected("Unexpected table_list application object")
        table_list.append(item)
    if len(table_list) != len(ORDINAL_3_APPLICATION_TABLES):
        raise FingerprintRejected("table_list does not pair exactly with application tables")
    table_list_by_name = {r[1]: r for r in table_list}
    if set(table_list_by_name) != ORDINAL_3_APPLICATION_TABLES:
        raise FingerprintRejected("Duplicate or missing table_list object")
    if any(r[2] != "table" or r[5] != 1 for r in table_list):
        raise FingerprintRejected("All C1 application tables must be STRICT")

    schema_object_records = _record_rows(
        ("type", "name", "tbl_name", "sql"), schema_rows
    )
    groups: list[tuple[bytes, str, bytes, int]] = []
    for table_name in sorted(ORDINAL_3_APPLICATION_TABLES, key=lambda s: s.encode("utf-8")):
        table_info = table_list_by_name[table_name]
        values_by_kind = {
            "table_list": [table_info],
            "table_xinfo": _fetch_rows(connection, f"PRAGMA main.table_xinfo({_quote(table_name)})"),
            "index_list": _fetch_rows(connection, f"PRAGMA main.index_list({_quote(table_name)})"),
            "foreign_key_list": _fetch_rows(connection, f"PRAGMA main.foreign_key_list({_quote(table_name)})"),
        }
        if len(values_by_kind["table_xinfo"]) != table_info[3]:
            raise FingerprintRejected("table_xinfo column count mismatch")
        for group_kind in GROUP_ORDER:
            if group_kind == "index_xinfo":
                for index_row in values_by_kind["index_list"]:
                    index_name = index_row[1]
                    ix_rows = _fetch_rows(
                        connection, f"PRAGMA main.index_xinfo({_quote(index_name)})"
                    )
                    recs = _record_rows(GROUP_COLUMNS[group_kind], ix_rows)
                    payload = (
                        frame(group_kind.encode("ascii")) + frame(b"main")
                        + frame(index_name.encode("utf-8")) + _counted(recs)
                    )
                    groups.append((table_name.encode("utf-8"), group_kind + "\\x00" + index_name, payload, len(recs)))
                continue
            recs = _record_rows(GROUP_COLUMNS[group_kind], values_by_kind[group_kind])
            payload = (
                frame(group_kind.encode("ascii")) + frame(b"main")
                + frame(table_name.encode("utf-8")) + _counted(recs)
            )
            groups.append((table_name.encode("utf-8"), group_kind, payload, len(recs)))
    groups.sort(key=lambda item: (
        item[0], GROUP_ORDER.index(item[1].split("\\x00", 1)[0]),
        item[1].encode("utf-8"),
    ))
    introspection_manifest = []
    for ordinal, (parent, kind, _payload, count) in enumerate(groups):
        is_index = "\\x00" in kind
        introspection_manifest.append({
            "group_kind": kind.split("\\x00", 1)[0],
            "parent_object_name": kind.split("\\x00", 1)[1] if is_index else parent.decode("utf-8"),
            "stream_ordinal": str(ordinal),
            "record_count": str(count),
        })
    schema_payload = _counted((
        _counted(schema_object_records),
        _counted(item[2] for item in groups),
    ))
    schema_digest = _digest("CLEA-SQLITE-SCHEMA-INVENTORY", schema_payload)

    active_pairs: list[tuple[bytes, bytes]] = []
    active_counts: dict[str, str] = {}
    active_table_digests: dict[str, str] = {}
    for table_name in sorted(ORDINAL_3_ACTIVE_TABLES, key=lambda s: s.encode("utf-8")):
        table_info = table_list_by_name[table_name]
        columns = _table_columns(connection, table_name)
        if len(columns) != table_info[3] or not columns:
            raise FingerprintRejected(f"Active table column inventory mismatch: {table_name}")
        column_digest = _column_inventory_sha256(columns)
        physical_rows = _table_rows(connection, table_name)
        row_bytes = [row(values) for values in physical_rows]
        row_count, data_digest = _table_data_digest(row_bytes)
        if row_count != 0:
            raise FingerprintRejected(f"First-release active table must be empty: {table_name}")
        descriptor = record([
            ("table_name", sqlite_value(table_name)),
            ("column_count", sqlite_value(len(columns))),
            ("column_inventory_sha256", sqlite_value(column_digest)),
            ("row_count_decimal", sqlite_value(str(row_count))),
        ])
        active_pairs.append((
            table_name.encode("utf-8"),
            frame(descriptor) + data_digest,
        ))
        active_counts[table_name] = str(row_count)
        active_table_digests[table_name] = data_digest.hex()
    active_digest = _digest(
        "CLEA-SQLITE-ACTIVE-INVENTORY",
        _counted(pair for _name, pair in active_pairs),
    )
    return {
        "schema_inventory_sha256": schema_digest.hex(),
        "active_inventory_sha256": active_digest.hex(),
        "active_business_table_count_decimal": "21",
        "schema_object_count": str(len(schema_object_records)),
        "introspection_groups": introspection_manifest,
        "active_table_row_counts": active_counts,
        "active_table_data_digests": active_table_digests,
        "explicit_index_count": str(len(explicit_indexes)),
        "trigger_count": str(len(triggers)),
        "application_table_count": str(len(tables)),
    }


ORDINAL_3_PROFILE_ID = "clea-sqlite-semantic-fingerprint/3"
SCOPE_ORDINAL_3_POST = "ORDINAL_3_POST"
ORDINAL_3_ARTIFACT_ID = "c1_0003_process_creation_observation_v1"
ORDINAL_3_PENDING_PROJECTION_FIELDS = ORDINAL_2_PENDING_PROJECTION_FIELDS


def build_ordinal3_pending_ledger_projection(
    connection: sqlite3.Connection,
    *,
    pending_ledger_projection: dict[str, Any],
    expected_final_user_version: int,
    expected_ordinal3_artifact_sha256: str,
) -> dict[str, Any]:
    """Build the explicit three-row stable ledger stream for Ordinal-3 Phase A."""
    if not isinstance(connection, sqlite3.Connection):
        raise TypeError("connection must be sqlite3.Connection")
    if expected_final_user_version != 3:
        raise FingerprintRejected("ORDINAL_3_POST requires declared final user_version=3")
    if connection.execute("PRAGMA user_version").fetchone()[0] != 2:
        raise FingerprintRejected("Ordinal-3 Phase A requires physical user_version=2")
    if type(expected_ordinal3_artifact_sha256) is not str or HEX64.fullmatch(expected_ordinal3_artifact_sha256) is None:
        raise FingerprintRejected("Invalid exact Ordinal-3 artifact SHA-256")
    required = set(ORDINAL_3_PENDING_PROJECTION_FIELDS)
    if type(pending_ledger_projection) is not dict or set(pending_ledger_projection) != required:
        raise FingerprintRejected("Pending ordinal-3 ledger projection key set mismatch")
    expected = {
        "lineage_id": LINEAGE_ID,
        "ordinal": 3,
        "artifact_id": ORDINAL_3_ARTIFACT_ID,
        "artifact_sha256": expected_ordinal3_artifact_sha256,
        "predecessor_ordinal": 2,
        "predecessor_artifact_id": ORDINAL_2_ARTIFACT_ID,
        "predecessor_artifact_sha256": ORDINAL_2_ARTIFACT_SHA256,
    }
    if pending_ledger_projection != expected:
        raise FingerprintRejected("Pending ordinal-3 ledger identity/chain mismatch")
    actual = _fetch_rows(
        connection,
        "SELECT lineage_id, ordinal, artifact_id, artifact_sha256, predecessor_ordinal, "
        "predecessor_artifact_id, predecessor_artifact_sha256 "
        "FROM main.c1_migration_ledger ORDER BY ordinal",
    )
    ordinal1 = (
        LINEAGE_ID, 1, ORDINAL_1_ARTIFACT_ID, ORDINAL_1_ARTIFACT_SHA256,
        None, None, None,
    )
    ordinal2 = (
        LINEAGE_ID, 2, ORDINAL_2_ARTIFACT_ID, ORDINAL_2_ARTIFACT_SHA256,
        1, ORDINAL_1_ARTIFACT_ID, ORDINAL_1_ARTIFACT_SHA256,
    )
    if actual != [ordinal1, ordinal2]:
        raise FingerprintRejected("Ordinal-3 Phase A requires the exact admitted two-row predecessor ledger")
    return {
        "ledger_rows": [
            list(ordinal1), list(ordinal2),
            [pending_ledger_projection[name] for name in ORDINAL_3_PENDING_PROJECTION_FIELDS],
        ],
        "pending_ledger_projection": dict(pending_ledger_projection),
        "expected_final_user_version": "3",
        "physical_user_version": "2",
    }


def ordinal3_candidate_metadata_inventory(
    connection: sqlite3.Connection,
    *,
    pending_ledger_projection: dict[str, Any],
    expected_ordinal3_artifact_sha256: str,
    expected_installation_id: str,
    expected_database_created_at_utc: str,
) -> dict[str, Any]:
    """Compute the seven-table ORDINAL_3_POST metadata candidate for Phase A."""
    candidate = build_ordinal3_pending_ledger_projection(
        connection,
        pending_ledger_projection=pending_ledger_projection,
        expected_final_user_version=3,
        expected_ordinal3_artifact_sha256=expected_ordinal3_artifact_sha256,
    )
    if connection.execute("SELECT count(*) FROM main.installation_metadata").fetchone()[0] != 9:
        raise FingerprintRejected("ORDINAL_3_POST requires exactly nine installation metadata rows")
    pairs: list[tuple[bytes, bytes]] = []
    component_digests: dict[str, str] = {}
    row_counts: dict[str, str] = {}
    for table_name in ORDINAL_3_METADATA_TABLES:
        if table_name == "c1_migration_ledger":
            projected_rows = candidate["ledger_rows"]
        elif table_name == "installation_metadata":
            projected_rows = _normalized_ordinal2_installation_metadata_rows(
                connection,
                expected_installation_id=expected_installation_id,
                expected_database_created_at_utc=expected_database_created_at_utc,
            )
        elif table_name == "process_creation_observation_state":
            state_rows = _fetch_rows(
                connection,
                "SELECT singleton, last_sequence FROM main.process_creation_observation_state",
            )
            if state_rows != [(1, 0)]:
                raise FingerprintRejected("ORDINAL_3_POST sequence state must be exactly singleton (1, 0)")
            projected_rows = [(state_rows[0][0],)]
        else:
            projected_names = PROJECTIONS[table_name]
            physical_names = tuple(item[1] for item in _table_columns(connection, table_name))
            if any(name not in physical_names for name in projected_names):
                raise FingerprintRejected(f"Projection columns missing from {table_name}")
            projected_rows = _fetch_rows(
                connection,
                "SELECT " + ", ".join(_quote(name) for name in projected_names)
                + " FROM main." + _quote(table_name),
            )
        encoded_rows = [row(values) for values in projected_rows]
        row_count, table_digest = _table_data_digest(encoded_rows)
        name_bytes = table_name.encode("utf-8")
        pairs.append((name_bytes, frame(name_bytes) + u64be(row_count) + table_digest))
        component_digests[table_name] = table_digest.hex()
        row_counts[table_name] = str(row_count)
    pairs.sort(key=lambda item: item[0])
    metadata_digest = _digest(
        "CLEA-SQLITE-METADATA-INVENTORY",
        _counted(item[1] for item in pairs),
    )
    return {
        "metadata_inventory_sha256": metadata_digest.hex(),
        "ledger_projection_sha256": component_digests["c1_migration_ledger"],
        "component_table_digests": component_digests,
        "row_counts": row_counts,
        "metadata_tables": list(ORDINAL_3_METADATA_TABLES),
        "candidate_ledger_rows": candidate["ledger_rows"],
        "expected_final_user_version": "3",
        "physical_user_version": "2",
    }


def fingerprint_ordinal3_post_candidate(
    connection: sqlite3.Connection,
    *,
    pending_ledger_projection: dict[str, Any],
    expected_ordinal3_artifact_sha256: str,
    expected_installation_id: str,
    expected_database_created_at_utc: str,
) -> dict[str, Any]:
    """Build the complete Phase-A ORDINAL_3_POST candidate envelope."""
    if not isinstance(connection, sqlite3.Connection):
        raise TypeError("connection must be sqlite3.Connection")
    if connection.execute("PRAGMA user_version").fetchone()[0] != 2:
        raise FingerprintRejected("ORDINAL_3_POST Phase A requires physical user_version=2")
    if connection.execute("PRAGMA encoding").fetchone()[0] != "UTF-8":
        raise FingerprintRejected("Database encoding must be exact UTF-8")
    if connection.execute("PRAGMA application_id").fetchone()[0] != 0:
        raise FingerprintRejected("ORDINAL_3_POST requires application_id=0")
    if connection.execute("PRAGMA foreign_key_check").fetchall():
        raise FingerprintRejected("ORDINAL_3_POST foreign_key_check failed")
    if connection.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
        raise FingerprintRejected("ORDINAL_3_POST quick_check failed")

    metadata = ordinal3_candidate_metadata_inventory(
        connection,
        pending_ledger_projection=pending_ledger_projection,
        expected_ordinal3_artifact_sha256=expected_ordinal3_artifact_sha256,
        expected_installation_id=expected_installation_id,
        expected_database_created_at_utc=expected_database_created_at_utc,
    )
    schema_active = ordinal3_candidate_schema_and_active_inventory(
        connection, expected_physical_user_version=2,
    )
    source_rows = _fetch_rows(
        connection,
        "SELECT inventory_id, source_object_name, source_object_type, "
        "source_schema_sql_sha256, row_count, typed_content_digest_sha256, "
        "inventory_format_version, inventory_digest_sha256 FROM main.c1_source_inventory",
    )
    if source_rows:
        raise FingerprintRejected("Fresh-empty ORDINAL_3_POST requires empty source inventory")
    source_digest = _digest("CLEA-SQLITE-SOURCE-INVENTORY", _counted([]))
    disposition_rows = _fetch_rows(
        connection,
        "SELECT disposition, inventory_digest_sha256, baseline_id, contract_version "
        "FROM main.c1_source_disposition",
    )
    if disposition_rows != [(
        "NO_LEGACY_SOURCE", EXPECTED_EMPTY_SOURCE_INVENTORY_DIGEST,
        "c1-fresh-empty-sqlite-utf8-v1", "clea-source-disposition/1",
    )]:
        raise FingerprintRejected("ORDINAL_3_POST source disposition is not the admitted empty baseline")

    envelope = {
        "active_inventory_sha256": schema_active["active_inventory_sha256"],
        "active_business_table_count_decimal": "21",
        "database_encoding": "UTF-8",
        "envelope_version": ENVELOPE_VERSION,
        "integrity_results": {"foreign_key_check": "PASS", "quick_check": "ok"},
        "ledger_projection_sha256": metadata["ledger_projection_sha256"],
        "lineage_id": LINEAGE_ID,
        "metadata_inventory_sha256": metadata["metadata_inventory_sha256"],
        "ordinal_decimal": "3",
        "profile_id": ORDINAL_3_PROFILE_ID,
        "schema_inventory_sha256": schema_active["schema_inventory_sha256"],
        "scope": SCOPE_ORDINAL_3_POST,
        "source_disposition": "NO_LEGACY_SOURCE",
        "source_inventory_sha256": source_digest.hex(),
        "user_version_decimal": "3",
    }
    canonical = rfc8785.dumps(envelope)
    if not isinstance(canonical, bytes) or canonical.endswith(b"\n") or canonical.startswith(b"\xef\xbb\xbf"):
        raise FingerprintRejected("JCS canonicalizer returned invalid envelope bytes")
    fingerprint = _digest("CLEA-SQLITE-SEMANTIC-FINGERPRINT", canonical)
    return {
        "envelope": envelope,
        "canonical_envelope_bytes": canonical,
        "fingerprint_sha256": fingerprint.hex(),
        "inventory_manifest": {
            "schema_object_count": schema_active["schema_object_count"],
            "introspection_groups": schema_active["introspection_groups"],
            "metadata_tables": sorted(ORDINAL_3_METADATA_TABLES, key=lambda name: name.encode("utf-8")),
            "source_object_count": "0",
            "active_business_table_count": "21",
        },
        "component_digests": {
            "active_inventory_sha256": schema_active["active_inventory_sha256"],
            "ledger_projection_sha256": metadata["ledger_projection_sha256"],
            "metadata_inventory_sha256": metadata["metadata_inventory_sha256"],
            "schema_inventory_sha256": schema_active["schema_inventory_sha256"],
            "source_inventory_sha256": source_digest.hex(),
        },
        "metadata_inventory": metadata,
        "schema_and_active_inventory": schema_active,
        "physical_user_version": "2",
        "expected_final_user_version": "3",
    }



SCOPE_ORDINAL_2_POST = "ORDINAL_2_POST"


def fingerprint_ordinal2_post_candidate(
    connection: sqlite3.Connection,
    *,
    pending_ledger_projection: dict[str, Any],
    expected_final_user_version: int,
    expected_installation_id: str,
    expected_database_created_at_utc: str,
) -> dict[str, Any]:
    """Build the complete Phase-A ORDINAL_2_POST candidate envelope."""
    if not isinstance(connection, sqlite3.Connection):
        raise TypeError("connection must be sqlite3.Connection")
    if expected_final_user_version != 2:
        raise FingerprintRejected("ORDINAL_2_POST requires declared final user_version=2")
    if connection.execute("PRAGMA user_version").fetchone()[0] != 1:
        raise FingerprintRejected("Phase-A candidate requires physical user_version=1")
    if connection.execute("PRAGMA encoding").fetchone()[0] != "UTF-8":
        raise FingerprintRejected("Database encoding must be exact UTF-8")
    if connection.execute("PRAGMA application_id").fetchone()[0] != 0:
        raise FingerprintRejected("ORDINAL_2_POST requires application_id=0")
    fk = connection.execute("PRAGMA foreign_key_check").fetchall()
    quick = connection.execute("PRAGMA quick_check").fetchall()
    if fk or quick != [("ok",)]:
        raise FingerprintRejected("SQLite integrity predicates failed")

    metadata = ordinal2_candidate_metadata_inventory(
        connection, pending_ledger_projection=pending_ledger_projection,
        expected_final_user_version=expected_final_user_version,
        expected_installation_id=expected_installation_id,
        expected_database_created_at_utc=expected_database_created_at_utc,
    )
    schema_active = ordinal2_candidate_schema_and_active_inventory(connection)
    source_rows = _fetch_rows(
        connection,
        "SELECT inventory_id, source_object_name, source_object_type, "
        "source_schema_sql_sha256, row_count, typed_content_digest_sha256, "
        "inventory_format_version, inventory_digest_sha256 FROM main.c1_source_inventory",
    )
    if source_rows:
        raise FingerprintRejected("Fresh-empty ORDINAL_2_POST requires empty source inventory")
    source_digest = _digest("CLEA-SQLITE-SOURCE-INVENTORY", _counted([]))
    # The semantic source-inventory digest is the domain digest of the empty
    # descriptor stream. EXPECTED_EMPTY_SOURCE_INVENTORY_DIGEST is instead the
    # separately persisted C1 disposition/inventory evidence digest.
    disposition_rows = _fetch_rows(
        connection,
        "SELECT disposition, inventory_digest_sha256, baseline_id, contract_version "
        "FROM main.c1_source_disposition",
    )
    if disposition_rows != [(
        "NO_LEGACY_SOURCE", EXPECTED_EMPTY_SOURCE_INVENTORY_DIGEST,
        "c1-fresh-empty-sqlite-utf8-v1", "clea-source-disposition/1",
    )]:
        raise FingerprintRejected("ORDINAL_2_POST source disposition is not the admitted empty baseline")

    envelope = {
        "active_inventory_sha256": schema_active["active_inventory_sha256"],
        "database_encoding": "UTF-8",
        "envelope_version": ENVELOPE_VERSION,
        "integrity_results": {"foreign_key_check": "PASS", "quick_check": "ok"},
        "ledger_projection_sha256": metadata["ledger_projection_sha256"],
        "lineage_id": LINEAGE_ID,
        "metadata_inventory_sha256": metadata["metadata_inventory_sha256"],
        "ordinal_decimal": "2",
        "profile_id": PROFILE_ID,
        "schema_inventory_sha256": schema_active["schema_inventory_sha256"],
        "scope": SCOPE_ORDINAL_2_POST,
        "source_disposition": "NO_LEGACY_SOURCE",
        "source_inventory_sha256": source_digest.hex(),
        "user_version_decimal": "2",
        "active_business_table_count_decimal": str(len(ORDINAL_2_ACTIVE_TABLES)),
    }
    expected_keys = {
        "active_inventory_sha256", "database_encoding", "envelope_version",
        "integrity_results", "ledger_projection_sha256", "lineage_id",
        "metadata_inventory_sha256", "ordinal_decimal", "profile_id",
        "schema_inventory_sha256", "scope", "source_disposition",
        "source_inventory_sha256", "user_version_decimal",
        "active_business_table_count_decimal",
    }
    if set(envelope) != expected_keys:
        raise FingerprintRejected("ORDINAL_2_POST envelope key set mismatch")
    if metadata["ledger_projection_sha256"] != metadata["component_table_digests"]["c1_migration_ledger"]:
        raise FingerprintRejected("Envelope ledger digest does not bind metadata ledger table digest")

    canonical = rfc8785.dumps(envelope)
    if not isinstance(canonical, bytes) or canonical.endswith(b"\n") or canonical.startswith(b"\xef\xbb\xbf"):
        raise FingerprintRejected("JCS canonicalizer returned invalid envelope bytes")
    fingerprint = _digest("CLEA-SQLITE-SEMANTIC-FINGERPRINT", canonical)
    return {
        "envelope": envelope,
        "canonical_envelope_bytes": canonical,
        "fingerprint_sha256": fingerprint.hex(),
        "inventory_manifest": {
            "schema_object_count": schema_active["schema_object_count"],
            "introspection_groups": schema_active["introspection_groups"],
            "metadata_tables": sorted(ORDINAL_2_METADATA_TABLES, key=lambda name: name.encode("utf-8")),
            "source_object_count": "0",
            "active_business_table_count": "20",
        },
        "component_digests": {
            "active_inventory_sha256": schema_active["active_inventory_sha256"],
            "ledger_projection_sha256": metadata["ledger_projection_sha256"],
            "metadata_inventory_sha256": metadata["metadata_inventory_sha256"],
            "schema_inventory_sha256": schema_active["schema_inventory_sha256"],
            "source_inventory_sha256": source_digest.hex(),
        },
        "metadata_inventory": metadata,
        "schema_and_active_inventory": schema_active,
        "physical_user_version": "1",
        "expected_final_user_version": "2",
    }



def fingerprint_ordinal1_pre(
    connection: sqlite3.Connection,
    *,
    expected_operational_fields: dict[str, str],
    _verify_post_fingerprint: bool = True,
) -> dict[str, Any]:
    """Return envelope, canonical bytes and fingerprint digest for ordinal-1 state.

    The private verification switch is reserved for fixture/candidate construction;
    production callers must use the default strict post-fingerprint verification.
    """
    if not isinstance(connection, sqlite3.Connection):
        raise TypeError("connection must be sqlite3.Connection")
    connection.execute("PRAGMA query_only=ON")
    encoding = connection.execute("PRAGMA encoding").fetchone()[0]
    if encoding != "UTF-8":
        raise FingerprintRejected("Database encoding must be exact UTF-8")
    if connection.execute("PRAGMA user_version").fetchone()[0] != 1:
        raise FingerprintRejected("ORDINAL_1_PRE requires user_version=1")
    if connection.execute("PRAGMA application_id").fetchone()[0] != 0:
        raise FingerprintRejected("ORDINAL_1_PRE requires application_id=0")
    temp_objects = _fetch_rows(
        connection,
        "SELECT type, name, tbl_name, sql FROM temp.sqlite_schema",
    )
    if temp_objects:
        raise FingerprintRejected("Temporary schema objects are not admitted")
    fk = connection.execute("PRAGMA foreign_key_check").fetchall()
    quick = connection.execute("PRAGMA quick_check").fetchall()
    if fk or quick != [("ok",)]:
        raise FingerprintRejected("SQLite integrity predicates failed")

    schema_rows = _fetch_rows(
        connection,
        "SELECT type, name, tbl_name, sql FROM main.sqlite_schema "
        "ORDER BY CAST(type AS BLOB), CAST(name AS BLOB), CAST(tbl_name AS BLOB)",
    )
    for object_type, name, tbl_name, sql in schema_rows:
        if type(name) is not str or type(tbl_name) is not str:
            raise FingerprintRejected("Non-text schema object identity")
        if name.startswith("sqlite_") and not name.startswith("sqlite_autoindex_"):
            raise FingerprintRejected("Unexpected SQLite internal schema object")
        if object_type not in {"table", "index", "trigger", "view"}:
            raise FingerprintRejected("Unexpected schema object type")
        if object_type != "index" and sql is None:
            raise FingerprintRejected("Unexpected NULL SQL for non-index schema object")
        if object_type == "index" and sql is None and not name.startswith("sqlite_autoindex_"):
            raise FingerprintRejected("Unexpected NULL SQL for explicit index")
    tables = {name for typ, name, _tbl, _sql in schema_rows if typ == "table"}
    triggers = {name for typ, name, _tbl, _sql in schema_rows if typ == "trigger"}
    if tables != EXPECTED_TABLES or triggers != EXPECTED_TRIGGERS:
        raise FingerprintRejected("Ordinal-1 schema object inventory mismatch")
    if any(typ in {"view"} for typ, *_ in schema_rows):
        raise FingerprintRejected("Views are not admitted in ordinal-1 state")
    autoindexes = {
        (name, tbl_name)
        for typ, name, tbl_name, _sql in schema_rows
        if typ == "index" and name.startswith("sqlite_autoindex_")
    }
    if autoindexes != {
        ("sqlite_autoindex_c1_lineage_state_1", "c1_lineage_state"),
        ("sqlite_autoindex_c1_migration_ledger_1", "c1_migration_ledger"),
        ("sqlite_autoindex_c1_migration_ledger_2", "c1_migration_ledger"),
        ("sqlite_autoindex_c1_source_inventory_1", "c1_source_inventory"),
        ("sqlite_autoindex_c1_source_disposition_history_1", "c1_source_disposition_history"),
    }:
        raise FingerprintRejected("Ordinal-1 autoindex inventory mismatch")
    if any(typ == "index" and not name.startswith("sqlite_autoindex_") for typ, name, *_ in schema_rows):
        raise FingerprintRejected("Unexpected explicit index in ordinal-1 state")

    table_list_all = _fetch_rows(connection, "PRAGMA main.table_list")
    application_table_list = []
    for item in table_list_all:
        schema_name, object_name = item[0], item[1]
        if schema_name == "main" and object_name == "sqlite_schema":
            continue
        if schema_name == "temp" and object_name in {"sqlite_schema", "sqlite_temp_schema"}:
            continue
        if schema_name != "main" or object_name not in EXPECTED_TABLES:
            raise FingerprintRejected("Unexpected table_list application object")
        application_table_list.append(item)
    table_list = application_table_list
    if len(table_list) != len(EXPECTED_TABLES):
        raise FingerprintRejected("table_list does not pair exactly with C1 tables")
    if any(r[2] != "table" or r[5] != 1 for r in table_list):
        raise FingerprintRejected("All C1 application tables must be STRICT tables")

    schema_object_records = _record_rows(
        ("type", "name", "tbl_name", "sql"), schema_rows
    )
    groups: list[tuple[bytes, str, str, int]] = []
    table_list_by_name = {r[1]: r for r in table_list}
    for table_name in sorted(EXPECTED_TABLES, key=lambda s: s.encode("utf-8")):
        table_info = table_list_by_name[table_name]
        group_values: dict[str, list[tuple[Any, ...]]] = {
            "table_list": [table_info],
            "table_xinfo": _fetch_rows(connection, f"PRAGMA main.table_xinfo({_quote(table_name)})"),
            "index_list": _fetch_rows(connection, f"PRAGMA main.index_list({_quote(table_name)})"),
            "foreign_key_list": _fetch_rows(connection, f"PRAGMA main.foreign_key_list({_quote(table_name)})"),
        }
        if len(group_values["table_xinfo"]) != table_info[3]:
            raise FingerprintRejected("table_xinfo column count mismatch")
        for group_kind in GROUP_ORDER:
            if group_kind == "index_xinfo":
                indexes = group_values["index_list"]
                for index_row in indexes:
                    index_name = index_row[1]
                    ix = _fetch_rows(connection, f"PRAGMA main.index_xinfo({_quote(index_name)})")
                    recs = _record_rows(GROUP_COLUMNS[group_kind], ix)
                    payload = (
                        frame(group_kind.encode("ascii")) + frame(b"main")
                        + frame(index_name.encode("utf-8")) + _counted(recs)
                    )
                    groups.append((table_name.encode("utf-8"), group_kind + "\\x00" + index_name, payload, len(recs)))
                continue
            values = group_values[group_kind]
            recs = _record_rows(GROUP_COLUMNS[group_kind], values)
            payload = (
                frame(group_kind.encode("ascii")) + frame(b"main")
                + frame(table_name.encode("utf-8")) + _counted(recs)
            )
            groups.append((table_name.encode("utf-8"), group_kind, payload, len(recs)))

    groups.sort(key=lambda item: (item[0], GROUP_ORDER.index(item[1].split("\\x00", 1)[0]), item[1].encode("utf-8")))
    introspection_manifest = []
    for ordinal, (parent, kind, _payload, count) in enumerate(groups):
        introspection_manifest.append({
            "group_kind": kind.split("\\x00", 1)[0],
            "parent_object_name": kind.split("\\x00", 1)[1] if "\\x00" in kind else parent.decode("utf-8"),
            "stream_ordinal": str(ordinal),
            "record_count": str(count),
        })
    schema_object_stream = _counted(schema_object_records)
    introspection_group_stream = _counted(item[2] for item in groups)
    schema_payload = _counted((schema_object_stream, introspection_group_stream))
    schema_digest = _digest("CLEA-SQLITE-SCHEMA-INVENTORY", schema_payload)

    metadata_pairs: list[tuple[bytes, bytes]] = []
    metadata_digests: dict[str, bytes] = {}
    for table_name in CONTROL_TABLES:
        physical_columns = _table_columns(connection, table_name)
        physical_names = tuple(item[1] for item in physical_columns)
        if table_name == "c1_source_inventory":
            projected_names = PROJECTIONS[table_name]
        else:
            projected_names = PROJECTIONS[table_name]
        if any(name not in physical_names for name in projected_names):
            raise FingerprintRejected(f"Projection columns missing from {table_name}")
        selected_rows = _fetch_rows(
            connection,
            "SELECT " + ", ".join(_quote(name) for name in projected_names)
            + " FROM main." + _quote(table_name),
        )
        encoded_rows = [row(values) for values in selected_rows]
        row_count, table_digest = _table_data_digest(encoded_rows)
        metadata_digests[table_name] = table_digest
        name_bytes = table_name.encode("utf-8")
        metadata_pairs.append((
            name_bytes,
            frame(name_bytes) + u64be(row_count) + table_digest,
        ))
    metadata_pairs.sort(key=lambda item: item[0])
    metadata_digest = _digest(
        "CLEA-SQLITE-METADATA-INVENTORY",
        _counted(item[1] for item in metadata_pairs),
    )
    ledger_digest = metadata_digests["c1_migration_ledger"]

    source_payload = _counted([])
    source_digest = _digest("CLEA-SQLITE-SOURCE-INVENTORY", source_payload)
    active_payload = _counted([])
    active_digest = _digest("CLEA-SQLITE-ACTIVE-INVENTORY", active_payload)

    disposition_rows = _fetch_rows(connection, "SELECT disposition FROM c1_source_disposition")
    if len(disposition_rows) != 1 or disposition_rows[0][0] not in {
        "NO_LEGACY_SOURCE", "LEGACY_IMPORT_DEFERRED",
    }:
        raise FingerprintRejected("Source disposition row invalid")
    disposition = disposition_rows[0][0]
    if disposition != "NO_LEGACY_SOURCE":
        raise FingerprintRejected("Fresh-empty ordinal-1 scope requires NO_LEGACY_SOURCE")
    _validate_operational_exclusions(connection, expected_operational_fields)

    envelope = {
        "active_inventory_sha256": active_digest.hex(),
        "active_business_table_count_decimal": "0",
        "database_encoding": "UTF-8",
        "envelope_version": ENVELOPE_VERSION,
        "integrity_results": {"foreign_key_check": "PASS", "quick_check": "ok"},
        "ledger_projection_sha256": ledger_digest.hex(),
        "lineage_id": LINEAGE_ID,
        "metadata_inventory_sha256": metadata_digest.hex(),
        "ordinal_decimal": "1",
        "profile_id": PROFILE_ID,
        "schema_inventory_sha256": schema_digest.hex(),
        "scope": SCOPE_ORDINAL_1_PRE,
        "source_disposition": disposition,
        "source_inventory_sha256": source_digest.hex(),
        "user_version_decimal": "1",
    }
    canonical = rfc8785.dumps(envelope)
    if not isinstance(canonical, bytes) or canonical.endswith(b"\n") or canonical.startswith(b"\xef\xbb\xbf"):
        raise FingerprintRejected("JCS canonicalizer returned invalid envelope bytes")
    fingerprint = _digest("CLEA-SQLITE-SEMANTIC-FINGERPRINT", canonical)
    if _verify_post_fingerprint and fingerprint.hex() != expected_operational_fields["post_fingerprint_sha256"]:
        raise FingerprintRejected(
            "Computed ORDINAL_1_PRE fingerprint does not match both stored post-fingerprint fields"
        )
    result = {
        "envelope": envelope,
        "canonical_envelope_bytes": canonical,
        "fingerprint_sha256": fingerprint.hex(),
        "inventory_manifest": {
            "schema_object_count": str(len(schema_object_records)),
            "introspection_groups": introspection_manifest,
            "metadata_tables": list(CONTROL_TABLES),
            "source_object_count": "0",
            "active_business_table_count": "0",
        },
        "component_digests": {
            "active_inventory_sha256": active_digest.hex(),
            "ledger_projection_sha256": ledger_digest.hex(),
            "metadata_inventory_sha256": metadata_digest.hex(),
            "schema_inventory_sha256": schema_digest.hex(),
            "source_inventory_sha256": source_digest.hex(),
        },
    }
    if _verify_post_fingerprint:
        result["admission"] = Ordinal1Admission(
            expected_operational_fields, fingerprint.hex(),
            _seal=_ORDINAL1_ADMISSION_SEAL,
        )
    return result


def ordinal3_committed_metadata_inventory(
    connection: sqlite3.Connection,
    *,
    expected_installation_id: str,
    expected_database_created_at_utc: str,
) -> dict[str, Any]:
    """Rebuild all seven metadata table digests from committed Ordinal-3 rows."""
    if connection.execute("PRAGMA user_version").fetchone()[0] != 3:
        raise FingerprintRejected("Committed Ordinal-3 metadata requires physical user_version=3")
    if connection.execute(
        "SELECT count(*) FROM main.installation_metadata"
    ).fetchone()[0] != 9:
        raise FingerprintRejected("ORDINAL_3_POST requires exactly nine installation metadata rows")
    ledger_rows = _fetch_rows(
        connection,
        "SELECT lineage_id, ordinal, artifact_id, artifact_sha256, predecessor_ordinal, "
        "predecessor_artifact_id, predecessor_artifact_sha256 "
        "FROM main.c1_migration_ledger ORDER BY ordinal",
    )
    if len(ledger_rows) != 3:
        raise FingerprintRejected("Committed Ordinal-3 ledger projection must contain exactly three rows")
    state_rows = _fetch_rows(
        connection,
        "SELECT singleton, last_sequence FROM main.process_creation_observation_state",
    )
    if state_rows != [(1, 0)]:
        raise FingerprintRejected("ORDINAL_3_POST sequence state must be exactly singleton (1, 0)")

    pairs: list[tuple[bytes, bytes]] = []
    component_digests: dict[str, str] = {}
    row_counts: dict[str, str] = {}
    for table_name in ORDINAL_3_METADATA_TABLES:
        if table_name == "c1_migration_ledger":
            projected_rows = ledger_rows
        elif table_name == "installation_metadata":
            projected_rows = _normalized_ordinal2_installation_metadata_rows(
                connection,
                expected_installation_id=expected_installation_id,
                expected_database_created_at_utc=expected_database_created_at_utc,
            )
        elif table_name == "process_creation_observation_state":
            projected_rows = [(state_rows[0][0],)]
        else:
            projected_names = PROJECTIONS[table_name]
            physical_names = tuple(item[1] for item in _table_columns(connection, table_name))
            if any(name not in physical_names for name in projected_names):
                raise FingerprintRejected(f"Projection columns missing from {table_name}")
            projected_rows = _fetch_rows(
                connection,
                "SELECT " + ", ".join(_quote(name) for name in projected_names)
                + " FROM main." + _quote(table_name),
            )
        encoded_rows = [row(values) for values in projected_rows]
        row_count, table_digest = _table_data_digest(encoded_rows)
        name_bytes = table_name.encode("utf-8")
        pairs.append((name_bytes, frame(name_bytes) + u64be(row_count) + table_digest))
        component_digests[table_name] = table_digest.hex()
        row_counts[table_name] = str(row_count)
    pairs.sort(key=lambda item: item[0])
    metadata_digest = _digest(
        "CLEA-SQLITE-METADATA-INVENTORY", _counted(item[1] for item in pairs)
    )
    return {
        "metadata_inventory_sha256": metadata_digest.hex(),
        "ledger_projection_sha256": component_digests["c1_migration_ledger"],
        "component_table_digests": component_digests,
        "row_counts": row_counts,
        "metadata_tables": list(ORDINAL_3_METADATA_TABLES),
        "committed_ledger_rows": [list(item) for item in ledger_rows],
        "expected_final_user_version": "3",
        "physical_user_version": "3",
    }


def fingerprint_ordinal3_post_committed(
    connection: sqlite3.Connection,
    *,
    phase_a_candidate: dict[str, Any],
    ordinal1_operational_fields: dict[str, str],
    ordinal2_operational_fields: dict[str, str],
    ordinal3_operational_fields: dict[str, str],
    admitted_ordinal1_manifest_digest_sha256: str,
    admitted_ordinal1_operation_timestamp_utc: str,
    admitted_ordinal2_manifest_digest_sha256: str,
    admitted_ordinal2_operation_timestamp_utc: str,
    admitted_ordinal3_artifact_sha256: str,
    admitted_final_manifest_digest_sha256: str,
    admitted_operation_timestamp_utc: str,
    admitted_installation_id: str,
    admitted_database_created_at_utc: str,
) -> dict[str, Any]:
    """Independently reproduce ORDINAL_3_POST from a fresh committed read-only DB.

    Manifest digests and operation timestamps are separate admitted inputs; they
    are never learned from the ledger being verified.
    """
    if not isinstance(connection, sqlite3.Connection):
        raise TypeError("connection must be sqlite3.Connection")
    if connection.execute("PRAGMA query_only").fetchone()[0] != 1:
        raise FingerprintRejected("Phase B requires a fresh query_only read-only connection")
    if not connection.in_transaction:
        raise FingerprintRejected("Phase B requires an active read transaction on the fresh connection")
    if connection.execute("PRAGMA user_version").fetchone()[0] != 3:
        raise FingerprintRejected("Phase B requires physical user_version=3")
    if connection.execute("PRAGMA encoding").fetchone()[0] != "UTF-8":
        raise FingerprintRejected("Database encoding must be exact UTF-8")
    if connection.execute("PRAGMA application_id").fetchone()[0] != 0:
        raise FingerprintRejected("ORDINAL_3_POST requires application_id=0")
    if connection.execute("PRAGMA foreign_key_check").fetchall():
        raise FingerprintRejected("ORDINAL_3_POST foreign_key_check failed")
    if connection.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
        raise FingerprintRejected("ORDINAL_3_POST quick_check failed")
    if _fetch_rows(connection, "SELECT type, name, tbl_name, sql FROM temp.sqlite_schema"):
        raise FingerprintRejected("Temporary schema objects are not admitted in Phase B")
    if type(phase_a_candidate) is not dict or not {
        "canonical_envelope_bytes", "fingerprint_sha256", "envelope",
    }.issubset(phase_a_candidate):
        raise FingerprintRejected("Phase B requires the complete Phase-A candidate")

    separately_admitted = (
        (admitted_ordinal1_manifest_digest_sha256, "ordinal-1 Manifest"),
        (admitted_ordinal2_manifest_digest_sha256, "ordinal-2 Manifest"),
        (admitted_final_manifest_digest_sha256, "final ordinal-3 Manifest"),
        (admitted_ordinal3_artifact_sha256, "Ordinal-3 SQL artifact"),
    )
    for value, label in separately_admitted:
        if type(value) is not str or HEX64.fullmatch(value) is None:
            raise FingerprintRejected(f"Invalid separately admitted {label} digest")
    for value in (
        admitted_ordinal1_operation_timestamp_utc,
        admitted_ordinal2_operation_timestamp_utc,
        admitted_operation_timestamp_utc,
    ):
        _validate_utc_timestamp(value)

    if (
        type(ordinal1_operational_fields) is not Ordinal1Admission
        or ordinal1_operational_fields._seal is not _ORDINAL1_ADMISSION_SEAL
        or ordinal1_operational_fields.fingerprint_sha256
        != ordinal1_operational_fields.get("post_fingerprint_sha256")
    ):
        raise FingerprintRejected("Ordinal-1 evidence was not emitted by the strict postflight collector")
    if ordinal1_operational_fields.get("manifest_digest_sha256") != admitted_ordinal1_manifest_digest_sha256:
        raise FingerprintRejected("Ordinal-1 evidence differs from separately admitted Manifest digest")
    if ordinal1_operational_fields.get("operation_timestamp_utc") != admitted_ordinal1_operation_timestamp_utc:
        raise FingerprintRejected("Ordinal-1 evidence differs from separately admitted operation timestamp")

    ordinal2_keys = {
        "pre_fingerprint_sha256", "post_fingerprint_sha256",
        "manifest_digest_sha256", "operation_timestamp_utc",
    }
    ordinal3_keys = ordinal2_keys
    for fields, label in (
        (ordinal2_operational_fields, "Ordinal-2"),
        (ordinal3_operational_fields, "Ordinal-3"),
    ):
        if type(fields) is not dict or set(fields) != (ordinal2_keys if label == "Ordinal-2" else ordinal3_keys):
            raise FingerprintRejected(f"{label} operational evidence key set mismatch")
        for key in ("pre_fingerprint_sha256", "post_fingerprint_sha256", "manifest_digest_sha256"):
            if type(fields[key]) is not str or HEX64.fullmatch(fields[key]) is None:
                raise FingerprintRejected(f"Invalid {label} operational digest: {key}")
        _validate_utc_timestamp(fields["operation_timestamp_utc"])

    if ordinal2_operational_fields["manifest_digest_sha256"] != admitted_ordinal2_manifest_digest_sha256:
        raise FingerprintRejected("Ordinal-2 evidence differs from separately admitted Manifest digest")
    if ordinal2_operational_fields["operation_timestamp_utc"] != admitted_ordinal2_operation_timestamp_utc:
        raise FingerprintRejected("Ordinal-2 timestamp differs from separately admitted operation timestamp")
    if ordinal3_operational_fields["manifest_digest_sha256"] != admitted_final_manifest_digest_sha256:
        raise FingerprintRejected("Ordinal-3 evidence differs from separately admitted final Manifest digest")
    if ordinal3_operational_fields["operation_timestamp_utc"] != admitted_operation_timestamp_utc:
        raise FingerprintRejected("Ordinal-3 timestamp differs from separately admitted operation timestamp")
    if ordinal2_operational_fields["pre_fingerprint_sha256"] != ordinal1_operational_fields.get("post_fingerprint_sha256"):
        raise FingerprintRejected("Ordinal-2 pre-fingerprint does not bind admitted Ordinal-1 postflight")
    if ordinal3_operational_fields["pre_fingerprint_sha256"] != ordinal2_operational_fields["post_fingerprint_sha256"]:
        raise FingerprintRejected("Ordinal-3 pre-fingerprint does not bind admitted Ordinal-2 post-fingerprint")
    if ordinal3_operational_fields["post_fingerprint_sha256"] != phase_a_candidate["fingerprint_sha256"]:
        raise FingerprintRejected("Ordinal-3 ledger post-fingerprint differs from Phase-A candidate")

    ledger = _fetch_rows(
        connection,
        "SELECT lineage_id, ordinal, artifact_id, artifact_sha256, predecessor_ordinal, "
        "predecessor_artifact_id, predecessor_artifact_sha256, pre_fingerprint_sha256, "
        "post_fingerprint_sha256, applied_at_utc, manifest_digest_sha256 "
        "FROM main.c1_migration_ledger ORDER BY ordinal",
    )
    if len(ledger) != 3:
        raise FingerprintRejected("Phase B requires exactly three physical ledger rows")
    expected_ordinal2 = (
        LINEAGE_ID, 2, ORDINAL_2_ARTIFACT_ID, ORDINAL_2_ARTIFACT_SHA256,
        1, ORDINAL_1_ARTIFACT_ID, ORDINAL_1_ARTIFACT_SHA256,
        ordinal2_operational_fields["pre_fingerprint_sha256"],
        ordinal2_operational_fields["post_fingerprint_sha256"],
        ordinal2_operational_fields["operation_timestamp_utc"],
        ordinal2_operational_fields["manifest_digest_sha256"],
    )
    expected_ordinal3 = (
        LINEAGE_ID, 3, ORDINAL_3_ARTIFACT_ID, admitted_ordinal3_artifact_sha256,
        2, ORDINAL_2_ARTIFACT_ID, ORDINAL_2_ARTIFACT_SHA256,
        ordinal3_operational_fields["pre_fingerprint_sha256"],
        ordinal3_operational_fields["post_fingerprint_sha256"],
        ordinal3_operational_fields["operation_timestamp_utc"],
        ordinal3_operational_fields["manifest_digest_sha256"],
    )
    if ledger[1] != expected_ordinal2:
        raise FingerprintRejected("Ordinal-2 ledger identity or excluded operational fields mismatch")
    if ledger[2] != expected_ordinal3:
        raise FingerprintRejected("Ordinal-3 ledger identity or excluded operational fields mismatch")

    _validate_operational_exclusions(
        connection, ordinal1_operational_fields, allow_committed_ordinal3=True
    )
    metadata = ordinal3_committed_metadata_inventory(
        connection,
        expected_installation_id=admitted_installation_id,
        expected_database_created_at_utc=admitted_database_created_at_utc,
    )
    schema_active = ordinal3_candidate_schema_and_active_inventory(
        connection, expected_physical_user_version=3
    )
    source_rows = _fetch_rows(
        connection,
        "SELECT inventory_id, source_object_name, source_object_type, "
        "source_schema_sql_sha256, row_count, typed_content_digest_sha256, "
        "inventory_format_version, inventory_digest_sha256 FROM main.c1_source_inventory",
    )
    if source_rows:
        raise FingerprintRejected("Fresh-empty ORDINAL_3_POST requires empty source inventory")
    source_digest = _digest("CLEA-SQLITE-SOURCE-INVENTORY", _counted([]))
    disposition_rows = _fetch_rows(
        connection,
        "SELECT disposition, inventory_digest_sha256, baseline_id, contract_version "
        "FROM main.c1_source_disposition",
    )
    if disposition_rows != [(
        "NO_LEGACY_SOURCE", EXPECTED_EMPTY_SOURCE_INVENTORY_DIGEST,
        "c1-fresh-empty-sqlite-utf8-v1", "clea-source-disposition/1",
    )]:
        raise FingerprintRejected("ORDINAL_3_POST source disposition is not the admitted empty baseline")

    envelope = {
        "active_inventory_sha256": schema_active["active_inventory_sha256"],
        "active_business_table_count_decimal": "21",
        "database_encoding": "UTF-8",
        "envelope_version": ENVELOPE_VERSION,
        "integrity_results": {"foreign_key_check": "PASS", "quick_check": "ok"},
        "ledger_projection_sha256": metadata["ledger_projection_sha256"],
        "lineage_id": LINEAGE_ID,
        "metadata_inventory_sha256": metadata["metadata_inventory_sha256"],
        "ordinal_decimal": "3",
        "profile_id": ORDINAL_3_PROFILE_ID,
        "schema_inventory_sha256": schema_active["schema_inventory_sha256"],
        "scope": SCOPE_ORDINAL_3_POST,
        "source_disposition": "NO_LEGACY_SOURCE",
        "source_inventory_sha256": source_digest.hex(),
        "user_version_decimal": "3",
    }
    expected_keys = {
        "active_inventory_sha256", "active_business_table_count_decimal",
        "database_encoding", "envelope_version", "integrity_results",
        "ledger_projection_sha256", "lineage_id", "metadata_inventory_sha256",
        "ordinal_decimal", "profile_id", "schema_inventory_sha256", "scope",
        "source_disposition", "source_inventory_sha256", "user_version_decimal",
    }
    if set(envelope) != expected_keys:
        raise FingerprintRejected("ORDINAL_3_POST envelope key set mismatch")
    if metadata["ledger_projection_sha256"] != metadata["component_table_digests"]["c1_migration_ledger"]:
        raise FingerprintRejected("Phase-B ledger projection digest mismatch")
    canonical = rfc8785.dumps(envelope)
    if canonical != phase_a_candidate["canonical_envelope_bytes"]:
        raise FingerprintRejected("Phase-B canonical envelope bytes differ from Phase A")
    fingerprint = _digest("CLEA-SQLITE-SEMANTIC-FINGERPRINT", canonical)
    if fingerprint.hex() != phase_a_candidate["fingerprint_sha256"]:
        raise FingerprintRejected("Phase-B semantic fingerprint differs from Phase A")
    if fingerprint.hex() != ordinal3_operational_fields["post_fingerprint_sha256"]:
        raise FingerprintRejected("Phase-B fingerprint differs from committed Ordinal-3 ledger post-fingerprint")

    return {
        "envelope": envelope,
        "canonical_envelope_bytes": canonical,
        "fingerprint_sha256": fingerprint.hex(),
        "metadata_inventory": metadata,
        "schema_and_active_inventory": schema_active,
        "component_digests": {
            "active_inventory_sha256": schema_active["active_inventory_sha256"],
            "ledger_projection_sha256": metadata["ledger_projection_sha256"],
            "metadata_inventory_sha256": metadata["metadata_inventory_sha256"],
            "schema_inventory_sha256": schema_active["schema_inventory_sha256"],
            "source_inventory_sha256": source_digest.hex(),
        },
        "physical_user_version": "3",
        "acceptance": "PHASE_B_REPRODUCED",
    }
