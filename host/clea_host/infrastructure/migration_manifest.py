"""Strict loader and validator for the trusted CLEA SQLite migration Manifest."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

EMPTY_SCHEMA_FINGERPRINT = (
    "fbdbe53afdc5577e635bf2d0d308265e1ea252b0d5dba5bf31d228bb052cc14d"
)
MANIFEST_VERSION = 1
BASELINE_ID = "clea-v1"
SCHEMA_FINGERPRINT_ALGORITHM = "clea-sqlite-schema-fingerprint/v1"
ARTIFACT_CHECKSUM_PROFILE = "clea-sql-migration-bytes/v1"
MINIMUM_SQLITE_VERSION = (3, 37, 0)

_HEX_256 = re.compile(r"^[0-9a-f]{64}$")
_VERSION = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
_SCHEMA_KIND = re.compile(r"^(empty/v0|clea/v[1-9][0-9]*)$")


class MigrationManifestError(ValueError):
    """Raised when the trusted migration Manifest or an artifact is invalid."""


@dataclass(frozen=True, slots=True)
class MigrationEntry:
    version: int
    name: str
    artifact_path: str
    checksum_sha256: str
    source_schema_kind: str
    source_schema_fingerprint: str
    target_schema_kind: str
    target_schema_fingerprint: str
    artifact_bytes: bytes


@dataclass(frozen=True, slots=True)
class MigrationManifest:
    manifest_version: int
    baseline_id: str
    minimum_sqlite_version: tuple[int, int, int]
    schema_fingerprint_algorithm: str
    artifact_checksum_profile: str
    migrations: tuple[MigrationEntry, ...]

    @classmethod
    def load(
        cls,
        manifest_path: str | Path,
        *,
        repository_root: str | Path,
    ) -> "MigrationManifest":
        try:
            root = Path(repository_root).resolve(strict=True)
            manifest_file = Path(manifest_path).resolve(strict=True)
        except (OSError, ValueError) as exc:
            raise MigrationManifestError(f"Manifest path resolution failed: {exc}") from exc
        if not manifest_file.is_file() or not manifest_file.is_relative_to(root):
            raise MigrationManifestError("Manifest must be a file inside the repository root")

        try:
            raw = manifest_file.read_text(encoding="utf-8")
            document = json.loads(raw, object_pairs_hook=_reject_duplicate_keys)
        except (OSError, UnicodeError, json.JSONDecodeError, MigrationManifestError) as exc:
            raise MigrationManifestError(f"unable to read valid Manifest JSON: {exc}") from exc

        _require_exact_keys(
            document,
            {
                "manifest_version",
                "baseline_id",
                "minimum_sqlite_version",
                "schema_fingerprint_algorithm",
                "artifact_checksum_profile",
                "migrations",
            },
            "Manifest",
        )
        if type(document["manifest_version"]) is not int or document["manifest_version"] != MANIFEST_VERSION:
            raise MigrationManifestError("unsupported Manifest version")
        if document["baseline_id"] != BASELINE_ID:
            raise MigrationManifestError("unexpected baseline_id")
        if document["schema_fingerprint_algorithm"] != SCHEMA_FINGERPRINT_ALGORITHM:
            raise MigrationManifestError("unsupported schema fingerprint algorithm")
        if document["artifact_checksum_profile"] != ARTIFACT_CHECKSUM_PROFILE:
            raise MigrationManifestError("unsupported artifact checksum profile")

        minimum = _parse_version(document["minimum_sqlite_version"])
        if minimum < MINIMUM_SQLITE_VERSION:
            raise MigrationManifestError("Manifest minimum SQLite version cannot be below 3.37.0")

        migrations_data = document["migrations"]
        if type(migrations_data) is not list or not migrations_data:
            raise MigrationManifestError("Manifest migrations must be a non-empty array")

        entries: list[MigrationEntry] = []
        seen_names: set[str] = set()
        seen_paths: set[str] = set()
        previous_target: str | None = None

        for expected_version, item in enumerate(migrations_data, start=1):
            _require_exact_keys(
                item,
                {
                    "version",
                    "name",
                    "artifact_path",
                    "checksum_sha256",
                    "source_schema_kind",
                    "source_schema_fingerprint",
                    "target_schema_kind",
                    "target_schema_fingerprint",
                },
                f"migration[{expected_version}]",
            )
            if type(item["version"]) is not int or item["version"] != expected_version:
                raise MigrationManifestError("migration versions must be contiguous from 1")
            name = _non_empty_string(item["name"], "migration name")
            if name in seen_names:
                raise MigrationManifestError("migration names must be unique")
            seen_names.add(name)

            artifact_path = _non_empty_string(item["artifact_path"], "artifact_path")
            relative = PurePosixPath(artifact_path)
            if (
                relative.is_absolute()
                or ".." in relative.parts
                or "\\" in artifact_path
                or ":" in artifact_path
            ):
                raise MigrationManifestError("artifact_path must be a safe repository-relative POSIX path")
            if artifact_path in seen_paths:
                raise MigrationManifestError("migration artifact paths must be unique")
            seen_paths.add(artifact_path)

            try:
                artifact_file = (root / Path(*relative.parts)).resolve(strict=True)
            except (OSError, ValueError) as exc:
                raise MigrationManifestError(f"migration artifact path cannot be resolved: {exc}") from exc
            if not artifact_file.is_file() or not artifact_file.is_relative_to(root):
                raise MigrationManifestError("migration artifact must resolve to a file inside the repository")

            artifact_bytes = canonical_migration_bytes(artifact_file)
            checksum = _digest(item["checksum_sha256"], "checksum_sha256")
            actual_checksum = hashlib.sha256(artifact_bytes).hexdigest()
            if actual_checksum != checksum:
                raise MigrationManifestError(
                    f"migration v{expected_version:04d} artifact checksum mismatch"
                )

            source_kind = _schema_kind(item["source_schema_kind"], "source_schema_kind")
            target_kind = _schema_kind(item["target_schema_kind"], "target_schema_kind")
            expected_source_kind = "empty/v0" if expected_version == 1 else f"clea/v{expected_version - 1}"
            expected_target_kind = f"clea/v{expected_version}"
            if source_kind != expected_source_kind or target_kind != expected_target_kind:
                raise MigrationManifestError("migration schema kinds do not form a contiguous CLEA version chain")

            source_fingerprint = _digest(item["source_schema_fingerprint"], "source_schema_fingerprint")
            target_fingerprint = _digest(item["target_schema_fingerprint"], "target_schema_fingerprint")
            if expected_version == 1 and source_fingerprint != EMPTY_SCHEMA_FINGERPRINT:
                raise MigrationManifestError("v0001 source fingerprint must equal the empty-schema vector")
            if previous_target is not None and source_fingerprint != previous_target:
                raise MigrationManifestError("migration source fingerprint must equal previous target fingerprint")

            entries.append(
                MigrationEntry(
                    version=expected_version,
                    name=name,
                    artifact_path=artifact_path,
                    checksum_sha256=checksum,
                    source_schema_kind=source_kind,
                    source_schema_fingerprint=source_fingerprint,
                    target_schema_kind=target_kind,
                    target_schema_fingerprint=target_fingerprint,
                    artifact_bytes=artifact_bytes,
                )
            )
            previous_target = target_fingerprint

        return cls(
            manifest_version=MANIFEST_VERSION,
            baseline_id=BASELINE_ID,
            minimum_sqlite_version=minimum,
            schema_fingerprint_algorithm=SCHEMA_FINGERPRINT_ALGORITHM,
            artifact_checksum_profile=ARTIFACT_CHECKSUM_PROFILE,
            migrations=tuple(entries),
        )

    def migration(self, version: int) -> MigrationEntry:
        if type(version) is not int or version < 1 or version > len(self.migrations):
            raise MigrationManifestError(f"unknown migration version: {version!r}")
        entry = self.migrations[version - 1]
        if entry.version != version:
            raise MigrationManifestError("Manifest migration index is inconsistent")
        return entry


def canonical_migration_bytes(path: str | Path) -> bytes:
    try:
        raw = Path(path).read_bytes()
    except OSError as exc:
        raise MigrationManifestError(f"unable to read migration artifact: {exc}") from exc
    if raw.startswith(b"\xef\xbb\xbf"):
        raise MigrationManifestError("migration artifact must not contain a UTF-8 BOM")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise MigrationManifestError("migration artifact must be valid UTF-8") from exc
    return text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise MigrationManifestError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def _require_exact_keys(value: Any, expected: set[str], label: str) -> None:
    if type(value) is not dict:
        raise MigrationManifestError(f"{label} must be an object")
    actual = set(value)
    if actual != expected:
        missing = sorted(expected - actual)
        unknown = sorted(actual - expected)
        raise MigrationManifestError(
            f"{label} keys mismatch (missing={missing}, unknown={unknown})"
        )


def _non_empty_string(value: Any, label: str) -> str:
    if type(value) is not str or not value.strip():
        raise MigrationManifestError(f"{label} must be a non-empty string")
    return value


def _digest(value: Any, label: str) -> str:
    if type(value) is not str or not _HEX_256.fullmatch(value):
        raise MigrationManifestError(f"{label} must be 64 lowercase hexadecimal characters")
    return value


def _schema_kind(value: Any, label: str) -> str:
    if type(value) is not str or not _SCHEMA_KIND.fullmatch(value):
        raise MigrationManifestError(f"{label} is not a supported CLEA schema kind")
    return value


def _parse_version(value: Any) -> tuple[int, int, int]:
    if type(value) is not str:
        raise MigrationManifestError("minimum_sqlite_version must be a semantic version string")
    match = _VERSION.fullmatch(value)
    if not match:
        raise MigrationManifestError("minimum_sqlite_version must use MAJOR.MINOR.PATCH")
    return tuple(int(part) for part in match.groups())
