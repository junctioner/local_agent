"""WP02-specific migration Manifest v2 loader.

This is intentionally separate from the protected B-01 MigrationManifest loader.
It supports source-profile selection and the WP02 schema-kind namespace while
preserving strict path, checksum, fingerprint and contiguous-version checks.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from host.clea_host.infrastructure.migration_manifest import (
    ARTIFACT_CHECKSUM_PROFILE,
    EMPTY_SCHEMA_FINGERPRINT,
    MINIMUM_SQLITE_VERSION,
    SCHEMA_FINGERPRINT_ALGORITHM,
    MigrationManifestError,
    canonical_migration_bytes,
)

_HEX_256 = re.compile(r"^[0-9a-f]{64}$")
_VERSION = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
_SCHEMA_KIND = re.compile(r"^(empty/v0|clea-wp02/v[1-9][0-9]*)$")


class WP02MigrationManifestError(ValueError):
    """Raised when the WP02 Manifest v2 or its artifacts are invalid."""


@dataclass(frozen=True, slots=True)
class WP02MigrationEntry:
    version: int
    name: str
    artifact_path: str
    checksum_sha256: str
    source_schema_kind: str
    source_schema_fingerprint: str
    target_schema_kind: str
    target_schema_fingerprint: str
    parameter_names: tuple[str, ...]
    artifact_bytes: bytes


@dataclass(frozen=True, slots=True)
class WP02SourceProfile:
    profile_id: str
    source_schema_kind: str
    source_schema_fingerprint: str
    foreign_key_check_valid_from_version: int
    migrations: tuple[WP02MigrationEntry, ...]

    def migration(self, version: int) -> WP02MigrationEntry:
        if type(version) is not int or version < 1 or version > len(self.migrations):
            raise WP02MigrationManifestError(f"unknown WP02 migration version: {version!r}")
        entry = self.migrations[version - 1]
        if entry.version != version:
            raise WP02MigrationManifestError("WP02 Manifest migration index is inconsistent")
        return entry


@dataclass(frozen=True, slots=True)
class WP02MigrationManifest:
    manifest_version: int
    baseline_id: str
    minimum_sqlite_version: tuple[int, int, int]
    schema_fingerprint_algorithm: str
    artifact_checksum_profile: str
    profiles: tuple[WP02SourceProfile, ...]

    @classmethod
    def load(
        cls,
        manifest_path: str | Path,
        *,
        repository_root: str | Path,
    ) -> "WP02MigrationManifest":
        try:
            root = Path(repository_root).resolve(strict=True)
            manifest_file = Path(manifest_path).resolve(strict=True)
        except (OSError, ValueError) as exc:
            raise WP02MigrationManifestError(f"WP02 Manifest path resolution failed: {exc}") from exc
        if not manifest_file.is_file() or not manifest_file.is_relative_to(root):
            raise WP02MigrationManifestError("WP02 Manifest must be a file inside repository root")

        try:
            document = json.loads(
                manifest_file.read_text(encoding="utf-8"),
                object_pairs_hook=_reject_duplicate_keys,
            )
        except (OSError, UnicodeError, json.JSONDecodeError, WP02MigrationManifestError) as exc:
            raise WP02MigrationManifestError(f"unable to read valid WP02 Manifest JSON: {exc}") from exc

        _require_exact_keys(
            document,
            {
                "manifest_version", "baseline_id", "minimum_sqlite_version",
                "schema_fingerprint_algorithm", "artifact_checksum_profile", "profiles",
            },
            "WP02 Manifest",
        )
        if type(document["manifest_version"]) is not int or document["manifest_version"] != 2:
            raise WP02MigrationManifestError("unsupported WP02 Manifest version")
        if document["baseline_id"] != "clea-wp02-v1":
            raise WP02MigrationManifestError("unexpected WP02 baseline_id")
        if document["schema_fingerprint_algorithm"] != SCHEMA_FINGERPRINT_ALGORITHM:
            raise WP02MigrationManifestError("unsupported WP02 schema fingerprint algorithm")
        if document["artifact_checksum_profile"] != ARTIFACT_CHECKSUM_PROFILE:
            raise WP02MigrationManifestError("unsupported WP02 artifact checksum profile")
        minimum = _parse_version(document["minimum_sqlite_version"])
        if minimum < MINIMUM_SQLITE_VERSION:
            raise WP02MigrationManifestError("WP02 minimum SQLite version cannot be below 3.37.0")

        profiles_data = document["profiles"]
        if type(profiles_data) is not list or not profiles_data:
            raise WP02MigrationManifestError("WP02 Manifest profiles must be a non-empty array")
        if len(profiles_data) != 1:
            raise WP02MigrationManifestError(
                "fresh-only WP02 Manifest must contain exactly one empty/v0 source profile"
            )

        profiles: list[WP02SourceProfile] = []
        seen_profile_ids: set[str] = set()
        seen_source_pairs: set[tuple[str, str]] = set()
        for profile_index, profile_data in enumerate(profiles_data, start=1):
            _require_exact_keys(
                profile_data,
                {
                    "profile_id", "source_schema_kind", "source_schema_fingerprint",
                    "foreign_key_check_valid_from_version", "migrations",
                },
                f"profile[{profile_index}]",
            )
            profile_id = _non_empty_string(profile_data["profile_id"], "profile_id")
            if profile_id in seen_profile_ids:
                raise WP02MigrationManifestError("WP02 profile_id values must be unique")
            seen_profile_ids.add(profile_id)
            source_kind = _schema_kind(profile_data["source_schema_kind"], "source_schema_kind")
            if source_kind != "empty/v0":
                raise WP02MigrationManifestError(
                    "fresh-only WP02 Manifest supports only the empty/v0 source profile"
                )
            source_fingerprint = _digest(
                profile_data["source_schema_fingerprint"], "source_schema_fingerprint"
            )
            source_pair = (source_kind, source_fingerprint)
            if source_pair in seen_source_pairs:
                raise WP02MigrationManifestError("WP02 source kind/fingerprint pairs must be unique")
            seen_source_pairs.add(source_pair)
            if source_kind == "empty/v0" and source_fingerprint != EMPTY_SCHEMA_FINGERPRINT:
                raise WP02MigrationManifestError("empty/v0 source fingerprint must equal the empty-schema vector")
            fk_from = profile_data["foreign_key_check_valid_from_version"]
            if type(fk_from) is not int or fk_from < 1:
                raise WP02MigrationManifestError("foreign_key_check_valid_from_version must be a positive integer")

            migrations_data = profile_data["migrations"]
            if type(migrations_data) is not list or not migrations_data:
                raise WP02MigrationManifestError("profile migrations must be a non-empty array")
            if fk_from > len(migrations_data):
                raise WP02MigrationManifestError("foreign-key check version exceeds migration chain length")

            entries: list[WP02MigrationEntry] = []
            seen_names: set[str] = set()
            seen_paths: set[str] = set()
            previous_target: str | None = None
            for expected_version, item in enumerate(migrations_data, start=1):
                _require_exact_keys(
                    item,
                    {
                        "version", "name", "artifact_path", "checksum_sha256",
                        "source_schema_kind", "source_schema_fingerprint",
                        "target_schema_kind", "target_schema_fingerprint", "parameter_names",
                    },
                    f"profile[{profile_index}].migration[{expected_version}]",
                )
                if type(item["version"]) is not int or item["version"] != expected_version:
                    raise WP02MigrationManifestError("WP02 migration versions must be contiguous from 1")
                name = _non_empty_string(item["name"], "migration name")
                if name in seen_names:
                    raise WP02MigrationManifestError("WP02 migration names must be unique")
                seen_names.add(name)

                artifact_path = _non_empty_string(item["artifact_path"], "artifact_path")
                relative = PurePosixPath(artifact_path)
                if (
                    relative.is_absolute() or ".." in relative.parts
                    or "\\" in artifact_path or ":" in artifact_path
                ):
                    raise WP02MigrationManifestError("artifact_path must be a safe repository-relative POSIX path")
                if artifact_path in seen_paths:
                    raise WP02MigrationManifestError("WP02 migration artifact paths must be unique")
                seen_paths.add(artifact_path)
                try:
                    artifact_file = (root / Path(*relative.parts)).resolve(strict=True)
                except (OSError, ValueError) as exc:
                    raise WP02MigrationManifestError(f"WP02 migration artifact path cannot be resolved: {exc}") from exc
                if not artifact_file.is_file() or not artifact_file.is_relative_to(root):
                    raise WP02MigrationManifestError("WP02 migration artifact must be a file inside repository root")
                try:
                    artifact_bytes = canonical_migration_bytes(artifact_file)
                except (OSError, UnicodeError, MigrationManifestError) as exc:
                    raise WP02MigrationManifestError(f"WP02 migration artifact cannot be loaded: {exc}") from exc

                checksum = _digest(item["checksum_sha256"], "checksum_sha256")
                if hashlib.sha256(artifact_bytes).hexdigest() != checksum:
                    raise WP02MigrationManifestError(
                        f"WP02 migration v{expected_version:04d} artifact checksum mismatch"
                    )

                entry_source_kind = _schema_kind(item["source_schema_kind"], "migration source_schema_kind")
                entry_target_kind = _schema_kind(item["target_schema_kind"], "migration target_schema_kind")
                expected_source_kind = source_kind if expected_version == 1 else f"clea-wp02/v{expected_version - 1}"
                expected_target_kind = f"clea-wp02/v{expected_version}"
                if entry_source_kind != expected_source_kind or entry_target_kind != expected_target_kind:
                    raise WP02MigrationManifestError("WP02 migration schema-kind chain is not contiguous")
                entry_source_fp = _digest(item["source_schema_fingerprint"], "migration source_schema_fingerprint")
                entry_target_fp = _digest(item["target_schema_fingerprint"], "migration target_schema_fingerprint")
                if expected_version == 1 and entry_source_fp != source_fingerprint:
                    raise WP02MigrationManifestError("v1 source fingerprint must equal profile source fingerprint")
                if previous_target is not None and entry_source_fp != previous_target:
                    raise WP02MigrationManifestError("migration source fingerprint must equal previous target")

                parameters = item["parameter_names"]
                if type(parameters) is not list or any(type(x) is not str or not x.strip() for x in parameters):
                    raise WP02MigrationManifestError("parameter_names must be an array of non-empty strings")
                if len(set(parameters)) != len(parameters):
                    raise WP02MigrationManifestError("parameter_names must be unique")
                sql_text = artifact_bytes.decode("utf-8")
                placeholders = set(re.findall(r"(?<!:):([A-Za-z_][A-Za-z0-9_]*)", sql_text))
                if set(parameters) != placeholders:
                    raise WP02MigrationManifestError(
                        "parameter_names must exactly match named SQL placeholders"
                    )
                entries.append(
                    WP02MigrationEntry(
                        version=expected_version,
                        name=name,
                        artifact_path=artifact_path,
                        checksum_sha256=checksum,
                        source_schema_kind=entry_source_kind,
                        source_schema_fingerprint=entry_source_fp,
                        target_schema_kind=entry_target_kind,
                        target_schema_fingerprint=entry_target_fp,
                        parameter_names=tuple(parameters),
                        artifact_bytes=artifact_bytes,
                    )
                )
                previous_target = entry_target_fp

            profiles.append(
                WP02SourceProfile(
                    profile_id=profile_id,
                    source_schema_kind=source_kind,
                    source_schema_fingerprint=source_fingerprint,
                    foreign_key_check_valid_from_version=fk_from,
                    migrations=tuple(entries),
                )
            )

        return cls(
            manifest_version=2,
            baseline_id="clea-wp02-v1",
            minimum_sqlite_version=minimum,
            schema_fingerprint_algorithm=SCHEMA_FINGERPRINT_ALGORITHM,
            artifact_checksum_profile=ARTIFACT_CHECKSUM_PROFILE,
            profiles=tuple(profiles),
        )

    def profile(self, profile_id: str) -> WP02SourceProfile:
        matches = [p for p in self.profiles if p.profile_id == profile_id]
        if len(matches) != 1:
            raise WP02MigrationManifestError(f"unknown WP02 source profile: {profile_id!r}")
        return matches[0]

    def select_profile(self, source_schema_kind: str, source_schema_fingerprint: str) -> WP02SourceProfile:
        matches = [
            p for p in self.profiles
            if p.source_schema_kind == source_schema_kind
            and p.source_schema_fingerprint == source_schema_fingerprint
        ]
        if len(matches) != 1:
            raise WP02MigrationManifestError("database source kind/fingerprint has no unique WP02 profile")
        return matches[0]


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise WP02MigrationManifestError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def _require_exact_keys(value: Any, expected: set[str], label: str) -> None:
    if type(value) is not dict:
        raise WP02MigrationManifestError(f"{label} must be an object")
    if set(value) != expected:
        raise WP02MigrationManifestError(f"{label} keys mismatch")


def _non_empty_string(value: Any, label: str) -> str:
    if type(value) is not str or not value.strip():
        raise WP02MigrationManifestError(f"{label} must be a non-empty string")
    return value


def _digest(value: Any, label: str) -> str:
    if type(value) is not str or not _HEX_256.fullmatch(value):
        raise WP02MigrationManifestError(f"{label} must be 64 lowercase hexadecimal characters")
    return value


def _schema_kind(value: Any, label: str) -> str:
    if type(value) is not str or not _SCHEMA_KIND.fullmatch(value):
        raise WP02MigrationManifestError(f"{label} is not a supported WP02 schema kind")
    return value


def _parse_version(value: Any) -> tuple[int, int, int]:
    if type(value) is not str:
        raise WP02MigrationManifestError("minimum_sqlite_version must be a semantic version string")
    match = _VERSION.fullmatch(value)
    if not match:
        raise WP02MigrationManifestError("minimum_sqlite_version must use MAJOR.MINOR.PATCH")
    return tuple(int(part) for part in match.groups())
