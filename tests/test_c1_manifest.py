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


def manifest_object():
    artifacts = []
    previous = None
    for ordinal, artifact_id in enumerate(ARTIFACT_IDS, 1):
        artifact = {
            "ordinal": ordinal,
            "artifact_id": artifact_id,
            "artifact_sha256": hashlib.sha256(SQL + str(ordinal).encode()).hexdigest(),
            "predecessor_ordinal": None if previous is None else ordinal - 1,
            "predecessor_artifact_id": None if previous is None else previous["artifact_id"],
            "predecessor_artifact_sha256": None if previous is None else previous["artifact_sha256"],
            "pre_fingerprint_sha256": BASELINE_FINGERPRINT_SHA256 if ordinal == 1 else "1" * 64,
            "post_fingerprint_sha256": str(ordinal) * 64,
            "schema_object_names": [f"object_{ordinal}"],
        }
        artifacts.append(artifact)
        previous = artifact
    artifacts[0]["artifact_sha256"] = hashlib.sha256(SQL).hexdigest()
    artifacts[1]["predecessor_artifact_sha256"] = artifacts[0]["artifact_sha256"]
    return {
        "format_version": MANIFEST_FORMAT_VERSION,
        "lineage_id": LINEAGE_ID,
        "lineage_contract_version": LINEAGE_CONTRACT_VERSION,
        "bootstrap_contract_version": BOOTSTRAP_CONTRACT_VERSION,
        "source_inventory_format_version": SOURCE_INVENTORY_FORMAT_VERSION,
        "source_disposition_contract_version": SOURCE_DISPOSITION_CONTRACT_VERSION,
        "fingerprint_format_version": FINGERPRINT_FORMAT_VERSION,
        "sqlite_compatibility": {"minimum_version": "3.37.0"},
        "accepted_baselines": [{"baseline_id": BASELINE_ID}],
        "artifacts": artifacts,
    }


class C1ManifestVerificationTests(unittest.TestCase):
    def test_accepts_canonical_manifest_and_binds_ordinal1_artifact(self):
        raw = rfc8785.dumps(manifest_object())
        result = verify_c1_manifest(raw, ordinal1_artifact_bytes=SQL)
        expected = hashlib.sha256(
            b"CLEA-MIGRATION-LINEAGE-MANIFEST\x00v1\x00" + raw
        ).hexdigest()
        self.assertEqual(result["manifest_digest_sha256"], expected)
        self.assertEqual(result["ordinal1_artifact_sha256"], hashlib.sha256(SQL).hexdigest())

    def test_rejects_unknown_top_level_key(self):
        value = manifest_object()
        value["unexpected"] = True
        with self.assertRaisesRegex(ManifestRejected, "top-level key set"):
            verify_c1_manifest(rfc8785.dumps(value), ordinal1_artifact_bytes=SQL)

    def test_rejects_duplicate_json_keys(self):
        raw = b'{"format_version":"a","format_version":"b"}'
        with self.assertRaisesRegex(ManifestRejected, "Duplicate JSON key"):
            verify_c1_manifest(raw, ordinal1_artifact_bytes=SQL)

    def test_rejects_artifact_predecessor_checksum_substitution(self):
        value = manifest_object()
        value["artifacts"][1]["predecessor_artifact_sha256"] = "f" * 64
        with self.assertRaisesRegex(ManifestRejected, "predecessor checksum"):
            verify_c1_manifest(rfc8785.dumps(value), ordinal1_artifact_bytes=SQL)

    def test_rejects_noncanonical_whitespace(self):
        raw = b'{ "format_version": "not-canonical" }'
        with self.assertRaises(ManifestRejected):
            verify_c1_manifest(raw, ordinal1_artifact_bytes=SQL)

    def test_rejects_ordinal1_sql_checksum_mismatch(self):
        with self.assertRaisesRegex(ManifestRejected, "artifact checksum"):
            verify_c1_manifest(
                rfc8785.dumps(manifest_object()),
                ordinal1_artifact_bytes=SQL + b"tampered",
            )

    def test_rejects_observed_post_fingerprint_mismatch(self):
        with self.assertRaisesRegex(ManifestRejected, "post-fingerprint"):
            verify_c1_manifest(
                rfc8785.dumps(manifest_object()),
                ordinal1_artifact_bytes=SQL,
                observed_post_fingerprint_sha256="f" * 64,
            )


if __name__ == "__main__":
    unittest.main()
