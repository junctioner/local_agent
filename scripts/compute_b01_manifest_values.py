#!/usr/bin/env python3
"""Compute candidate v0001 Manifest checksum and target Schema Fingerprint."""
from __future__ import annotations

import hashlib
import sqlite3
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from host.clea_host.infrastructure.schema_fingerprint import fingerprint_connection

DDL_PATH = ROOT / "docs" / "design" / "clea-v1" / "database" / "v0001.sql"


def execute_sql_file(connection: sqlite3.Connection, path: Path) -> None:
    statement = ""
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            candidate = statement.strip()
            if candidate:
                connection.execute(candidate)
            statement = ""
    if statement.strip():
        raise RuntimeError("candidate DDL ends with an incomplete SQL statement")


def canonical_artifact_bytes(path: Path) -> bytes:
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise RuntimeError("migration artifact must not contain a UTF-8 BOM")
    text = raw.decode("utf-8", errors="strict")
    return text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")


def main() -> int:
    artifact_bytes = canonical_artifact_bytes(DDL_PATH)
    checksum = hashlib.sha256(artifact_bytes).hexdigest()

    connection = sqlite3.connect(":memory:", isolation_level=None)
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise RuntimeError("foreign_keys failed to enable")
        execute_sql_file(connection, DDL_PATH)

        fingerprint = fingerprint_connection(connection)
        tables = connection.execute(
            "SELECT count(*) FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchone()[0]
        indexes = connection.execute(
            "SELECT count(*) FROM sqlite_schema WHERE type='index' AND name NOT LIKE 'sqlite_%'"
        ).fetchone()[0]
        triggers = connection.execute(
            "SELECT count(*) FROM sqlite_schema WHERE type='trigger'"
        ).fetchone()[0]
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        foreign_key_rows = connection.execute("PRAGMA foreign_key_check").fetchall()

        if (tables, indexes, triggers) != (15, 25, 65):
            raise AssertionError(
                f"unexpected schema catalog counts: tables={tables}, indexes={indexes}, triggers={triggers}"
            )
        if integrity != "ok" or foreign_key_rows:
            raise AssertionError(
                f"schema verification failed: integrity={integrity}, foreign_keys={foreign_key_rows}"
            )

        print(f"SQLite runtime: {sqlite3.sqlite_version}")
        print(f"v0001 canonical artifact SHA-256: {checksum}")
        print(f"v0001 target Schema Fingerprint: {fingerprint}")
        print(f"Catalog: tables={tables}, explicit_indexes={indexes}, triggers={triggers}")
        print("integrity_check=ok; foreign_key_check=empty")
    finally:
        connection.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
