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
