from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any


BASELINE_ID = "c1-fresh-empty-sqlite-utf8-v1"
EXPECTED_SQLITE_VERSION = (3, 37, 0)
BASELINE_DESCRIPTOR = (
    b'{"baseline_id":"c1-fresh-empty-sqlite-utf8-v1",'
    b'"database_encoding":"UTF-8","foreign_key_check":[],'
    b'"format_version":"clea-c1-empty-baseline-fingerprint/1",'
    b'"pragma_application_id":0,"pragma_user_version":0,'
    b'"quick_check":["ok"],"schema_objects":[]}'
)
EXPECTED_BASELINE_FINGERPRINT = (
    "8238ae3fe9a93fdc835775a54f2a10a3246cd07848358a531eed253cbd93e2db"
)


def _baseline_fingerprint() -> str:
    framed = (
        b"CLEA-C1-EMPTY-BASELINE\x00v1\x00"
        + len(BASELINE_DESCRIPTOR).to_bytes(8, "big")
        + BASELINE_DESCRIPTOR
    )
    return hashlib.sha256(framed).hexdigest()


def inspect_empty_database(connection: sqlite3.Connection) -> dict[str, Any]:
    connection.execute("PRAGMA foreign_keys=ON")
    foreign_keys = connection.execute("PRAGMA foreign_keys").fetchone()[0]
    encoding = connection.execute("PRAGMA encoding").fetchone()[0]
    application_id = connection.execute("PRAGMA application_id").fetchone()[0]
    user_version = connection.execute("PRAGMA user_version").fetchone()[0]
    quick_check = [row[0] for row in connection.execute("PRAGMA quick_check")]
    foreign_key_check = connection.execute("PRAGMA foreign_key_check").fetchall()
    schema_objects = connection.execute(
        "SELECT type, name, tbl_name, sql FROM sqlite_schema "
        "ORDER BY type, name, tbl_name"
    ).fetchall()

    predicates = {
        "foreign_keys_enabled": foreign_keys == 1,
        "database_encoding_utf8": encoding == "UTF-8",
        "application_id_zero": application_id == 0,
        "user_version_zero": user_version == 0,
        "quick_check_ok": quick_check == ["ok"],
        "foreign_key_check_empty": foreign_key_check == [],
        "schema_objects_empty": schema_objects == [],
    }
    failed = [name for name, passed in predicates.items() if not passed]
    if failed:
        raise RuntimeError("Fresh-empty baseline rejected: " + ", ".join(failed))

    source_id = connection.execute("SELECT sqlite_source_id()").fetchone()[0]
    compile_options = sorted(
        row[0] for row in connection.execute("PRAGMA compile_options")
    )
    return {
        "baseline_id": BASELINE_ID,
        "database_encoding": encoding,
        "pragma_application_id": application_id,
        "pragma_user_version": user_version,
        "quick_check": quick_check,
        "foreign_key_check": [],
        "schema_objects": [],
        "sqlite_version": sqlite3.sqlite_version,
        "sqlite_source_id": source_id,
        "sqlite_compile_options": compile_options,
        "baseline_fingerprint_sha256": _baseline_fingerprint(),
    }


def create_fixture(path: Path) -> dict[str, Any]:
    if sqlite3.sqlite_version_info != EXPECTED_SQLITE_VERSION:
        raise RuntimeError(
            "Exact SQLite 3.37.0 is required; found "
            + sqlite3.sqlite_version
            + ". No fixture file was created."
        )
    target = path.expanduser().resolve()
    if target.exists():
        raise FileExistsError(
            f"Refusing to overwrite existing fixture/database: {target}"
        )
    if not target.parent.is_dir():
        raise FileNotFoundError(f"Fixture parent directory does not exist: {target.parent}")

    connection = sqlite3.connect(target)
    try:
        evidence = inspect_empty_database(connection)
    finally:
        connection.close()

    raw = target.read_bytes()
    evidence.update(
        {
            "fixture_path": str(target),
            "fixture_byte_length": len(raw),
            "fixture_sha256": hashlib.sha256(raw).hexdigest(),
            "python_version": sys.version.split()[0],
        }
    )
    if evidence["baseline_fingerprint_sha256"] != EXPECTED_BASELINE_FINGERPRINT:
        raise AssertionError("Frozen baseline fingerprint implementation mismatch")
    return evidence


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create a new C1 fresh-empty fixture using exact SQLite 3.37.0."
    )
    parser.add_argument("path", type=Path, help="new fixture path; must not exist")
    args = parser.parse_args()
    try:
        evidence = create_fixture(args.path)
    except Exception as exc:
        parser.exit(2, f"ERROR: {exc}\n")
    print(json.dumps(evidence, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
