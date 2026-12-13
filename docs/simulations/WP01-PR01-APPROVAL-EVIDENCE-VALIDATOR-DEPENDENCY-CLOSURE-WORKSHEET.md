# WP01 PR01 — Approval Evidence Validator Dependency Closure Worksheet

> **RESEARCH WORKSHEET — NOT A LOCKFILE, NOT AN APPROVAL, NOT AN INSTALL AUTHORIZATION**

## 1. Purpose and boundary

This worksheet records the currently visible dependency inputs for the proposed
`jsonschema[format-nongpl]==4.26.0` candidate. It is intended to make the remaining
supply-chain review work explicit. It does not resolve a dependency graph, select
versions for transitive packages, verify artifact hashes, approve licenses, or
authorize dependency-file changes, downloads, installation, imports, execution,
tests, or validator implementation.

Repository baseline: Python 3.12 (`.python-version`).
Existing repository convention: `requirements-canonicalization.txt` pins an exact
version and SHA-256 artifact hash. This worksheet does not alter that file or adopt
its dependency as a precedent for package trust.

## 2. Candidate root

| Field | Current candidate | Status |
|---|---|---|
| Distribution | `jsonschema` | Proposed |
| Version | `4.26.0` | PyPI release metadata currently identifies this as latest |
| Extra | `format-nongpl` | Proposed |
| Requirement | `jsonschema[format-nongpl]==4.26.0` | Not approved |
| Python | `3.12` | Repository baseline; candidate declares Python >=3.10 |
| Wheel | `jsonschema-4.26.0-py3-none-any.whl` | Published artifact |
| Wheel SHA-256 | `d489f15263b8d200f8387e64b4c3a75f06629559fb73deb8fdfb525f2dab50ce` | Root artifact only; not a complete lock |
| Root license | MIT | PyPI metadata; not a transitive license review |

The root wheel hash is recorded as an upstream reference only. No package artifact
has been downloaded or independently hash-verified in this workflow.

## 3. Declared dependency-input inventory

The following names and version constraints are transcribed from the exact upstream
v4.26.0 tag's `pyproject.toml` (blob SHA recorded in §8). These are direct
requirement declarations only, not exact resolved versions and not proof of a fully
resolved dependency graph.

| Layer | Distribution | Declared constraint in surfaced upstream metadata | Exact resolved version | SHA-256 | License | Provenance |
|---|---|---|---|---|---|---|
| Root | `jsonschema` | `==4.26.0` | 4.26.0 candidate | Root wheel hash above only | MIT (PyPI) | PyPI provenance listed; not independently verified here |
| Core | `attrs` | `>=22.2.0` | UNRESOLVED | UNRESOLVED | UNREVIEWED | UNREVIEWED |
| Core | `jsonschema-specifications` | `>=2023.03.6` | UNRESOLVED | UNRESOLVED | UNREVIEWED | UNREVIEWED |
| Core | `referencing` | `>=0.28.4` | UNRESOLVED | UNRESOLVED | UNREVIEWED | UNREVIEWED |
| Core | `rpds-py` | `>=0.25.0` | UNRESOLVED | UNRESOLVED | UNREVIEWED | UNREVIEWED |
| format-nongpl | `fqdn` | No lower bound shown | UNRESOLVED | UNRESOLVED | UNREVIEWED | UNREVIEWED |
| format-nongpl | `idna` | No lower bound shown in v4.26.0 tag metadata | UNRESOLVED | UNRESOLVED | UNREVIEWED | UNREVIEWED |
| format-nongpl | `isoduration` | No lower bound shown | UNRESOLVED | UNRESOLVED | UNREVIEWED | UNREVIEWED |
| format-nongpl | `jsonpointer` | `>1.13` | UNRESOLVED | UNRESOLVED | UNREVIEWED | UNREVIEWED |
| format-nongpl | `rfc3339-validator` | No lower bound shown | UNRESOLVED | UNRESOLVED | UNREVIEWED | UNREVIEWED |
| format-nongpl | `rfc3986-validator` | `>0.1.0` | UNRESOLVED | UNRESOLVED | UNREVIEWED | UNREVIEWED |
| format-nongpl | `rfc3987-syntax` | `>=1.1.0` | UNRESOLVED | UNRESOLVED | UNREVIEWED | UNREVIEWED |
| format-nongpl | `uri-template` | No lower bound shown | UNRESOLVED | UNRESOLVED | UNREVIEWED | UNREVIEWED |
| format-nongpl | `webcolors` | `>=24.6.0` | UNRESOLVED | UNRESOLVED | UNREVIEWED | UNREVIEWED |

The release-tag metadata declares four core dependencies and nine
`format-nongpl` dependencies (thirteen direct dependencies plus the root
package). Their own transitive dependencies have not been enumerated. Do not treat
the fourteen rows above as a complete closure. Distribution names are shown in
normalized form where applicable (for example, `uri_template` is normalized to
`uri-template`).

## 4. Required closure work before any lock can be proposed

For every package in the final resolved closure, including dependencies-of-dependencies:

1. Resolve one exact version under Python 3.12 and the project's supported platform
   policy; record the resolver and resolution inputs.
2. Enumerate every permitted distribution artifact. Prefer compatible wheels under
   repository policy; any source-build requirement must be separately justified.
3. Record SHA-256 for every permitted artifact and verify each hash against the
   downloaded artifact in a controlled review environment.
4. Record normalized package name, exact version, artifact filename, source index,
   project URL, publisher/maintainer, provenance/attestation availability and
   verification result.
5. Record SPDX license expression and the evidence source for every package;
   investigate ambiguous, missing, dual, or non-standard license declarations.
6. Review notices, license texts, source-build tools, platform-specific packages,
   and any GPL/AGPL or otherwise policy-incompatible dependency.
7. Confirm that the selected closure supports Python 3.12 and the intended Windows
   development environment without introducing runtime network behavior.
8. Produce a reproducible, fully hash-pinned lock and have it reviewed before
   requesting any installation authorization.

A package's `format-nongpl` extra name does not establish that every transitive
package or artifact is acceptable under project policy. PyPI provenance is evidence
about artifact origin, not a security audit or license approval.

## 5. Format-checker behavior gate

The validator specification requires `date-time` and `uri` checks. Merely
installing optional format dependencies does not activate format validation. Any
future implementation must explicitly enable the relevant checker and must include
tests proving that missing checker dependencies cannot silently downgrade a required
format check into success.

## 6. Evidence still missing

- Full transitive dependency graph and exact compatible versions.
- Per-artifact SHA-256 hashes for the complete closure.
- Per-package license evidence and policy disposition.
- Provenance/attestation evidence and verification results for each artifact.
- A complete reviewed lockfile and reproducibility procedure.
- Attributable project decision on the dependency candidate.
- A revised implementation authorization request that explicitly covers any
  dependency/lockfile path and installation scope, if approved.

## 7. Current decision and authorization status

- Dependency candidate: **PROPOSED / NOT APPROVED**.
- Dependency closure: **INCOMPLETE / NOT RESOLVED**.
- License/provenance audit: **NOT COMPLETED**.
- Dependency lockfile: **NOT CREATED**.
- Download/install/import/execute/test: **NOT AUTHORIZED / NOT PERFORMED**.
- Validator implementation: **NOT AUTHORIZED / NOT STARTED**.
- F17 technical approval and independent-review statuses: unchanged.
- PR #102: remains Open / Draft / Unmerged.

## 8. Research references

- PyPI project/release metadata: https://pypi.org/project/jsonschema/4.26.0/
- Upstream v4.26.0 dependency metadata: https://github.com/python-jsonschema/jsonschema/blob/v4.26.0/pyproject.toml (retrieved blob SHA `acc2431214d6521f8bdac88bf9aca9af6684ae71`)
- Upstream format-validation documentation: https://python-jsonschema.readthedocs.io/en/stable/validate/
- Upstream changelog: https://github.com/python-jsonschema/jsonschema/blob/main/CHANGELOG.rst

Research references are pointers for subsequent verification. The v4.26.0 tag blob
SHA above identifies the release-specific direct dependency declarations. Third-party
lockfiles found during research may corroborate package metadata or artifact hashes,
but are not adopted as this repository's resolved dependency graph, compatibility
selection, license audit, or reproducible lock.


## 9. Round-one external evidence cross-check — 2026-12-13

This pass checked the release-specific upstream metadata against PyPI release
information and independent third-party lockfile snapshots. It is a metadata
cross-check only; it is not a local dependency resolution or artifact verification.

| Evidence | Observation | Permitted interpretation |
|---|---|---|
| PyPI `jsonschema 4.26.0` release page | Identifies 4.26.0 as the latest release in the surfaced PyPI record; declares MIT and Python >=3.10; lists provenance for both sdist and wheel. | Supports the root candidate's published metadata and provenance availability only. |
| PyPI root wheel | Publishes SHA-256 `d489f15263b8d200f8387e64b4c3a75f06629559fb73deb8fdfb525f2dab50ce`. | Corroborates the recorded upstream checksum; the artifact was not downloaded or independently hashed here. |
| Google Chromium Crossbench `poetry.lock` snapshot | Records jsonschema 4.26.0, the same root wheel and sdist hashes, the four core constraints, and the `format-nongpl` extra declarations. | Independent corroboration of upstream metadata and root hashes; not this repository's resolution, platform selection, or complete extra-enabled lock. |
| Third-party `uv.lock` snapshot | Records jsonschema 4.26.0 and jsonschema-specifications 2025.9.1, including hashes for the latter's wheel and sdist; it also records a referencing dependency. | An observed third-party resolution sample only. It does not establish the correct versions for this repository or close all transitive dependencies. |
| Exact upstream release tag `v4.26.0/pyproject.toml` | Confirms `idna` has no lower bound in this release tag's `format-nongpl` declaration. | The release-tag declaration remains authoritative for this candidate; do not copy a changed constraint from upstream `main` into the 4.26.0 record. |

### Round-one disposition

1. The root release metadata and root artifact hashes have independent
   corroboration, but no local artifact hash verification has occurred.
2. The third-party lock snapshots are useful leads for subsequent package-level
   investigation. They are not adopted as a dependency lock or as evidence that
   their selected versions are compatible with this repository's Windows/Python
   3.12 policy.
3. No evidence in this pass resolves the nine `format-nongpl` package versions,
   their transitive dependencies, all permitted artifacts, or the full license
   and provenance inventory.
4. No lockfile or dependency declaration is created. Candidate remains
   **PROPOSED / NOT APPROVED**; closure remains **INCOMPLETE / NOT RESOLVED**.
5. The implementation authorization request must bind to this revised worksheet
   before any future decision can rely on it.

External cross-check references:
- PyPI release record: https://pypi.org/project/jsonschema/4.26.0/
- Chromium Crossbench lock snapshot:
  https://chromium.googlesource.com/crossbench/+/e8ef493eccddc2e9e968ae3e33714b95b41ff2fc/poetry.lock
- Third-party uv lock snapshot:
  https://github.com/riscv/riscv-unified-db/blob/main/uv.lock

These external records may change or represent different project environments.
They are not normative inputs and must not be used as this repository's lockfile.
