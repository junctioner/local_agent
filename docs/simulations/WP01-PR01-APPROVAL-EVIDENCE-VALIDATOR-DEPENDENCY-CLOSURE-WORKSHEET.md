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


## 10. Round-two core dependency metadata review — 2026-12-13

This round inspects the four core direct dependencies and selected release metadata
for dependency edges. The exact package versions below are **observed release
examples only**, not selected or resolved versions for this repository. No package
artifact was downloaded, installed, or locally hash-verified.

### 10.1 Observed package evidence

| Package | Observed release evidence | Python/platform observation | License/provenance observation | Closure disposition |
|---|---|---|---|---|
| `attrs` | PyPI release `26.1.0`; wheel SHA-256 `c647aa4a12dfbad9333ca4e71fe62ddc36f4e63b2d260a37a8b83d2f043ac309`; sdist SHA-256 `d03ceb89cb322a8fd706d4fb91940737b6642aa36998fe130a9bc96c985eff32`. Exact tag `26.1.0/pyproject.toml` declares `dependencies=[]`. | Release metadata says Python >=3.9 and lists Python 3.12; wheel is `py3-none-any`. | MIT; PyPI reports provenance for both files. Attestation was not independently verified here. | Observed metadata only. Version not selected; wheel hash not independently verified. Development/build dependency groups are not runtime dependencies. |
| `jsonschema-specifications` | PyPI release `2025.9.1`; wheel SHA-256 `98802fee3a11ee76ecaca44429fda8a41bff98b00a0f2838151b113f210cc6fe`; sdist SHA-256 `b540987f239e745613c7a9176f3edb72b832a4ac465cf02712288397832b5e8d`. Exact tag `v2025.9.1/pyproject.toml` declares `referencing>=0.31.0`. | Python >=3.9; classifiers include 3.12; wheel is `py3-none-any`. | MIT; PyPI reports provenance for both files. | Adds an explicit `referencing` dependency edge; version not selected and artifact hashes not independently verified. |
| `referencing` | PyPI release `0.37.0`; wheel SHA-256 `381329a9f99628c9069361716891d34ad94af76e461dcb0335825aecc7692231`; sdist SHA-256 `44aefc3142c5b842538163acb373e24cce6632bd54bdb01b21ad5863489f50d8`. Exact tag `v0.37.0/pyproject.toml` declares `attrs>=22.2.0`, `rpds-py>=0.7.0`, and `typing-extensions>=4.4.0; python_version<'3.13'`. | Python >=3.10; classifiers include 3.12; wheel is `py3-none-any`. | MIT; PyPI reports provenance for both files. | Reveals a conditional runtime edge to `typing-extensions` on Python 3.12, plus attrs/rpds edges. Version not selected. |
| `rpds-py` | PyPI release `0.30.0` page lists CPython 3.12 Windows x86-64 wheel `rpds_py-0.30.0-cp312-cp312-win_amd64.whl`. | A compatible wheel exists for CPython 3.12 / Windows x86-64 for this observed release. This does not establish availability for every Windows architecture or interpreter ABI. | The reviewed page excerpt did not establish the license expression or the specific Windows wheel hash in this pass. | Platform evidence only. Version, license, wheel hash, transitive/native build requirements and provenance verification remain open. |

### 10.2 Newly identified dependency edge

For the observed `referencing 0.37.0` release, the marker
`python_version<'3.13'` applies to Python 3.12. Therefore
`typing-extensions>=4.4.0` must be included in the candidate closure if this
release is selected. This is a conditional dependency, not an optional extra.
The selected version and its own metadata, license, artifacts, hashes and
provenance remain unresolved.

The `jsonschema-specifications 2025.9.1` observed release also depends on
`referencing>=0.31.0`. This independently confirms that `referencing` is
reachable through the core dependency graph, not merely an unrelated package
listed by another project's lockfile.

### 10.3 Exact release-source identifiers

The following upstream source blobs were retrieved through GitHub for this pass:

| Source | Tag/ref | Blob SHA |
|---|---|---|
| `python-jsonschema/jsonschema-specifications/pyproject.toml` | `v2025.9.1` | `184f815fd3a7520b62a8c7177294570e6a76cc89` |
| `python-jsonschema/referencing/pyproject.toml` | `v0.37.0` | `48a09af1670ff404ac4f8fe7d996980fff86d391` |
| `python-attrs/attrs/pyproject.toml` | `26.1.0` | `a4f255ac0875af76e4edb43a75bd6ac7d1f3f59a` |

The release-specific declarations above are distinguished from PyPI's observed
release artifact metadata. Build-system requirements and development dependency
groups in upstream `pyproject.toml` are not runtime dependencies unless the
selected installation path requires source builds; source-build requirements
must be reviewed separately.

### 10.4 Round-two disposition

- Core package metadata has been partially cross-checked against exact upstream
  release tags and PyPI release records.
- `typing-extensions` has been added to the dependency graph as a conditional
  Python 3.12 runtime dependency when the observed `referencing 0.37.0` line is
  used.
- No exact versions have been selected for this repository. Observed releases
  are not a resolver output and are not proposed as a lock.
- `rpds-py` still requires Windows wheel hash, license, source/provenance and
  native build review.
- The format-extra dependency subtree (nine packages) remains unreviewed.
- Full transitive closure, all permitted artifact hashes, license/provenance
  inventory, and reproducible lock remain incomplete.
- Candidate remains **PROPOSED / NOT APPROVED**. No dependency files, lockfiles,
  downloads, installs, imports, executions or tests are authorized or performed.


## 11. Round-three native-wheel and format-extra review — 2026-12-13

### 11.1 `rpds-py 0.30.0`: native extension and build boundary

Exact upstream release-tag files were retrieved:

| File | Ref | Blob SHA | Finding |
|---|---|---|---|
| `crate-py/rpds/pyproject.toml` | `v0.30.0` | `c96f3d4efa81dada24104198ebcabc00811727c3` | MIT; Python >=3.10; build backend is maturin; build requirement `maturin>=1.9,<2.0`. |
| `crate-py/rpds/Cargo.toml` | `v0.30.0` | `80fa6f8d3e5e52059b8f5a4e6c3012af132377d6` | Rust crate depends on `rpds = 1.2.0`, `archery = 1.2.2`, and PyO3 `0.27.2`. |

The upstream project metadata establishes MIT licensing for the Python
distribution. The CPython 3.12 Windows x86-64 wheel observed on PyPI is the
preferred candidate artifact class for the stated environment, but this review
did not retrieve or hash the artifact bytes. Its exact SHA-256, provenance
attestation, ABI/platform tag and release-file metadata still need to be
recorded from the canonical PyPI release file record.

The Rust crates and maturin are relevant to source-build reproducibility and
must be inventoried if source distributions or local builds are allowed. They
are not automatically additional Python runtime dependencies when installing
a compatible prebuilt wheel. No assumption is made that a wheel exists for
Windows ARM64, 32-bit Windows, PyPy, or other interpreter/architecture pairs.

### 11.2 Format checker dependency semantics

The jsonschema 4.26.0 format documentation identifies the format-to-package
mapping, including:
- `hostname` -> `fqdn`
- `idn-hostname` -> `idna`
- `duration` -> `isoduration`
- `json-pointer` and `relative-json-pointer` -> `jsonpointer`
- `date-time` and `time` -> `rfc3339-validator`
- `uri` and `uri-reference` -> `rfc3986-validator` or the `rfc3987` family
- `iri` and `iri-reference` -> `rfc3987` or `rfc3987-syntax`
- `uri-template` -> `uri-template`
- `color` -> `webcolors`

The documentation warns that if a required checker dependency is absent, the
format checker may accept the format without raising an error. Therefore merely
constructing a FormatChecker is not evidence that every required format is
actually checked. The eventual validator design must define its required format
set and test missing-checker behavior explicitly. This remains a design/test
requirement, not an instruction to install or execute packages now.

### 11.3 Round-three disposition

- `rpds-py` is MIT according to its exact release-tag project metadata.
- The selected Windows wheel's exact hash and canonical PyPI file provenance
  remain unverified; source-build inputs require a separate inventory.
- The format mapping and silent-missing-checker risk are documented.
- No versions were selected for this repository; no lock was resolved.
- No dependency or lockfile was created, and no artifact was downloaded,
  installed, imported, executed or tested.
- Candidate remains **PROPOSED / NOT APPROVED**; dependency closure remains
  **INCOMPLETE / NOT RESOLVED**; implementation remains **NOT AUTHORIZED**.
