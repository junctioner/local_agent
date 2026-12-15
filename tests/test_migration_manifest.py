"""Strict validation tests for the candidate CLEA migration Manifest."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from host.clea_host.infrastructure.migration_manifest import (
    EMPTY_SCHEMA_FINGERPRINT,
    MigrationManifest,
    MigrationManifestError,
    canonical_migration_bytes,
)


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "host" / "clea_host" / "infrastructure" / "migrations" / "manifest-v1.json"


class MigrationManifestTests(unittest.TestCase):
    def test_mm_01_committed_manifest_loads_and_verifies_artifact(self) -> None:
        manifest = MigrationManifest.load(MANIFEST_PATH, repository_root=ROOT)
        self.assertEqual(manifest.baseline_id, "clea-v1")
        self.assertEqual(manifest.minimum_sqlite_version, (3, 37, 0))
        self.assertEqual(len(manifest.migrations), 1)
        entry = manifest.migration(1)
        self.assertEqual(entry.name, "v0001")
        self.assertEqual(entry.source_schema_kind, "empty/v0")
        self.assertEqual(entry.target_schema_kind, "clea/v1")
        self.assertEqual(entry.source_schema_fingerprint, EMPTY_SCHEMA_FINGERPRINT)
        self.assertEqual(
            hashlib.sha256(entry.artifact_bytes).hexdigest(),
            entry.checksum_sha256,
        )

    def test_mm_02_rejects_duplicate_json_keys(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "v0001.sql"
            artifact.write_text("CREATE TABLE t(id INTEGER);\n", encoding="utf-8")
            checksum = hashlib.sha256(canonical_migration_bytes(artifact)).hexdigest()
            document = _valid_document("v0001.sql", checksum)
            text = json.dumps(document, separators=(",", ":"))
            text = text.replace('"manifest_version":1', '"manifest_version":1,"manifest_version":1')
            path = root / "manifest.json"
            path.write_text(text, encoding="utf-8")
            with self.assertRaisesRegex(MigrationManifestError, "duplicate"):
                MigrationManifest.load(path, repository_root=root)

    def test_mm_03_rejects_unknown_manifest_keys(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory), extra={"unexpected": True})
            with self.assertRaisesRegex(MigrationManifestError, "keys mismatch"):
                MigrationManifest.load(path, repository_root=root)

    def test_mm_04_rejects_non_contiguous_versions(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            document = json.loads(path.read_text(encoding="utf-8"))
            document["migrations"][0]["version"] = 2
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(MigrationManifestError, "contiguous"):
                MigrationManifest.load(path, repository_root=root)

    def test_mm_05_rejects_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            document = json.loads(path.read_text(encoding="utf-8"))
            document["migrations"][0]["artifact_path"] = "../outside.sql"
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(MigrationManifestError, "safe repository-relative"):
                MigrationManifest.load(path, repository_root=root)

    def test_mm_06_rejects_artifact_checksum_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            artifact = root / "v0001.sql"
            artifact.write_text("CREATE TABLE changed(id INTEGER);\n", encoding="utf-8")
            with self.assertRaisesRegex(MigrationManifestError, "checksum mismatch"):
                MigrationManifest.load(path, repository_root=root)

    def test_mm_07_rejects_noncanonical_digest_shape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            document = json.loads(path.read_text(encoding="utf-8"))
            document["migrations"][0]["checksum_sha256"] = "A" * 64
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(MigrationManifestError, "lowercase hexadecimal"):
                MigrationManifest.load(path, repository_root=root)

    def test_mm_08_rejects_wrong_empty_source_fingerprint(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            document = json.loads(path.read_text(encoding="utf-8"))
            document["migrations"][0]["source_schema_fingerprint"] = "1" * 64
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(MigrationManifestError, "empty-schema vector"):
                MigrationManifest.load(path, repository_root=root)

    def test_mm_09_rejects_noncanonical_artifact_bom(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "v0001.sql"
            artifact.write_bytes(b"\xef\xbb\xbfCREATE TABLE t(id INTEGER);\n")
            checksum = hashlib.sha256(b"CREATE TABLE t(id INTEGER);\n").hexdigest()
            document = _valid_document("v0001.sql", checksum)
            path = root / "manifest.json"
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(MigrationManifestError, "BOM"):
                MigrationManifest.load(path, repository_root=root)


def _valid_document(artifact_path: str, checksum: str) -> dict:
    return {
        "manifest_version": 1,
        "baseline_id": "clea-v1",
        "minimum_sqlite_version": "3.37.0",
        "schema_fingerprint_algorithm": "clea-sqlite-schema-fingerprint/v1",
        "artifact_checksum_profile": "clea-sql-migration-bytes/v1",
        "migrations": [
            {
                "version": 1,
                "name": "v0001",
                "artifact_path": artifact_path,
                "checksum_sha256": checksum,
                "source_schema_kind": "empty/v0",
                "source_schema_fingerprint": EMPTY_SCHEMA_FINGERPRINT,
                "target_schema_kind": "clea/v1",
                "target_schema_fingerprint": "2" * 64,
            }
        ],
    }


def _write_fixture(root: Path, *, extra: dict | None = None) -> tuple[Path, Path]:
    artifact = root / "v0001.sql"
    artifact.write_text("CREATE TABLE t(id INTEGER);\n", encoding="utf-8")
    checksum = hashlib.sha256(canonical_migration_bytes(artifact)).hexdigest()
    document = _valid_document("v0001.sql", checksum)
    if extra:
        document.update(extra)
    path = root / "manifest.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path, root


if __name__ == "__main__":
    unittest.main(verbosity=2)
