"""Strict verification of the frozen C1 lineage-manifest contract.

Nested manifest schemas are frozen by the normative WP02 addendum.
"""
from __future__ import annotations

import hashlib
import re
from typing import Any

import rfc8785

MANIFEST_FORMAT_VERSION = "clea-migration-manifest-jcs/1"
LINEAGE_ID = "clea-c1-lineage-v1"
LINEAGE_CONTRACT_VERSION = "clea-migration-lineage/1"
BOOTSTRAP_CONTRACT_VERSION = "clea-c1-bootstrap/1"
SOURCE_INVENTORY_FORMAT_VERSION = "clea-legacy-source-inventory-jcs/1"
SOURCE_DISPOSITION_CONTRACT_VERSION = "clea-source-disposition/1"
FINGERPRINT_FORMAT_VERSION = "clea-semantic-fingerprint/2"
BASELINE_ID = "c1-fresh-empty-sqlite-utf8-v1"
BASELINE_FINGERPRINT_SHA256 = "8238ae3fe9a93fdc835775a54f2a10a3246cd07848358a531eed253cbd93e2db"
ARTIFACT_IDS = (
    "c1_0001_lineage_bootstrap_v1",
    "c1_0002_core_schema_baseline_v1",
    "c1_0003_process_creation_observation_v1",
)
TOP_LEVEL_KEYS = {
    "format_version", "lineage_id", "lineage_contract_version",
    "bootstrap_contract_version", "source_inventory_format_version",
    "source_disposition_contract_version", "fingerprint_format_version",
    "sqlite_compatibility", "accepted_baselines", "artifacts",
}
ARTIFACT_KEYS = {
    "ordinal", "artifact_id", "artifact_sha256", "predecessor_ordinal",
    "predecessor_artifact_id", "predecessor_artifact_sha256",
    "pre_fingerprint_sha256", "post_fingerprint_sha256",
    "schema_object_names",
}
SQLITE_COMPATIBILITY_KEYS = {"minimum_version", "maximum_version", "required_pragmas"}
ACCEPTED_BASELINE_KEYS = {
    "baseline_id", "database_encoding", "user_version", "application_id",
    "required_foreign_keys", "schema_object_names", "quick_check",
    "foreign_key_check", "pre_fingerprint_sha256", "source_inventory_sha256",
    "source_disposition",
}
EMPTY_SOURCE_INVENTORY_SHA256 = "bb578787d292cc9e7fc6a5f0c6127273e11102997a8b0ec9edd74519bada7cce"
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
_DOMAIN = b"CLEA-MIGRATION-LINEAGE-MANIFEST\x00v1\x00"


class ManifestRejected(ValueError):
    """The supplied manifest does not satisfy the frozen C1 contract."""


def _require_hash(value: Any, label: str) -> None:
    if type(value) is not str or _HEX64.fullmatch(value) is None:
        raise ManifestRejected(f"{label} must be 64 lowercase hexadecimal characters")


def verify_c1_manifest(
    manifest_bytes: bytes,
    *,
    ordinal1_artifact_bytes: bytes,
    ordinal2_artifact_bytes: bytes | None = None,
    ordinal3_artifact_bytes: bytes | None = None,
    expected_manifest_digest_sha256: str | None = None,
    observed_pre_fingerprint_sha256: str | None = None,
    observed_post_fingerprint_sha256: str | None = None,
) -> dict[str, Any]:
    """Verify canonical bytes, the complete artifact chain and all raw SQL bindings.

    The manifest digest is SHA-256(domain || canonical JCS bytes). The digest
    field is external and is never read from the manifest itself. All three
    immutable SQL artifacts are required and checked against their manifest
    SHA-256 values; predecessor links alone do not authenticate artifact bytes.
    """
    if type(manifest_bytes) is not bytes or not manifest_bytes:
        raise ManifestRejected("Manifest must be non-empty bytes")
    if manifest_bytes.startswith(b"\xef\xbb\xbf") or manifest_bytes.endswith(b"\n"):
        raise ManifestRejected("Manifest must have no BOM or trailing newline")
    try:
        import json

        def reject_duplicate_keys(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ManifestRejected(f"Duplicate JSON key: {key}")
                result[key] = value
            return result

        manifest = json.loads(
            manifest_bytes.decode("utf-8", errors="strict"),
            object_pairs_hook=reject_duplicate_keys,
        )
    except ManifestRejected:
        raise
    except (UnicodeDecodeError, ValueError) as exc:
        raise ManifestRejected("Manifest is not valid UTF-8 JSON") from exc
    if type(manifest) is not dict or set(manifest) != TOP_LEVEL_KEYS:
        raise ManifestRejected("Manifest top-level key set mismatch")
    try:
        canonical = rfc8785.dumps(manifest)
    except Exception as exc:
        raise ManifestRejected("Manifest cannot be JCS-canonicalized") from exc
    if canonical != manifest_bytes:
        raise ManifestRejected("Manifest bytes are not exact RFC 8785 JCS")

    fixed_values = {
        "format_version": MANIFEST_FORMAT_VERSION,
        "lineage_id": LINEAGE_ID,
        "lineage_contract_version": LINEAGE_CONTRACT_VERSION,
        "bootstrap_contract_version": BOOTSTRAP_CONTRACT_VERSION,
        "source_inventory_format_version": SOURCE_INVENTORY_FORMAT_VERSION,
        "source_disposition_contract_version": SOURCE_DISPOSITION_CONTRACT_VERSION,
        "fingerprint_format_version": FINGERPRINT_FORMAT_VERSION,
    }
    for key, expected in fixed_values.items():
        if manifest[key] != expected:
            raise ManifestRejected(f"Manifest {key} mismatch")

    compatibility = manifest["sqlite_compatibility"]
    if type(compatibility) is not dict or set(compatibility) != SQLITE_COMPATIBILITY_KEYS:
        raise ManifestRejected("sqlite_compatibility key set mismatch")
    if compatibility["minimum_version"] != "3.37.0" or compatibility["maximum_version"] != "3.37.0":
        raise ManifestRejected("SQLite compatibility must pin exact version 3.37.0")
    required_pragmas = compatibility["required_pragmas"]
    if (
        type(required_pragmas) is not dict
        or set(required_pragmas) != {"foreign_keys"}
        or type(required_pragmas["foreign_keys"]) is not int
        or required_pragmas["foreign_keys"] != 1
    ):
        raise ManifestRejected("sqlite_compatibility required_pragmas mismatch")

    baselines = manifest["accepted_baselines"]
    if type(baselines) is not list or len(baselines) != 1:
        raise ManifestRejected("Exactly one accepted baseline is required")
    baseline = baselines[0]
    if type(baseline) is not dict or set(baseline) != ACCEPTED_BASELINE_KEYS:
        raise ManifestRejected("Accepted baseline key set mismatch")
    expected_baseline = {
        "baseline_id": BASELINE_ID,
        "database_encoding": "UTF-8",
        "user_version": 0,
        "application_id": 0,
        "required_foreign_keys": 1,
        "schema_object_names": [],
        "quick_check": ["ok"],
        "foreign_key_check": [],
        "pre_fingerprint_sha256": BASELINE_FINGERPRINT_SHA256,
        "source_inventory_sha256": EMPTY_SOURCE_INVENTORY_SHA256,
        "source_disposition": "NO_LEGACY_SOURCE",
    }
    for integer_field in ("user_version", "application_id", "required_foreign_keys"):
        if type(baseline[integer_field]) is not int:
            raise ManifestRejected(f"Accepted baseline {integer_field} must be a JSON integer")
    if baseline != expected_baseline:
        raise ManifestRejected("Accepted baseline does not match the exact fresh-empty contract")

    artifacts = manifest["artifacts"]
    if type(artifacts) is not list or len(artifacts) != 3:
        raise ManifestRejected("Exactly three ordered C1 artifacts are required")
    for index, artifact in enumerate(artifacts):
        ordinal = index + 1
        if type(artifact) is not dict or set(artifact) != ARTIFACT_KEYS:
            raise ManifestRejected(f"Artifact {ordinal} key set mismatch")
        if type(artifact["ordinal"]) is not int or artifact["ordinal"] != ordinal:
            raise ManifestRejected(f"Artifact {ordinal} ordinal mismatch")
        if artifact["artifact_id"] != ARTIFACT_IDS[index]:
            raise ManifestRejected(f"Artifact {ordinal} identity mismatch")
        for field in ("artifact_sha256", "pre_fingerprint_sha256", "post_fingerprint_sha256"):
            _require_hash(artifact[field], f"Artifact {ordinal} {field}")
        names = artifact["schema_object_names"]
        if type(names) is not list or any(type(name) is not str or not name for name in names):
            raise ManifestRejected(f"Artifact {ordinal} schema_object_names invalid")
        if len(names) != len(set(names)):
            raise ManifestRejected(f"Artifact {ordinal} schema object names are duplicated")

        if ordinal == 1:
            if any(artifact[field] is not None for field in (
                "predecessor_ordinal", "predecessor_artifact_id",
                "predecessor_artifact_sha256",
            )):
                raise ManifestRejected("Ordinal 1 predecessor fields must be JSON null")
            if artifact["pre_fingerprint_sha256"] != BASELINE_FINGERPRINT_SHA256:
                raise ManifestRejected("Ordinal 1 pre-fingerprint does not match the frozen baseline")
        else:
            previous = artifacts[index - 1]
            if type(artifact["predecessor_ordinal"]) is not int or artifact["predecessor_ordinal"] != ordinal - 1:
                raise ManifestRejected(f"Artifact {ordinal} predecessor ordinal mismatch")
            if type(artifact["predecessor_artifact_id"]) is not str or artifact["predecessor_artifact_id"] != previous["artifact_id"]:
                raise ManifestRejected(f"Artifact {ordinal} predecessor ID mismatch")
            if type(artifact["predecessor_artifact_sha256"]) is not str or artifact["predecessor_artifact_sha256"] != previous["artifact_sha256"]:
                raise ManifestRejected(f"Artifact {ordinal} predecessor checksum mismatch")
            if artifact["pre_fingerprint_sha256"] != previous["post_fingerprint_sha256"]:
                raise ManifestRejected(f"Artifact {ordinal} pre-fingerprint does not bind predecessor post-fingerprint")

    supplied_artifacts = (
        ordinal1_artifact_bytes,
        ordinal2_artifact_bytes,
        ordinal3_artifact_bytes,
    )
    actual_artifact_sha256s = []
    for ordinal, (artifact, artifact_bytes) in enumerate(zip(artifacts, supplied_artifacts), 1):
        if type(artifact_bytes) is not bytes or not artifact_bytes:
            raise ManifestRejected(f"Ordinal {ordinal} raw SQL artifact bytes are required")
        actual_sha256 = hashlib.sha256(artifact_bytes).hexdigest()
        if artifact["artifact_sha256"] != actual_sha256:
            raise ManifestRejected(f"Ordinal {ordinal} SQL artifact checksum mismatch")
        actual_artifact_sha256s.append(actual_sha256)
    if observed_pre_fingerprint_sha256 is not None:
        if observed_pre_fingerprint_sha256 != artifacts[0]["pre_fingerprint_sha256"]:
            raise ManifestRejected("Observed ordinal 1 pre-fingerprint mismatch")
    if observed_post_fingerprint_sha256 is not None:
        if observed_post_fingerprint_sha256 != artifacts[0]["post_fingerprint_sha256"]:
            raise ManifestRejected("Observed ordinal 1 post-fingerprint mismatch")

    digest = hashlib.sha256(_DOMAIN + canonical).hexdigest()
    if expected_manifest_digest_sha256 is not None:
        _require_hash(expected_manifest_digest_sha256, "Expected Manifest digest")
        if digest != expected_manifest_digest_sha256:
            raise ManifestRejected("Manifest digest mismatch")
    return {
        "manifest": manifest,
        "canonical_manifest_bytes": canonical,
        "manifest_digest_sha256": digest,
        "ordinal1_artifact_sha256": actual_artifact_sha256s[0],
        "ordinal2_artifact_sha256": actual_artifact_sha256s[1],
        "ordinal3_artifact_sha256": actual_artifact_sha256s[2],
    }
