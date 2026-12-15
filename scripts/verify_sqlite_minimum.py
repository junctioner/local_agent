#!/usr/bin/env python3
"""Verify the candidate Fresh Init DDL with the exact SQLite 3.37.0 DLL.

This is a CI-only compatibility probe. It creates a temporary empty database,
executes the candidate schema DDL through SQLite's C API, and checks catalog
counts plus SQLite integrity/foreign-key results. It never opens a user DB.
"""
from __future__ import annotations

import argparse
import ctypes
import tempfile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from host.clea_host.infrastructure.schema_fingerprint import fingerprint_objects


SQLITE_OK = 0
SQLITE_ROW = 100
SQLITE_DONE = 101


class SQLiteApi:
    def __init__(self, dll_path: Path) -> None:
        self.lib = ctypes.CDLL(str(dll_path.resolve()))
        self.lib.sqlite3_open.argtypes = [ctypes.c_char_p, ctypes.POINTER(ctypes.c_void_p)]
        self.lib.sqlite3_open.restype = ctypes.c_int
        self.lib.sqlite3_close.argtypes = [ctypes.c_void_p]
        self.lib.sqlite3_close.restype = ctypes.c_int
        self.lib.sqlite3_errmsg.argtypes = [ctypes.c_void_p]
        self.lib.sqlite3_errmsg.restype = ctypes.c_char_p
        self.lib.sqlite3_exec.argtypes = [
            ctypes.c_void_p,
            ctypes.c_char_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_char_p),
        ]
        self.lib.sqlite3_exec.restype = ctypes.c_int
        self.lib.sqlite3_free.argtypes = [ctypes.c_void_p]
        self.lib.sqlite3_free.restype = None
        self.lib.sqlite3_prepare_v2.argtypes = [
            ctypes.c_void_p,
            ctypes.c_char_p,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.POINTER(ctypes.c_char_p),
        ]
        self.lib.sqlite3_prepare_v2.restype = ctypes.c_int
        self.lib.sqlite3_step.argtypes = [ctypes.c_void_p]
        self.lib.sqlite3_step.restype = ctypes.c_int
        self.lib.sqlite3_column_count.argtypes = [ctypes.c_void_p]
        self.lib.sqlite3_column_count.restype = ctypes.c_int
        self.lib.sqlite3_column_text.argtypes = [ctypes.c_void_p, ctypes.c_int]
        self.lib.sqlite3_column_text.restype = ctypes.c_char_p
        self.lib.sqlite3_finalize.argtypes = [ctypes.c_void_p]
        self.lib.sqlite3_finalize.restype = ctypes.c_int

    def open(self, filename: Path) -> ctypes.c_void_p:
        db = ctypes.c_void_p()
        rc = self.lib.sqlite3_open(str(filename).encode("utf-8"), ctypes.byref(db))
        if rc != SQLITE_OK:
            message = self.error(db)
            if db:
                self.lib.sqlite3_close(db)
            raise RuntimeError(f"sqlite3_open failed ({rc}): {message}")
        return db

    def error(self, db: ctypes.c_void_p) -> str:
        raw = self.lib.sqlite3_errmsg(db)
        return raw.decode("utf-8", errors="replace") if raw else "unknown SQLite error"

    def execute(self, db: ctypes.c_void_p, sql: str) -> None:
        error_message = ctypes.c_char_p()
        rc = self.lib.sqlite3_exec(
            db, sql.encode("utf-8"), None, None, ctypes.byref(error_message)
        )
        if rc != SQLITE_OK:
            detail = (
                error_message.value.decode("utf-8", errors="replace")
                if error_message.value
                else self.error(db)
            )
            if error_message:
                self.lib.sqlite3_free(error_message)
            raise RuntimeError(f"sqlite3_exec failed ({rc}): {detail}")

    def rows(self, db: ctypes.c_void_p, sql: str) -> list[tuple[str | None, ...]]:
        statement = ctypes.c_void_p()
        tail = ctypes.c_char_p()
        rc = self.lib.sqlite3_prepare_v2(
            db, sql.encode("utf-8"), -1, ctypes.byref(statement), ctypes.byref(tail)
        )
        if rc != SQLITE_OK:
            raise RuntimeError(f"sqlite3_prepare_v2 failed ({rc}): {self.error(db)}")
        result: list[tuple[str | None, ...]] = []
        try:
            while True:
                rc = self.lib.sqlite3_step(statement)
                if rc == SQLITE_DONE:
                    break
                if rc != SQLITE_ROW:
                    raise RuntimeError(f"sqlite3_step failed ({rc}): {self.error(db)}")
                # SQLite's column_text converts numeric values to their text form.
                row: list[str | None] = []
                for index in range(self.lib.sqlite3_column_count(statement)):
                    value = self.lib.sqlite3_column_text(statement, index)
                    row.append(
                        value.decode("utf-8", errors="replace") if value is not None else None
                    )
                result.append(tuple(row))
        finally:
            self.lib.sqlite3_finalize(statement)
        return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sqlite-dll", required=True, type=Path)
    parser.add_argument("--ddl", required=True, type=Path)
    args = parser.parse_args()

    ddl = args.ddl.read_text(encoding="utf-8")
    api = SQLiteApi(args.sqlite_dll)
    with tempfile.TemporaryDirectory(prefix="clea-sqlite-3370-") as directory:
        db_path = Path(directory) / "candidate.sqlite3"
        db = api.open(db_path)
        try:
            api.execute(db, "PRAGMA foreign_keys=ON;")
            api.execute(db, ddl)

            version = api.rows(db, "SELECT sqlite_version();")[0][0]
            if version != "3.37.0":
                raise AssertionError(f"expected SQLite 3.37.0, got {version}")

            expected = {
                "tables": 15,
                "indexes": 25,
                "triggers": 65,
            }
            queries = {
                "tables": "SELECT count(*) FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%';",
                "indexes": "SELECT count(*) FROM sqlite_schema WHERE type='index' AND name NOT LIKE 'sqlite_%';",
                "triggers": "SELECT count(*) FROM sqlite_schema WHERE type='trigger';",
            }
            for label, sql in queries.items():
                actual = int(api.rows(db, sql)[0][0] or "-1")
                if actual != expected[label]:
                    raise AssertionError(
                        f"{label} catalog count mismatch: expected {expected[label]}, got {actual}"
                    )

            schema_rows = api.rows(db, "SELECT type, name, tbl_name, sql FROM sqlite_schema;")
            fingerprint = fingerprint_objects(
                {
                    "type": row[0],
                    "name": row[1],
                    "tbl_name": row[2],
                    "sql": row[3],
                }
                for row in schema_rows
            )

            integrity = api.rows(db, "PRAGMA integrity_check;")
            if integrity != [("ok",)]:
                raise AssertionError(f"integrity_check failed: {integrity}")

            foreign_key_violations = api.rows(db, "PRAGMA foreign_key_check;")
            if foreign_key_violations:
                raise AssertionError(
                    f"foreign_key_check returned violations: {foreign_key_violations}"
                )

            print(f"SQLite runtime: {version}")
            print("Candidate DDL: executed successfully")
            print(f"v0001 target Schema Fingerprint: {fingerprint}")
            print("User tables: 15; explicit indexes: 25; triggers: 65")
            print("PRAGMA integrity_check: ok")
            print("PRAGMA foreign_key_check: no violations")
            print("Scope: temporary CI database only; no production/user database accessed.")
        finally:
            api.lib.sqlite3_close(db)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
