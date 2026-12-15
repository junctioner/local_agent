"""Strict validation tests for the WP02 source-profile MigrationManifest v2."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from host.clea_host.infrastructure.migration_manifest import (
    ARTIFACT_CHECKSUM_PROFILE,
    EMPTY_SCHEMA_FINGERPRINT,
    SCHEMA_FINGERPRINT_ALGORITHM,
)
from host.clea_host.infrastructure.wp02_migration_manifest import (
    WP02MigrationManifest,
    WP02MigrationManifestError,
)

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "host" / "clea_host" / "infrastructure" / "migrations" / "manifest-wp02-candidate-v2.json"


class WP02MigrationManifestTests(unittest.TestCase):
    def test_committed_fresh_profile_loads_and_verifies_six_artifacts(self) -> None:
        manifest = WP02MigrationManifest.load(MANIFEST, repository_root=ROOT)
        self.assertEqual(manifest.baseline_id, "clea-wp02-v1")
        self.assertEqual(manifest.minimum_sqlite_version, (3, 37, 0))
        self.assertEqual(len(manifest.profiles), 1)
        profile = manifest.select_profile("empty/v0", EMPTY_SCHEMA_FINGERPRINT)
        self.assertEqual(profile.profile_id, "wp02_fresh_empty_v0")
        self.assertEqual(profile.foreign_key_check_valid_from_version, 4)
        self.assertEqual(len(profile.migrations), 6)
        self.assertEqual(
            profile.migration(1).parameter_names,
            ("installation_id", "database_created_at_utc", "applied_at_utc"),
        )
        self.assertEqual(profile.migration(6).target_schema_fingerprint,
                         "be0cfcd131a70a47fb21d1b4d7222920ab47d25fd51d57c8ab13b046e4472779")
        for entry in profile.migrations:
            self.assertEqual(
                hashlib.sha256(entry.artifact_bytes).hexdigest(),
                entry.checksum_sha256,
            )

    def test_loader_rejects_any_additional_source_profile(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            document = json.loads(path.read_text(encoding="utf-8"))
            duplicate = json.loads(json.dumps(document["profiles"][0]))
            duplicate["profile_id"] = "another_profile"
            document["profiles"].append(duplicate)
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(WP02MigrationManifestError, "exactly one empty/v0"):
                WP02MigrationManifest.load(path, repository_root=root)

    def test_loader_rejects_legacy_source_kind(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            document = json.loads(path.read_text(encoding="utf-8"))
            profile = document["profiles"][0]
            profile["source_schema_kind"] = "legacy_taskstore/v0"
            profile["source_schema_fingerprint"] = (
                "a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5"
            )
            profile["migrations"][0]["source_schema_kind"] = "legacy_taskstore/v0"
            profile["migrations"][0]["source_schema_fingerprint"] = profile["source_schema_fingerprint"]
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(WP02MigrationManifestError, "not a supported WP02 schema kind"):
                WP02MigrationManifest.load(path, repository_root=root)

    def test_rejects_unknown_source_profile(self) -> None:
        manifest = WP02MigrationManifest.load(MANIFEST, repository_root=ROOT)
        with self.assertRaisesRegex(WP02MigrationManifestError, "no unique WP02 profile"):
            manifest.select_profile("legacy_taskstore/v0", "a5b0" + "0" * 60)

    def test_rejects_duplicate_json_keys(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            raw = path.read_text(encoding="utf-8")
            raw = raw.replace(
                '"manifest_version": 2,',
                '"manifest_version": 2, "manifest_version": 2,',
                1,
            )
            path.write_text(raw, encoding="utf-8")
            with self.assertRaisesRegex(WP02MigrationManifestError, "duplicate"):
                WP02MigrationManifest.load(path, repository_root=root)

    def test_rejects_unknown_manifest_keys(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            document = json.loads(path.read_text(encoding="utf-8"))
            document["unexpected"] = True
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(WP02MigrationManifestError, "keys mismatch"):
                WP02MigrationManifest.load(path, repository_root=root)

    def test_rejects_empty_source_fingerprint_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            document = json.loads(path.read_text(encoding="utf-8"))
            profile = document["profiles"][0]
            profile["source_schema_fingerprint"] = "1" * 64
            profile["migrations"][0]["source_schema_fingerprint"] = "1" * 64
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(WP02MigrationManifestError, "empty-schema vector"):
                WP02MigrationManifest.load(path, repository_root=root)

    def test_rejects_multiple_profiles_even_when_ids_or_source_pairs_differ(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            document = json.loads(path.read_text(encoding="utf-8"))
            duplicate = json.loads(json.dumps(document["profiles"][0]))
            document["profiles"].append(duplicate)
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(WP02MigrationManifestError, "exactly one empty/v0"):
                WP02MigrationManifest.load(path, repository_root=root)

        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            document = json.loads(path.read_text(encoding="utf-8"))
            additional = json.loads(json.dumps(document["profiles"][0]))
            additional["profile_id"] = "another_profile"
            document["profiles"].append(additional)
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(WP02MigrationManifestError, "exactly one empty/v0"):
                WP02MigrationManifest.load(path, repository_root=root)

    def test_rejects_unsafe_artifact_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            document = json.loads(path.read_text(encoding="utf-8"))
            document["profiles"][0]["migrations"][0]["artifact_path"] = "../outside.sql"
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(WP02MigrationManifestError, "safe repository-relative"):
                WP02MigrationManifest.load(path, repository_root=root)

    def test_rejects_artifact_checksum_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            artifact = root / "v1.sql"
            artifact.write_text("CREATE TABLE changed(id INTEGER);\n", encoding="utf-8")
            with self.assertRaisesRegex(WP02MigrationManifestError, "checksum mismatch"):
                WP02MigrationManifest.load(path, repository_root=root)

    def test_rejects_parameter_names_not_matching_sql_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory), sql="CREATE TABLE t(id TEXT DEFAULT :required_value);\n")
            with self.assertRaisesRegex(WP02MigrationManifestError, "exactly match"):
                WP02MigrationManifest.load(path, repository_root=root)

    def test_rejects_duplicate_parameter_names(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(
                Path(directory),
                sql="CREATE TABLE t(id TEXT DEFAULT :required_value);\n",
                parameters=["required_value", "required_value"],
            )
            with self.assertRaisesRegex(WP02MigrationManifestError, "unique"):
                WP02MigrationManifest.load(path, repository_root=root)

    def test_rejects_invalid_fk_check_threshold(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            document = json.loads(path.read_text(encoding="utf-8"))
            document["profiles"][0]["foreign_key_check_valid_from_version"] = 2
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(WP02MigrationManifestError, "exceeds migration chain"):
                WP02MigrationManifest.load(path, repository_root=root)

    def test_rejects_broken_schema_kind_chain(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path, root = _write_fixture(Path(directory))
            document = json.loads(path.read_text(encoding="utf-8"))
            document["profiles"][0]["migrations"][0]["target_schema_kind"] = "clea-wp02/v2"
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(WP02MigrationManifestError, "schema-kind chain"):
                WP02MigrationManifest.load(path, repository_root=root)


def _write_fixture(
    root: Path,
    *,
    sql: str = "CREATE TABLE t(id INTEGER);\n",
    parameters: list[str] | None = None,
) -> tuple[Path, Path]:
    artifact = root / "v1.sql"
    artifact.write_text(sql, encoding="utf-8")
    checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()
    document = {
        "manifest_version": 2,
        "baseline_id": "clea-wp02-v1",
        "minimum_sqlite_version": "3.37.0",
        "schema_fingerprint_algorithm": SCHEMA_FINGERPRINT_ALGORITHM,
        "artifact_checksum_profile": ARTIFACT_CHECKSUM_PROFILE,
        "profiles": [
            {
                "profile_id": "fixture_empty_v0",
                "source_schema_kind": "empty/v0",
                "source_schema_fingerprint": EMPTY_SCHEMA_FINGERPRINT,
                "foreign_key_check_valid_from_version": 1,
                "migrations": [
                    {
                        "version": 1,
                        "name": "fixture_v1",
                        "artifact_path": "v1.sql",
                        "checksum_sha256": checksum,
                        "source_schema_kind": "empty/v0",
                        "source_schema_fingerprint": EMPTY_SCHEMA_FINGERPRINT,
                        "target_schema_kind": "clea-wp02/v1",
                        "target_schema_fingerprint": "1" * 64,
                        "parameter_names": parameters or [],
                    }
                ],
            }
        ],
    }
    path = root / "manifest.json"
    path.write_text(json.dumps(document, indent=2), encoding="utf-8")
    return path, root


if __name__ == "__main__":
    unittest.main()
