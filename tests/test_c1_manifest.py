from __future__ import annotations

import hashlib
import unittest

import rfc8785

from host.clea_host.infrastructure.c1_manifest import (
    ARTIFACT_IDS,
    ARTIFACT_KEYS,
    BASELINE_FINGERPRINT_SHA256,
    BASELINE_ID,
    MANIFEST_FORMAT_VERSION,
    LINEAGE_ID,
    LINEAGE_CONTRACT_VERSION,
    BOOTSTRAP_CONTRACT_VERSION,
    SOURCE_INVENTORY_FORMAT_VERSION,
    SOURCE_DISPOSITION_CONTRACT_VERSION,
    FINGERPRINT_FORMAT_VERSION,
    ManifestRejected,
    verify_c1_manifest,
)

SQL = b"-- exact ordinal-1 artifact bytes\n"
SQL2 = b"-- exact ordinal-2 artifact bytes\n"
SQL3 = b"-- exact ordinal-3 artifact bytes\n"
SQL_ARTIFACTS = (SQL, SQL2, SQL3)


def manifest_object():
    artifacts = []
    previous = None
    for ordinal, artifact_id in enumerate(ARTIFACT_IDS, 1):
        artifact = {
            "ordinal": ordinal,
            "artifact_id": artifact_id,
            "artifact_sha256": hashlib.sha256(SQL_ARTIFACTS[ordinal - 1]).hexdigest(),
            "predecessor_ordinal": None if previous is None else ordinal - 1,
            "predecessor_artifact_id": None if previous is None else previous["artifact_id"],
            "predecessor_artifact_sha256": None if previous is None else previous["artifact_sha256"],
            "pre_fingerprint_sha256": BASELINE_FINGERPRINT_SHA256 if previous is None else previous["post_fingerprint_sha256"],
            "post_fingerprint_sha256": str(ordinal) * 64,
            "schema_object_names": [f"object_{ordinal}"],
        }
        artifacts.append(artifact)
        previous = artifact
    artifacts[1]["predecessor_artifact_sha256"] = artifacts[0]["artifact_sha256"]
    return {
        "format_version": MANIFEST_FORMAT_VERSION,
        "lineage_id": LINEAGE_ID,
        "lineage_contract_version": LINEAGE_CONTRACT_VERSION,
        "bootstrap_contract_version": BOOTSTRAP_CONTRACT_VERSION,
        "source_inventory_format_version": SOURCE_INVENTORY_FORMAT_VERSION,
        "source_disposition_contract_version": SOURCE_DISPOSITION_CONTRACT_VERSION,
        "fingerprint_format_version": FINGERPRINT_FORMAT_VERSION,
        "sqlite_compatibility": {
            "minimum_version": "3.37.0",
            "maximum_version": "3.37.0",
            "required_pragmas": {"foreign_keys": 1},
        },
        "accepted_baselines": [{
            "baseline_id": BASELINE_ID,
            "database_encoding": "UTF-8",
            "user_version": 0,
            "application_id": 0,
            "required_foreign_keys": 1,
            "schema_object_names": [],
            "quick_check": ["ok"],
            "foreign_key_check": [],
            "pre_fingerprint_sha256": BASELINE_FINGERPRINT_SHA256,
            "source_inventory_sha256": "bb578787d292cc9e7fc6a5f0c6127273e11102997a8b0ec9edd74519bada7cce",
            "source_disposition": "NO_LEGACY_SOURCE",
        }],
        "artifacts": artifacts,
    }


class C1ManifestVerificationTests(unittest.TestCase):
    def test_accepts_canonical_manifest_and_binds_ordinal1_artifact(self):
        raw = rfc8785.dumps(manifest_object())
        result = verify_c1_manifest(
            raw, ordinal1_artifact_bytes=SQL,
            ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3,
        )
        expected = hashlib.sha256(
            b"CLEA-MIGRATION-LINEAGE-MANIFEST\x00v1\x00" + raw
        ).hexdigest()
        self.assertEqual(result["manifest_digest_sha256"], expected)
        self.assertEqual(result["ordinal1_artifact_sha256"], hashlib.sha256(SQL).hexdigest())
        self.assertEqual(result["ordinal2_artifact_sha256"], hashlib.sha256(SQL2).hexdigest())
        self.assertEqual(result["ordinal3_artifact_sha256"], hashlib.sha256(SQL3).hexdigest())

    def test_rejects_unknown_top_level_key(self):
        value = manifest_object()
        value["unexpected"] = True
        with self.assertRaisesRegex(ManifestRejected, "top-level key set"):
            verify_c1_manifest(rfc8785.dumps(value), ordinal1_artifact_bytes=SQL, ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3)

    def test_rejects_duplicate_json_keys(self):
        raw = b'{"format_version":"a","format_version":"b"}'
        with self.assertRaisesRegex(ManifestRejected, "Duplicate JSON key"):
            verify_c1_manifest(raw, ordinal1_artifact_bytes=SQL, ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3)

    def test_rejects_artifact_predecessor_checksum_substitution(self):
        value = manifest_object()
        value["artifacts"][1]["predecessor_artifact_sha256"] = "f" * 64
        with self.assertRaisesRegex(ManifestRejected, "predecessor checksum"):
            verify_c1_manifest(rfc8785.dumps(value), ordinal1_artifact_bytes=SQL, ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3)

    def test_rejects_ordinal2_pre_fingerprint_discontinuity(self):
        value = manifest_object()
        value["artifacts"][1]["pre_fingerprint_sha256"] = "f" * 64
        with self.assertRaisesRegex(ManifestRejected, "pre-fingerprint does not bind predecessor"):
            verify_c1_manifest(
                rfc8785.dumps(value), ordinal1_artifact_bytes=SQL,
                ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3,
            )

    def test_rejects_ordinal3_pre_fingerprint_discontinuity(self):
        value = manifest_object()
        value["artifacts"][2]["pre_fingerprint_sha256"] = "f" * 64
        with self.assertRaisesRegex(ManifestRejected, "pre-fingerprint does not bind predecessor"):
            verify_c1_manifest(
                rfc8785.dumps(value), ordinal1_artifact_bytes=SQL,
                ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3,
            )

    def test_rejects_noncanonical_whitespace(self):
        raw = b'{ "format_version": "not-canonical" }'
        with self.assertRaises(ManifestRejected):
            verify_c1_manifest(raw, ordinal1_artifact_bytes=SQL, ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3)

    def test_rejects_ordinal1_sql_checksum_mismatch(self):
        with self.assertRaisesRegex(ManifestRejected, "artifact checksum"):
            verify_c1_manifest(
                rfc8785.dumps(manifest_object()),
                ordinal1_artifact_bytes=SQL + b"tampered",
                ordinal2_artifact_bytes=SQL2,
                ordinal3_artifact_bytes=SQL3,
            )

    def test_rejects_ordinal2_sql_checksum_mismatch(self):
        with self.assertRaisesRegex(ManifestRejected, "Ordinal 2 SQL artifact checksum mismatch"):
            verify_c1_manifest(
                rfc8785.dumps(manifest_object()),
                ordinal1_artifact_bytes=SQL,
                ordinal2_artifact_bytes=SQL2 + b"tampered",
                ordinal3_artifact_bytes=SQL3,
            )

    def test_rejects_ordinal3_sql_checksum_mismatch(self):
        with self.assertRaisesRegex(ManifestRejected, "Ordinal 3 SQL artifact checksum mismatch"):
            verify_c1_manifest(
                rfc8785.dumps(manifest_object()),
                ordinal1_artifact_bytes=SQL,
                ordinal2_artifact_bytes=SQL2,
                ordinal3_artifact_bytes=SQL3 + b"tampered",
            )

    def test_rejects_missing_ordinal2_artifact_bytes(self):
        with self.assertRaisesRegex(ManifestRejected, "Ordinal 2 raw SQL artifact bytes are required"):
            verify_c1_manifest(
                rfc8785.dumps(manifest_object()),
                ordinal1_artifact_bytes=SQL,
                ordinal3_artifact_bytes=SQL3,
            )

    def test_rejects_missing_ordinal3_artifact_bytes(self):
        with self.assertRaisesRegex(ManifestRejected, "Ordinal 3 raw SQL artifact bytes are required"):
            verify_c1_manifest(
                rfc8785.dumps(manifest_object()),
                ordinal1_artifact_bytes=SQL,
                ordinal2_artifact_bytes=SQL2,
            )

    def test_rejects_observed_post_fingerprint_mismatch(self):
        with self.assertRaisesRegex(ManifestRejected, "post-fingerprint"):
            verify_c1_manifest(
                rfc8785.dumps(manifest_object()),
                ordinal1_artifact_bytes=SQL,
                ordinal2_artifact_bytes=SQL2,
                ordinal3_artifact_bytes=SQL3,
                observed_post_fingerprint_sha256="f" * 64,
            )

    def test_rejects_unknown_sqlite_compatibility_field(self):
        value = manifest_object()
        value["sqlite_compatibility"]["extra"] = True
        with self.assertRaisesRegex(ManifestRejected, "sqlite_compatibility key set"):
            verify_c1_manifest(rfc8785.dumps(value), ordinal1_artifact_bytes=SQL, ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3)

    def test_rejects_non_exact_sqlite_runtime(self):
        value = manifest_object()
        value["sqlite_compatibility"]["minimum_version"] = "3.37"
        with self.assertRaisesRegex(ManifestRejected, "pin exact version"):
            verify_c1_manifest(rfc8785.dumps(value), ordinal1_artifact_bytes=SQL, ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3)

    def test_rejects_wrong_required_pragma_type_or_value(self):
        value = manifest_object()
        value["sqlite_compatibility"]["required_pragmas"]["foreign_keys"] = True
        with self.assertRaisesRegex(ManifestRejected, "required_pragmas"):
            verify_c1_manifest(rfc8785.dumps(value), ordinal1_artifact_bytes=SQL, ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3)

    def test_rejects_unknown_accepted_baseline_field(self):
        value = manifest_object()
        value["accepted_baselines"][0]["fallback"] = True
        with self.assertRaisesRegex(ManifestRejected, "Accepted baseline key set"):
            verify_c1_manifest(rfc8785.dumps(value), ordinal1_artifact_bytes=SQL, ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3)

    def test_rejects_nonempty_schema_inventory_in_fresh_baseline(self):
        value = manifest_object()
        value["accepted_baselines"][0]["schema_object_names"] = ["tasks"]
        with self.assertRaisesRegex(ManifestRejected, "exact fresh-empty contract"):
            verify_c1_manifest(rfc8785.dumps(value), ordinal1_artifact_bytes=SQL, ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3)

    def test_rejects_wrong_baseline_fingerprint(self):
        value = manifest_object()
        value["accepted_baselines"][0]["pre_fingerprint_sha256"] = "0" * 64
        with self.assertRaisesRegex(ManifestRejected, "exact fresh-empty contract"):
            verify_c1_manifest(rfc8785.dumps(value), ordinal1_artifact_bytes=SQL, ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3)

    def test_rejects_wrong_baseline_value_type(self):
        value = manifest_object()
        value["accepted_baselines"][0]["user_version"] = "0"
        with self.assertRaisesRegex(ManifestRejected, "JSON integer"):
            verify_c1_manifest(rfc8785.dumps(value), ordinal1_artifact_bytes=SQL, ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3)

    def test_rejects_boolean_where_sqlite_integer_is_required(self):
        value = manifest_object()
        value["accepted_baselines"][0]["user_version"] = False
        with self.assertRaisesRegex(ManifestRejected, "JSON integer"):
            verify_c1_manifest(rfc8785.dumps(value), ordinal1_artifact_bytes=SQL, ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3)

    def test_rejects_boolean_foreign_keys_pragma(self):
        value = manifest_object()
        value["sqlite_compatibility"]["required_pragmas"]["foreign_keys"] = True
        with self.assertRaisesRegex(ManifestRejected, "required_pragmas"):
            verify_c1_manifest(rfc8785.dumps(value), ordinal1_artifact_bytes=SQL, ordinal2_artifact_bytes=SQL2, ordinal3_artifact_bytes=SQL3)


if __name__ == "__main__":
    unittest.main()
