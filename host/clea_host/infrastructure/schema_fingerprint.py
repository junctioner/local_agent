"""CLEA v1 SQLite Schema Fingerprint v1.

This module is deliberately limited to deterministic schema hashing. It does not
initialize databases, apply migrations, or decide whether a database is trusted.
"""
from __future__ import annotations

import hashlib
import sqlite3
from collections.abc import Iterable, Mapping
from typing import Any

import rfc8785

ALGORITHM = "clea-sqlite-schema-fingerprint/v1"
_HEX_LENGTH = 64


def _normalize_sql(sql: str) -> str:
    """Apply only the v1 newline and outer-whitespace normalization."""
    return sql.replace("\r\n", "\n").replace("\r", "\n").strip()


def _utf8_key(value: str) -> bytes:
    return value.encode("utf-8", errors="strict")


def canonical_schema_bytes(
    objects: Iterable[Mapping[str, Any]],
) -> bytes:
    """Return RFC 8785 bytes for normalized, filtered, sorted schema objects."""
    normalized: list[dict[str, str]] = []
    for item in objects:
        try:
            object_type = item["type"]
            name = item["name"]
            table_name = item["tbl_name"]
            sql = item["sql"]
        except (KeyError, TypeError) as exc:
            raise ValueError("schema object must contain type, name, tbl_name, sql") from exc

        if not all(isinstance(value, str) for value in (object_type, name, table_name)):
            raise ValueError("schema object identifiers must be strings")
        if name.startswith("sqlite_") or sql is None:
            continue
        if not isinstance(sql, str):
            raise ValueError("schema SQL must be a string or null")

        normalized.append({
            "type": object_type,
            "name": name,
            "tbl_name": table_name,
            "sql": _normalize_sql(sql),
        })

    normalized.sort(key=lambda obj: (
        _utf8_key(obj["type"]),
        _utf8_key(obj["name"]),
        _utf8_key(obj["tbl_name"]),
    ))
    return rfc8785.dumps({"algorithm": ALGORITHM, "objects": normalized})


def fingerprint_objects(objects: Iterable[Mapping[str, Any]]) -> str:
    """Compute the lowercase SHA-256 fingerprint for supplied schema objects."""
    return hashlib.sha256(canonical_schema_bytes(objects)).hexdigest()


def fingerprint_connection(connection: sqlite3.Connection) -> str:
    """Compute a fingerprint from the live connection's sqlite_schema catalog."""
    if not isinstance(connection, sqlite3.Connection):
        raise TypeError("connection must be sqlite3.Connection")
    rows = connection.execute(
        "SELECT type, name, tbl_name, sql FROM sqlite_schema"
    ).fetchall()
    return fingerprint_objects(
        {
            "type": row[0],
            "name": row[1],
            "tbl_name": row[2],
            "sql": row[3],
        }
        for row in rows
    )


def is_fingerprint(value: str) -> bool:
    """Return whether value is exactly a lowercase 64-character SHA-256 hex."""
    return (
        isinstance(value, str)
        and len(value) == _HEX_LENGTH
        and all(character in "0123456789abcdef" for character in value)
    )
