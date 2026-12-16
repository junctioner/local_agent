"""Create same-chain C1 ordinal-1/2/3 SQLite fixture snapshots.

This is a one-shot custody bootstrap, not a production migration command.
It requires the exact SQLite 3.37.0 runtime and refuses to overwrite any
existing output. The generated package is initially a candidate package;
its files become canonical only after independent Oracle admission and
committing the raw files plus manifest to the repository.
"""
from __future__ import annotations

import hashlib
import json
import platform
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
TESTS = ROOT / "tests"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))

from host.clea_host.infrastructure.c1_ordinal1_runner import apply_ordinal1
from host.clea_host.infrastructure.c1_ordinal2_runner import apply_ordinal2
from host.clea_host.infrastructure.c1_ordinal3_runner import apply_ordinal3
from test_c1_ordinal2_runner import (
    ORDINAL_1_ARTIFACT_ID,
    ORDINAL_2_ARTIFACT_ID,
    ORDINAL_3_ARTIFACT_ID,
    SQL1,
    SQL2,
    SQL3,
    Ordinal2RunnerAcceptanceTests,
)


EXPECTED_SQLITE = (3, 37, 0)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_evidence(path: Path, state: str) -> dict[str, Any]:
    raw = path.read_bytes()
    connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    try:
        connection.execute("PRAGMA query_only=ON")
        if connection.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise RuntimeError(f"{state}: quick_check failed")
        if connection.execute("PRAGMA foreign_key_check").fetchall():
            raise RuntimeError(f"{state}: foreign_key_check failed")
        version = connection.execute("SELECT sqlite_version()").fetchone()[0]
        source_id = connection.execute("SELECT sqlite_source_id()").fetchone()[0]
        user_version = connection.execute("PRAGMA user_version").fetchone()[0]
        encoding = connection.execute("PRAGMA encoding").fetchone()[0]
        compile_options = sorted(
            row[0] for row in connection.execute("PRAGMA compile_options")
        )
    finally:
        connection.close()
    if version != "3.37.0":
        raise RuntimeError(f"{state}: unexpected SQLite runtime {version}")
    return {
        "state": state,
        "path": path.name,
        "byte_length": len(raw),
        "raw_sha256": sha256(raw),
        "sqlite_version": version,
        "sqlite_source_id": source_id,
        "sqlite_compile_options": compile_options,
        "database_encoding": encoding,
        "pragma_user_version": user_version,
    }


def snapshot(source: Path, target: Path) -> None:
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite fixture: {target}")
    shutil.copyfile(source, target)
    for suffix in ("-wal", "-shm", "-journal"):
        if Path(str(source) + suffix).exists():
            target.unlink(missing_ok=True)
            raise RuntimeError(f"Source database has an uncheckpointed sidecar: {suffix}")


def create_package(output: Path) -> dict[str, Any]:
    if sqlite3.sqlite_version_info != EXPECTED_SQLITE:
        raise RuntimeError(
            f"Exact SQLite 3.37.0 required; found {sqlite3.sqlite_version}"
        )
    output = output.expanduser().resolve()
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"Output directory must be absent or empty: {output}")
    output.mkdir(parents=True, exist_ok=True)

    manifest_bytes = Ordinal2RunnerAcceptanceTests()._build_manifest()
    database = output / "migration-chain-working.sqlite"
    if database.exists():
        raise FileExistsError(f"Refusing to overwrite working database: {database}")

    ordinal1 = apply_ordinal1(
        database,
        manifest_bytes=manifest_bytes,
        sql_artifact_bytes=SQL1,
        ordinal2_artifact_bytes=SQL2,
        ordinal3_artifact_bytes=SQL3,
        disposable_acceptance=True,
    )
    if ordinal1.get("status") != "accepted":
        raise RuntimeError("Ordinal-1 runner did not return accepted status")
    snapshot(database, output / "ordinal-1-post.sqlite")

    ordinal2 = apply_ordinal2(
        database,
        ordinal1_result=ordinal1,
        manifest_bytes=manifest_bytes,
        ordinal1_artifact_bytes=SQL1,
        sql_artifact_bytes=SQL2,
        ordinal3_artifact_bytes=SQL3,
        disposable_acceptance=True,
    )
    if ordinal2.get("status") != "accepted":
        raise RuntimeError("Ordinal-2 runner did not return accepted status")
    snapshot(database, output / "ordinal-2-post.sqlite")

    ordinal3 = apply_ordinal3(
        database,
        ordinal2_result=ordinal2,
        manifest_bytes=manifest_bytes,
        ordinal1_artifact_bytes=SQL1,
        ordinal2_artifact_bytes=SQL2,
        sql_artifact_bytes=SQL3,
        disposable_acceptance=True,
    )
    if ordinal3.get("status") != "accepted":
        raise RuntimeError("Ordinal-3 runner did not return accepted status")
    snapshot(database, output / "ordinal-3-post.sqlite")

    fixtures = [
        file_evidence(output / "ordinal-1-post.sqlite", "ORDINAL_1_POST"),
        file_evidence(output / "ordinal-2-post.sqlite", "ORDINAL_2_POST"),
        file_evidence(output / "ordinal-3-post.sqlite", "ORDINAL_3_POST"),
    ]
    manifest = {
        "format": "clea-c1-canonical-fixture-custody/1",
        "package_status": "CANDIDATE_PENDING_INDEPENDENT_ORACLE_ADMISSION",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        ).replace("+00:00", "Z"),
        "repository_commit": None,
        "sqlite_runtime": {
            "version": sqlite3.sqlite_version,
            "source_id": fixtures[0]["sqlite_source_id"],
            "compile_options": fixtures[0]["sqlite_compile_options"],
        },
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "manifest_input_sha256": sha256(manifest_bytes),
        "migration_artifacts": [
            {"ordinal": 1, "artifact_id": ORDINAL_1_ARTIFACT_ID,
             "byte_length": len(SQL1), "raw_sha256": sha256(SQL1)},
            {"ordinal": 2, "artifact_id": ORDINAL_2_ARTIFACT_ID,
             "byte_length": len(SQL2), "raw_sha256": sha256(SQL2)},
            {"ordinal": 3, "artifact_id": ORDINAL_3_ARTIFACT_ID,
             "byte_length": len(SQL3), "raw_sha256": sha256(SQL3)},
        ],
        "fixtures": fixtures,
        "notes": [
            "All three snapshots are copied from one sequential ordinal-1/2/3 migration chain.",
            "Raw file hashes identify bytes; they are not semantic fingerprints.",
            "This package is not canonical until independent Oracle admission succeeds.",
            "Fixture-specific expected outputs are intentionally not generated here.",
        ],
    }
    manifest_path = output / "canonical-fixture-manifest.json"
    if manifest_path.exists():
        raise FileExistsError(f"Refusing to overwrite manifest: {manifest_path}")
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    database.unlink(missing_ok=True)
    return manifest


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Create one-chain C1 fixture snapshots using exact SQLite 3.37.0."
    )
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        manifest = create_package(args.output)
    except Exception as exc:
        parser.exit(2, f"ERROR: {type(exc).__name__}: {exc}\n")
    print(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
