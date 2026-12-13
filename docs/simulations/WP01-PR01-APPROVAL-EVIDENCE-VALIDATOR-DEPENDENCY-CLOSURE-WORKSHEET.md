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


## 12. Round-four format-extra package metadata and dependency-edge review — 2026-12-13

> **Round-four research result — direct package review completed at metadata level; full dependency closure and artifact verification remain incomplete.**
>
> Versions below are observed published releases for research. They are not resolver-selected versions for this repository and must not be copied into a lockfile without a controlled Python 3.12 / Windows resolution.

### 12.1 Nine direct dependencies: release metadata snapshot

| Direct package | Observed release | Python compatibility evidence | License evidence | Runtime dependency evidence | Artifact/provenance status |
|---|---:|---|---|---|---|
| `fqdn` | 1.6.0 | PyPI Requires-Python excludes obsolete Python 3.0–3.4 and supports 3.12 classifier | MPL-2.0 SPDX expression | PyPI page did not expose a Requires-Dist edge in the reviewed record; absence is not treated as proof of zero dependencies until wheel METADATA is inspected | Universal wheel; SHA-256 `6c793c312ccfa29981e1135b3ef5e1277ebe639731a6b0f7350d90e96e63f0b4`; PyPI provenance reported |
| `idna` | 3.22 | Python >=3.10; Python 3.12 classifier | BSD-3-Clause | No required runtime dependency shown in the surfaced PyPI release record; confirm from wheel METADATA before closure | Universal wheel; SHA-256 `31a31af1332d71003834bba75d6ace36b5c68932a27e803d745d3fb0e78988e4`; PyPI provenance reported |
| `isoduration` | 20.11.0 | Python >=3.7 | ISC | `arrow>=0.15.0` | Universal wheel; SHA-256 `b2904c2a4228c3d44f409c8ae8e2370eb21a26f7ac2ec5446df141dde3452042`; no PyPI provenance shown |
| `jsonpointer` | 3.12 | Python >=3.10; Python 3.12 classifier | BSD-3-Clause | No required runtime dependency shown in surfaced PyPI record; confirm wheel METADATA | Universal wheel; SHA-256 `89f391335ee2719ae72149e1bf30a4d4c7c5d92f15a3f53faa8d20cc7c6c7f19`; PyPI provenance reported |
| `rfc3339-validator` | 0.1.4 | Python >=2.7 with obsolete Python exclusions; PyPI classifiers list through 3.8, so explicit Python 3.12 project support is not demonstrated by classifiers | MIT | `six` (corroborated by PyPI download-stat metadata and piwheels dependency listing; exact wheel METADATA still required) | Pure-Python wheel exists; exact SHA-256 and PyPI provenance verification remain open |
| `rfc3986-validator` | 0.1.1 | Python >=2.7 with obsolete Python exclusions; classifiers list through 3.8, so explicit Python 3.12 project support is not demonstrated by classifiers | MIT | No runtime dependency identified in surfaced PyPI record; confirm exact wheel METADATA | Exact wheel SHA-256 and provenance verification remain open |
| `rfc3987-syntax` | 1.1.0 | Python >=3.9 | MIT | `lark` runtime dependency; downstream OS package metadata reports `lark>=1.2.2`, to be confirmed against the exact PyPI wheel METADATA | Universal wheel SHA-256 `6c3d97604e4c5ce9f714898e05401a0445a641cfa276432b0a648c80856f6a3f`; PyPI page reports no Trusted Publishing provenance |
| `uri-template` | 1.3.0 | Python >=3.7; classifiers surfaced through 3.11, so explicit 3.12 classifier evidence is absent | MIT | No required runtime dependency identified in surfaced release metadata; confirm exact wheel METADATA | Universal wheel exists; exact SHA-256 and provenance verification remain open; PyPI page reports no provenance |
| `webcolors` | 25.10.0 | Python >=3.10; Python 3.12 classifier and official documentation support 3.12 | BSD-3-Clause | PyPI metadata intelligence reports zero required runtime dependencies for this release | Universal wheel SHA-256 `032c727334856fc0b968f63daa252a1ac93d33db2f5267756623c210e57a4f1d`; no provenance reported for the release files |

### 12.2 Newly visible transitive dependency branches

The following are dependency edges, not a complete pinned closure:

1. `isoduration 20.11.0 -> arrow>=0.15.0`. The observed `arrow 1.4.0` release declares runtime dependencies including `python-dateutil` and `tzdata` (with conditional/backport compatibility branches visible in package metadata). The complete Python 3.12 marker evaluation and the transitive edges of `python-dateutil`, `six`, and `tzdata` remain to be resolved from exact release METADATA.
2. `rfc3339-validator 0.1.4 -> six`. `six` is therefore part of the candidate closure if this validator release is selected. Its exact version, hash, license evidence, and artifact provenance remain unresolved.
3. `rfc3987-syntax 1.1.0 -> lark`. Lark's exact version constraint must be read from the published wheel METADATA; a downstream ports record reports `lark>=1.2.2`. The observed `lark 1.3.1` release publishes a universal wheel, but its exact hash and provenance are not yet verified against the selected resolver graph.
4. The other six packages have no additional required runtime edge established by the reviewed public records in this pass. This is an evidence gap, not a claim that all six are dependency-free. Their exact wheel `METADATA` records must be inspected before closure can be declared.

### 12.3 License and policy finding

The `format-nongpl` extra does **not** mean that every package is permissively licensed under a narrow MIT/BSD/Apache-only policy. In particular, the observed `fqdn 1.6.0` release declares **MPL-2.0**, a file-level weak-copyleft license. The project has not supplied a license policy that states whether MPL-2.0 is acceptable. This requires an explicit policy disposition; do not silently treat the extra name as a license approval.

Other observed direct-package license expressions include BSD-3-Clause (`idna`, `jsonpointer`, `webcolors`), MIT (`rfc3339-validator`, `rfc3986-validator`, `rfc3987-syntax`, `uri-template`), and ISC (`isoduration`). The `arrow` transitive branch reports Apache-2.0 in its surfaced PyPI metadata. These are release metadata observations, not a completed legal review of every distribution file, bundled notice, or source-build input.

### 12.4 Round-four evidence references

- PyPI fqdn 1.6.0: https://pypi.org/project/fqdn/1.6.0/
- PyPI idna 3.22: https://pypi.org/project/idna/3.22/
- PyPI isoduration 20.11.0: https://pypi.org/project/isoduration/20.11.0/
- PyPI jsonpointer 3.12: https://pypi.org/project/jsonpointer/3.12/
- PyPI rfc3339-validator: https://pypi.org/project/rfc3339-validator/
- PyPI rfc3986-validator: https://pypi.org/project/rfc3986-validator/
- PyPI rfc3987-syntax 1.1.0: https://pypi.org/project/rfc3987-syntax/
- PyPI uri-template 1.3.0: https://pypi.org/project/uri-template/1.3.0/
- PyPI webcolors 25.10.0: https://pypi.org/project/webcolors/25.10.0/
- PyPI arrow 1.4.0: https://pypi.org/project/arrow/1.4.0/
- PyPI lark 1.3.1: https://pypi.org/project/lark/1.3.1/
- Python packaging core metadata (Requires-Dist and environment markers): https://packaging.python.org/en/latest/specifications/core-metadata/
- Supplementary dependency corroboration for `rfc3339-validator -> six`: https://www.piwheels.org/project/rfc3339-validator/
- Supplementary dependency corroboration for `rfc3987-syntax -> lark`: https://daemonports.org/www/py-rfc3987-syntax/
- Supplementary dependency corroboration for `isoduration -> arrow`: https://daemonports.org/midnightbsd/devel/py-isoduration/

### 12.5 Round-four disposition

- All nine direct extra packages now have an observed release, compatibility/licensing snapshot, and an initial runtime-edge disposition.
- Three additional transitive branches are now explicit: `arrow` (+ its runtime dependencies), `six`, and `lark`.
- The MPL-2.0 declaration for `fqdn` requires an explicit project license-policy decision.
- Direct wheel metadata has not been downloaded and inspected locally; several exact wheel hashes and provenance records remain missing.
- Exact version resolution, marker evaluation for Python 3.12 on Windows, all transitive package metadata, all permitted artifact hashes, license notices, provenance verification, and lock reproducibility remain incomplete.
- This worksheet remains research only. No dependency versions are selected, no lockfile is created, and no download/install/import/execute/test is authorized or performed.
- Candidate remains **PROPOSED / NOT APPROVED**; dependency closure remains **INCOMPLETE / NOT RESOLVED**; validator implementation remains **NOT AUTHORIZED / NOT STARTED**.


## 13. Round-five transitive-edge, wheel-integrity-metadata and provenance review — 2026-12-13

This round used publicly displayed PyPI release metadata/pages and supplementary package-index records. No package archive was downloaded, no wheel METADATA was extracted locally, and no hash was independently recomputed. Therefore every checksum below is a **publisher-displayed PyPI SHA-256 observation**, not a locally verified digest or a lockfile entry.

### 13.1 Newly confirmed/strengthened dependency edges

| Parent / candidate release | Observed edge or disposition | Evidence quality / remaining limitation |
|---|---|---|
| `rfc3339-validator 0.1.4` | Runtime edge to `six` | PyPI Stats and piwheels both report `six`; exact wheel METADATA was not extracted locally. |
| `arrow 1.4.0` | Runtime edges include `python-dateutil` and `tzdata`; public package metadata reports `backports-zoneinfo` in the dependency set | A third-party lock corroborates `python-dateutil>=2.7.0` and `tzdata` marker `python_version >= "3.9"`. Exact release-tag METADATA and marker for `backports-zoneinfo` still require primary-source inspection. For Python 3.12, `tzdata` is in scope under that marker; do not infer that `backports-zoneinfo` is in scope without verifying its marker. |
| `python-dateutil 2.9.0.post0` | No additional runtime edge is asserted in this round | Exact wheel METADATA not inspected; do not infer a dependency-free package. |
| `uri-template 1.3.0` | PyPI Stats shows optional development/tooling extras; no required runtime edge surfaced in that summary | Exact wheel METADATA still needs inspection; optional extras are not runtime closure unless explicitly selected. |
| `rfc3986-validator 0.1.1` | PyPI page reports no required dependencies; piwheels independently reports none | Python requirement is `>=2.7` excluding Python 3.0–3.4, but published classifiers stop at Python 3.8. Python 3.12 compatibility is not established by a classifier; package is pure Python, but still requires explicit compatibility review/testing before selection. |

The `isoduration -> arrow` and `rfc3987-syntax -> lark` branches remain as previously identified. Their exact selected versions, all nested dependency edges, marker evaluation and artifact evidence remain unresolved.

### 13.2 Public release metadata snapshots and displayed wheel hashes

| Candidate release (observed only; not selected) | License / Python metadata snapshot | PyPI wheel SHA-256 | Provenance |
|---|---|---|---|
| `rfc3339-validator 0.1.4` | MIT; `Requires-Python >=2.7` excluding 3.0–3.4; classifiers only through 3.8 | `24f6ec1eda14ef823da9e36ec7113124b39c04d50a4d3d3a3c2859577e7791fa` | None shown |
| `rfc3986-validator 0.1.1` | MIT; `Requires-Python >=2.7` excluding 3.0–3.4; classifiers only through 3.8 | `2f235c432ef459970b4306369336b9d5dbdda31b510ca1e327636e01f528bfa9` | None shown |
| `uri-template 1.3.0` | MIT; published as universal Python 3 wheel; prior page metadata reports Python >=3.7 | `a44a133ea12d44a0c0f06d7d42a52d71282e77e2f937d8abd5655b8d56fc1363` | None shown |
| `six 1.17.0` | MIT; supports Python 2.7 and 3.3+ | `4721f391ed90541fddacab5acf947aa0d3dc7d27b2e1e8eda2be8970586c3274` | None shown |
| `arrow 1.4.0` | Apache-2.0; Python >=3.8; classifiers include 3.12 | `749f0769958ebdc79c173ff0b0670d59051a535fa26e8eba02953dc19eb43205` | None shown |
| `python-dateutil 2.9.0.post0` | Dual Apache-2.0 / BSD-3-Clause; classifiers include 3.12 | `a8b2bc7bffae282281c8140a97d3aa9c14da0b136dfe83f850eea9a5f7470427` | None shown |
| `tzdata 2025.3` | Apache-2.0; universal Python wheel | `06a47e5700f3081aab02b2e513160914ff0694bce9947d6b76ebd6bf57cfc5d1` | Full PyPI provenance shown |
| `fqdn 1.6.0` | MPL-2.0; universal Python 3 wheel | `6c793c312ccfa29981e1135b3ef5e1277ebe639731a6b0f7350d90e96e63f0b4` | Full PyPI provenance shown |

The `fqdn` MPL-2.0 license remains a policy decision point. A PyPI provenance attestation establishes publisher/build identity for the listed artifact, not that the project has accepted its license or audited its code. `tzdata` has a PyPI publish attestation for its displayed wheel, but its exact compatibility/selection in the complete graph still depends on resolver output and markers.

### 13.3 Key round-five conclusions

1. The `rfc3339-validator -> six` edge is now corroborated by two package-index views. Both candidate releases remain old, with classifiers ending at Python 3.8; this is a compatibility-review flag, not proof of incompatibility.
2. The `arrow` branch adds at least `python-dateutil` and `tzdata`. A public third-party lock records the `tzdata` marker for Python >=3.9, but is corroborative only and is not adopted as this repository's lock or authoritative dependency selection.
3. Displayed hashes now exist for several previously unresolved wheels. They are still not a complete artifact allowlist: other package artifacts, sdist-vs-wheel policy, platform-specific wheels, all transitive packages, and local digest verification remain open.
4. Provenance is uneven. PyPI shows attestations for the observed `fqdn` and `tzdata` releases; it shows no provenance for the observed `six`, `arrow`, `python-dateutil`, `uri-template`, `rfc3339-validator`, and `rfc3986-validator` releases.
5. No version in this table is selected for the proposed dependency graph. No complete Python 3.12 / Windows resolver run, exact METADATA extraction, transitive closure, license notice review, provenance verification, or reproducible-lock check has been performed.

### 13.4 Round-five evidence references

- PyPI rfc3339-validator 0.1.4: https://pypi.org/project/rfc3339-validator/0.1.4/
- PyPI rfc3986-validator 0.1.1: https://pypi.org/project/rfc3986-validator/0.1.1/
- PyPI uri-template 1.3.0: https://pypi.org/project/uri-template/1.3.0/
- PyPI six 1.17.0: https://pypi.org/project/six/1.17.0/
- PyPI arrow 1.4.0: https://pypi.org/project/arrow/1.4.0/
- PyPI python-dateutil 2.9.0.post0: https://pypi.org/project/python-dateutil/2.9.0.post0/
- PyPI tzdata 2025.3: https://pypi.org/project/tzdata/2025.3/
- PyPI fqdn 1.6.0: https://pypi.org/project/fqdn/1.6.0/
- Supplementary rfc3339-validator dependency listing: https://www.piwheels.org/project/rfc3339-validator/
- Supplementary rfc3986-validator dependency listing: https://www.piwheels.org/project/rfc3986-validator/
- Supplementary arrow dependency listing: https://www.piwheels.org/project/arrow/
- Supplementary third-party arrow lock metadata (corroboration only): https://gitea.onecluster.org/OneTeam/NaliiaDev/src/branch/main/poetry.lock

### 13.5 Round-five disposition

- Additional dependency edges: partially corroborated; exact release METADATA extraction remains outstanding.
- Candidate exact versions: NOT SELECTED.
- Python 3.12 / Windows complete resolution: NOT PERFORMED.
- Complete transitive closure: INCOMPLETE.
- Wheel hashes: some publisher-displayed hashes catalogued; none independently verified in this workflow.
- Provenance: mixed and incomplete.
- License audit: INCOMPLETE; `fqdn` MPL-2.0 requires explicit policy disposition.
- Lockfile: NOT CREATED.
- Download/install/import/execute/test: NOT AUTHORIZED / NOT PERFORMED.
- Candidate `jsonschema[format-nongpl]==4.26.0`: **PROPOSED / NOT APPROVED**.
- Validator implementation: **NOT AUTHORIZED / NOT STARTED**.


## 14. Round-six remaining direct-extra branch and license-metadata conflict review — 2026-12-13

This round examines the remaining `isoduration -> arrow` and `rfc3987-syntax -> lark` branches and revisits the direct `jsonpointer` and `webcolors` package metadata. Sources are public PyPI release pages and project documentation. No archive was downloaded or locally inspected.

### 14.1 `isoduration -> arrow` branch

- PyPI package statistics report `arrow` as a required dependency of `isoduration 20.11.0`.
- The observed `isoduration 20.11.0` release publishes a universal Python 3 wheel with displayed SHA-256 `b2904c2a4228c3d44f409c8ae8e2370eb21a26f7ac2ec5446df141dde3452042`; no PyPI provenance is shown.
- PyPI metadata reports ISC license and Python >=3.7 for isoduration.
- The `arrow 1.4.0` branch was previously observed to require `python-dateutil` and `tzdata`; its wheel hash and metadata are in §13.
- Therefore the branch includes at least `isoduration -> arrow -> (python-dateutil, tzdata)`. Exact selected versions, all markers and complete nested closure remain unresolved. The displayed `isoduration` wheel checksum is publisher metadata only, not independently verified.

### 14.2 `rfc3987-syntax -> lark` branch and license conflict

- The PyPI project description for `rfc3987-syntax` explicitly says it is powered by Lark and describes its license as MIT.
- The same PyPI project page's classifier section reports **Apache Software License**, while the page's license-expression field reports **MIT**. This is an internal metadata inconsistency that must be resolved against the exact release artifact's license files and authoritative upstream release tag before any license approval.
- The project description states that the package validates RFC 3987 ABNF syntax only and does not itself validate several semantic requirements (including NFC normalization, BiDi constraints, port ranges and context-aware percent-encoding). This is a functional scope limitation relevant to the proposed URI format checker; it must not be mistaken for full IRI semantic validation.
- The observed `lark 1.3.1` release reports MIT and Python >=3.8. Its universal wheel displayed SHA-256 is `c629b661023a014c37da873b4ff58a817398d12635d3bbb2c5a03be7fe5d1e12`; no PyPI provenance is shown.
- PyPI reports the `rfc3987-syntax 1.1.0` release as Python >=3.9 and license expression MIT, but its classifier also says Apache. Its exact wheel artifact hash and provenance remain as previously catalogued / unresolved in the earlier round-four record.
- The prior worksheet notes a lower-bound constraint `lark>=1.2.2` from a downstream package record; the exact `rfc3987-syntax 1.1.0` wheel METADATA must still be inspected to confirm the authoritative `Requires-Dist` entry and marker.
- Consequently, the branch is **not license-cleared** despite the MIT license-expression field. The discrepancy is an explicit blocker for the package-license inventory.

### 14.3 Direct-package spot checks

| Candidate release (observed only) | PyPI metadata / compatibility | Displayed wheel SHA-256 | Provenance |
|---|---|---|---|
| `jsonpointer 3.12` | PyPI release metadata includes a Python 3 universal wheel; earlier metadata snapshot reports BSD-3-Clause and Python >=3.10 | `89f391335ee2719ae72149e1bf30a4d4c7c5d92f15a3f53faa8d20cc7c6c7f19` | Full PyPI provenance shown |
| `webcolors 25.10.0` | BSD-3-Clause; Python >=3.10; official documentation lists Python 3.12 among tested/supported versions | `032c727334856fc0b968f63daa252a1ac93d33db2f5267756623c210e57a4f1d` | None shown |
| `lark 1.3.1` | MIT; Python >=3.8 | `c629b661023a014c37da873b4ff58a817398d12635d3bbb2c5a03be7fe5d1e12` | None shown |
| `isoduration 20.11.0` | ISC; Python >=3.7 | `b2904c2a4228c3d44f409c8ae8e2370eb21a26f7ac2ec5446df141dde3452042` | None shown |

### 14.4 Round-six conclusions and outstanding evidence

1. The `isoduration -> arrow` branch is corroborated, but all exact transitive choices and the full `arrow` marker set still require exact release metadata and a reproducible Python 3.12 / Windows resolver report.
2. The `rfc3987-syntax` license metadata conflict (MIT expression vs Apache classifier) is a concrete unresolved license blocker. Do not mark this package MIT-cleared based on only one metadata field.
3. The `rfc3987-syntax` project itself documents semantic validation limitations; the validator specification must define whether URI checking requires syntax only or additional RFC 3987 semantic checks. This is a design/approval question, not a dependency-resolution result.
4. `jsonpointer 3.12` has a PyPI provenance attestation for the displayed wheel; `webcolors 25.10.0`, `lark 1.3.1` and `isoduration 20.11.0` do not show PyPI provenance on the observed release pages.
5. No exact package versions are selected, no complete closure is claimed, no package license is approved, and no lockfile or dependency installation is authorized.

### 14.5 Round-six evidence references

- PyPI isoduration 20.11.0: https://pypi.org/project/isoduration/20.11.0/
- PyPI isoduration metadata: https://pypi.org/project/isoduration/
- PyPI rfc3987-syntax: https://pypi.org/project/rfc3987-syntax/
- PyPI lark 1.3.1: https://pypi.org/project/lark/1.3.1/
- PyPI jsonpointer 3.12: https://pypi.org/project/jsonpointer/3.12/
- PyPI webcolors 25.10.0: https://pypi.org/project/webcolors/25.10.0/
- webcolors official Python support matrix: https://webcolors.readthedocs.io/en/stable/install.html
- PyPA core metadata specification (license expression/classifier and Requires-Dist semantics): https://packaging.python.org/en/latest/specifications/core-metadata/

### 14.6 Round-six disposition

- Remaining dependency branches: partially corroborated; exact release metadata still required.
- `rfc3987-syntax` license metadata: **CONFLICT / NOT CLEARED**.
- URI semantic-validation scope: **REQUIRES NORMATIVE DECISION**.
- Python 3.12 / Windows complete resolver: NOT PERFORMED.
- Complete transitive closure: INCOMPLETE.
- Artifact hashes: publisher-displayed only; no local verification.
- Provenance and license audit: INCOMPLETE.
- Lockfile: NOT CREATED.
- Download/install/import/execute/test: NOT AUTHORIZED / NOT PERFORMED.
- Candidate remains **PROPOSED / NOT APPROVED**; Validator implementation remains **NOT AUTHORIZED / NOT STARTED**.


## 15. Round-seven primary-source reconciliation and Python 3.12 marker audit — 2026-12-13

### 15.1 `rfc3987-syntax 1.1.0`: license-field conflict narrowed

The upstream GitHub project currently exposes:
- `pyproject.toml` with `version = "1.1.0"`, `license = "MIT"`, `license-files = ["LICEN[CS]E*"]`, and runtime dependency `lark>=1.2.2`.
- A repository `LICENSE` file containing the MIT License and copyright notice.
- A classifier that still says `OSI Approved :: Apache Software License`.

This establishes that the upstream source metadata and checked-in license text both identify MIT, while the classifier is stale/inconsistent. The previous wording “MIT expression vs Apache classifier” should therefore be refined: the source repository gives a coherent MIT declaration and license file, and the classifier appears erroneous. However, the current repository view is `main`, not a verified immutable release tag/commit corresponding to the PyPI 1.1.0 artifacts. The PyPI 1.1.0 wheel and sdist both show **no provenance**. No artifact was downloaded, unpacked, or compared with the repository source.

**Disposition:** project-source license evidence = MIT; metadata classifier = inconsistent; exact release-artifact/source correspondence = NOT VERIFIED; artifact provenance = NOT PRESENT. Do not call the release fully license/provenance cleared until the exact release commit/tag and artifact contents are reconciled. The required dependency `lark>=1.2.2` is confirmed by upstream `pyproject.toml`; the exact release's wheel METADATA has not been extracted locally.

### 15.2 Arrow 1.4.0: Python 3.12 environment markers

A public third-party lock entry for the exact `arrow 1.4.0` wheel records:
- `python-dateutil>=2.7.0` unconditionally;
- `backports-zoneinfo==0.2.1 ; python_full_version < '3.9'`;
- `tzdata ; python_full_version >= '3.9'`.

This corroborates the marker interpretation for Python 3.12: `tzdata` is in scope and `backports-zoneinfo` is not. Arrow's PyPI metadata independently reports Python >=3.8 and classifiers through Python 3.14. However, the lock entry is third-party corroboration, not the authoritative artifact metadata or a locally reproduced resolver result.

The branch can therefore be represented as:
`isoduration -> arrow -> python-dateutil + tzdata` for Python 3.12, with `backports-zoneinfo` excluded by its marker. Exact selected versions, full transitive metadata and artifact allowlisting remain unresolved.

### 15.3 Provenance and age observations for the branch

- `isoduration 20.11.0` (2020) and `arrow 1.4.0` (2025) show no PyPI provenance for the observed release artifacts.
- `python-dateutil 2.9.0.post0` (2024) shows no PyPI provenance for the observed wheel/sdist.
- `tzdata 2025.3` (2025) shows full PyPI provenance, with an attested wheel hash and a GitHub Actions publishing identity.
- A publisher checksum or a pure-Python universal wheel is not a substitute for provenance, compatibility testing, or independent artifact verification.
- PyPI pages also show newer releases of `tzdata` and `python-dateutil` in the current 2026 catalog. Those newer releases are not adopted as candidate versions here; selecting them requires checking the exact `Requires-Dist` constraints and compatibility with the parent packages.

### 15.4 Round-seven evidence references

- Upstream rfc3987-syntax source `pyproject.toml`: https://github.com/willynilly/rfc3987-syntax/blob/main/pyproject.toml
- Upstream rfc3987-syntax `LICENSE`: https://github.com/willynilly/rfc3987-syntax/blob/main/LICENSE
- PyPI rfc3987-syntax release metadata and provenance: https://pypi.org/project/rfc3987-syntax/
- Arrow 1.4.0 PyPI metadata, Python classifiers and provenance: https://pypi.org/project/arrow/1.4.0/
- Third-party exact Arrow 1.4.0 lock entry (corroboration only): https://github.com/jupyter-ai-contrib/jupyter-ai-claude-code/blob/main/pixi.lock
- isoduration 20.11.0 release metadata: https://pypi.org/project/isoduration/20.11.0/
- python-dateutil 2.9.0.post0 release metadata: https://pypi.org/project/python-dateutil/2.9.0.post0/
- tzdata 2025.3 provenance: https://pypi.org/project/tzdata/2025.3/

### 15.5 Round-seven disposition

- `rfc3987-syntax` project-source license: **MIT SUPPORTED BY CURRENT SOURCE**.
- `rfc3987-syntax` PyPI classifier: **INCONSISTENT / LIKELY STALE**.
- Exact release source/artifact correspondence: NOT VERIFIED; no provenance on observed 1.1.0 files.
- `rfc3987-syntax -> lark>=1.2.2`: confirmed in current upstream pyproject; exact artifact METADATA not locally inspected.
- Arrow Python 3.12 marker interpretation: `tzdata` in scope; `backports-zoneinfo` excluded, based on third-party exact-version lock corroboration; authoritative artifact verification outstanding.
- Full transitive closure and exact Python 3.12 / Windows resolution: INCOMPLETE / NOT PERFORMED.
- Artifact downloads, hash recomputation, provenance verification, license legal review and compatibility tests: NOT PERFORMED.
- No dependency versions selected; no lockfile created; no installation or implementation authorized.
- Candidate remains **PROPOSED / NOT APPROVED**; Validator implementation remains **NOT AUTHORIZED / NOT STARTED**.


## 16. Round-eight schema-driven format dependency minimization — 2026-12-13

### 16.1 Actual schema format inventory

The current schema blob `f365561a13e45326bfd81b6c1f58a019f8975d53`
was inspected directly. Its complete `format` keyword inventory is:

| Format | Schema locations | Required checker behavior |
|---|---|---|
| `uri` | `$defs.evidenceBase.properties.source.properties.url`; `$defs.reviewerAppointment.properties.reviewer_acceptance_source` | Reject malformed URI strings |
| `date-time` | `$defs.evidenceBase.properties.recorded_at`; `$defs.implementationAuthorization.properties.expires_at` | Reject malformed RFC 3339 date-time strings |

No other `format` value occurs in this schema. The validator specification's required
format set (`date-time`, `uri`) therefore matches the actual schema inventory.

### 16.2 Exact v4.26.0 checker implementation

The exact upstream tag `v4.26.0` source file
`python-jsonschema/jsonschema/jsonschema/_format.py` was retrieved
(blob SHA `5efda86e6fda76fb7a9c226299eb6b843f40d4c0`).

Its import/registration logic establishes:

- `date-time` is registered only when `rfc3339_validator` imports successfully;
  the checker calls `validate_rfc3339`.
- `uri` is registered through this precedence:
  1. If `rfc3987` imports, it is used for URI parsing.
  2. Otherwise, if `rfc3986_validator` imports, `validate_rfc3986(..., rule="URI")`
     is registered.
  3. If neither dependency imports, no `uri` checker is registered.
- `rfc3987_syntax` is used by this source for `iri` and `iri-reference`, not
  as the fallback implementation for `uri`.
- `FormatChecker.check` returns without error for an unknown/unregistered format.
  Therefore a missing optional checker dependency silently disables that format check.

The source confirms that the current schema's two format checks do not require the
other seven direct packages in the `format-nongpl` extra. For this schema's exact
format set, the narrow checker dependency inputs are `rfc3339-validator` and
`rfc3986-validator`, alongside the core `jsonschema` dependency graph.
This is a dependency-input reduction finding, not a resolved version selection.

### 16.3 Narrow candidate and fail-closed requirements

A narrower candidate for project decision is:

- Core: `jsonschema==4.26.0` (without the broad format extra).
- Explicit checker dependencies: exact, separately pinned versions of
  `rfc3339-validator` and `rfc3986-validator`.
- Transitive dependencies, including any dependency of `rfc3339-validator`,
  must be fully enumerated and reviewed.
- `rfc3987-syntax` is not required for the current `uri` format path when
  `rfc3986-validator` is present; it is not proposed in the narrow candidate.
- The broad `jsonschema[format-nongpl]==4.26.0` candidate remains a documented
  fallback only, not the preferred scope.

Any implementation must instantiate a checker limited to the required formats and
fail initialization unless both `date-time` and `uri` are actually registered.
It must also include negative tests proving invalid values are rejected and that
removing either checker dependency causes startup failure, not silent acceptance.
This check must be performed before validating records. The exact API and test
design remain subject to separate implementation review; no code is authorized here.

### 16.4 Round-eight disposition

- Actual schema format inventory: **2 formats / 4 schema locations**.
- Exact upstream checker mapping: **SOURCE-VERIFIED** for v4.26.0.
- Broad extra packages not needed for current schema formats: **7 of 9 direct
  extra entries are outside the required checker set**; the two relevant packages
  are `rfc3339-validator` and `rfc3986-validator`.
- Narrow candidate: **PROPOSED FOR DECISION / NOT APPROVED**.
- Exact versions, full transitive closure, hashes, licenses, provenance and
  Python 3.12/Windows artifact compatibility: **UNRESOLVED**.
- No dependency resolution, download, installation, import, execution, tests or
  lockfile creation performed.
- Implementation remains **NOT AUTHORIZED / NOT STARTED**.
- F17 unchanged; PR #102 remains Open / Draft / Unmerged.

Primary-source references:
- Exact release source:
  https://github.com/python-jsonschema/jsonschema/blob/v4.26.0/jsonschema/_format.py
- Versioned format-validation documentation:
  https://python-jsonschema.readthedocs.io/en/stable/validate/
- Exact release metadata:
  https://github.com/python-jsonschema/jsonschema/blob/v4.26.0/pyproject.toml

The documentation's general table describes `uri` as requiring `rfc3987` or
`rfc3986-validator`; the exact v4.26.0 source resolves the branch precedence.
The actual checker behavior must be validated against the pinned environment during
a separately authorized implementation. This worksheet remains research, not a lock.


## 17. Round-nine checker-package and transitive dependency audit — 2026-12-13

### 17.1 Observed release candidates

The two direct checker packages currently exposed by PyPI are old, universal pure-Python
releases. The versions below are observed candidate artifacts, not selected or
approved pins.

| Distribution | Observed release | Published files | PyPI SHA-256 (wheel) | PyPI SHA-256 (sdist) | License / Python metadata | Provenance |
|---|---|---|---|---|---|---|
| rfc3339-validator | 0.1.4, 2021-05-12 | py2.py3-none-any.whl, sdist | 24f6ec1eda14ef823da9e36ec7113124b39c04d50a4d3d3a3c2859577e7791fa | 138a2abdf93304ad60530167e51d2dfb9549521a836871b88d7f4695d0022f6b | MIT; Requires-Python excludes Python 3.0–3.4, otherwise >=2.7; classifiers only through 3.8 | No Trusted Publishing / no PyPI provenance |
| rfc3986-validator | 0.1.1, 2019-10-28 | py2.py3-none-any.whl, sdist | 2f235c432ef459970b4306369336b9d5dbdda31b510ca1e327636e01f528bfa9 | 3d44bde7921b3b9ec3ae4e3adca370438eccebc676456449b145d533b240d055 | MIT; Requires-Python excludes Python 3.0–3.4, otherwise >=2.7; classifiers only through 3.8 | No Trusted Publishing / no PyPI provenance |

The pure-Python universal wheel tags are compatible in principle with CPython 3.12
on Windows, but they are not a substitute for a supported-version statement or an
actual compatibility test. Their old classifiers and pre-alpha development-status
classifiers are maintenance/assurance concerns, not proof of incompatibility.

### 17.2 rfc3339-validator -> six closure

The upstream naimetti/rfc3339-validator master/setup.py was fetched
(blob SHA 73186bded5f489b863695c483136c2d75cf9fee9). It declares
install_requires = ["six"]. The exact release 0.1.4 PyPI package metadata and
an independent lockfile corroborate this dependency edge.

The observed six candidate is 1.17.0 (2024-12-04), MIT, universal
py2.py3-none-any wheel:

- Wheel SHA-256: 4721f391ed90541fddacab5acf947aa0d3dc7d27b2e1e8eda2be8970586c3274
- Sdist SHA-256: ff70335d468e7eb6ec65b95b99d3a2836546063f63acc5171de367e834932a81
- Requires Python >=2.7 except 3.0–3.2.
- No PyPI provenance / Trusted Publishing attestation was shown.

Therefore the currently visible checker closure is at least:

- jsonschema core -> core dependency graph
- rfc3339-validator 0.1.4 -> six (candidate 1.17.0)
- rfc3986-validator 0.1.1 -> no runtime dependency declared in upstream setup.py

The exact selected versions, artifact set and hashes remain unresolved. The hashes above
are PyPI-published checksums, not independently recomputed in this project.

### 17.3 Potential six-removal patch is not an upstream release

A Yocto/OpenEmbedded patch accepted in September 2026 removes the six import and
runtime requirement from its downstream packaging of rfc3339-validator 0.1.4,
replacing the Python-3 regex flag with re.ASCII. This is evidence that the
legacy six dependency may be removable for Python 3, but it is a downstream
patch, not a new upstream PyPI release or a changed 0.1.4 artifact.

Do not silently apply the patch, vendor modified source, or drop six from the
declared closure. Doing so would create a modified/forked dependency and require
separate source review, patch provenance, maintenance ownership, licensing and
implementation authorization. For the unmodified published 0.1.4 artifact,
six remains in the dependency closure.

### 17.4 Round-nine disposition

- rfc3339-validator 0.1.4: observed MIT universal wheel; old release; no provenance;
  explicit six runtime dependency.
- rfc3986-validator 0.1.1: observed MIT universal wheel; older release; no provenance;
  no runtime dependency declared in upstream setup.py.
- six 1.17.0: observed MIT universal wheel; no provenance.
- Python 3.12 / Windows wheel tag suitability: PLAUSIBLE BY TAG, NOT TESTED.
- Package maintenance posture, upstream release-to-artifact correspondence and
  independent hash verification: NOT CLEARED.
- Checker dependency closure: PARTIALLY ENUMERATED; NOT COMPLETE OR APPROVED.
- Candidate versions: OBSERVED ONLY; NOT SELECTED / NOT APPROVED.
- No package resolution, download, installation, import, execution, tests or lockfile
  creation performed.
- No validator implementation authorization is inferred; F17 remains unchanged.

Primary-source and corroborating references:
- PyPI rfc3339-validator 0.1.4:
  https://pypi.org/project/rfc3339-validator/0.1.4/
- Upstream rfc3339-validator setup.py:
  https://github.com/naimetti/rfc3339-validator/blob/master/setup.py
- PyPI rfc3986-validator 0.1.1:
  https://pypi.org/project/rfc3986-validator/0.1.1/
- Upstream rfc3986-validator setup.py:
  https://github.com/naimetti/rfc3986-validator/blob/master/setup.py
- PyPI six 1.17.0:
  https://pypi.org/project/six/1.17.0/
- Third-party lock corroborating rfc3339-validator -> six:
  https://github.com/marshmallow-code/apispec/blob/dev/uv.lock
- Downstream six-removal patch (not upstream release evidence):
  https://patchwork.yoctoproject.org/project/oe-core/patch/20260914214550.376236-1-ross.burton%40arm.com/


## 18. Round-ten core dependency artifact, license and provenance review — 2026-12-13

This pass extends the core-only graph identified in §10. It records PyPI-published
metadata for observed releases and does not resolve the version constraints. Every
version below is an **OBSERVED CANDIDATE ONLY — NOT SELECTED / NOT APPROVED**.
No artifact was downloaded or independently hash-verified.

### 18.1 Core package artifact observations

| Distribution | Observed release | Python / artifact fit | License | Published wheel SHA-256 | Provenance |
|---|---|---|---|---|---|
| `attrs` | 26.1.0 (2026-03-19) | Python >=3.9; universal `py3-none-any` | MIT | `c647aa4a12dfbad9333ca4e71fe62ddc36f4e63b2d260a37a8b83d2f043ac309` | PyPI reports full provenance for wheel and sdist; GitHub Actions publisher identity |
| `jsonschema-specifications` | 2025.9.1 (2025-09-08) | Python >=3.9; universal `py3-none-any` | MIT | `98802fee3a11ee76ecaca44429fda8a41bff98b00a0f2838151b113f210cc6fe` | PyPI reports full provenance for wheel and sdist; GitHub Actions publisher identity |
| `referencing` | 0.37.0 (2025-10-13) | Python >=3.10; universal `py3-none-any` | MIT | `381329a9f99628c9069361716891d34ad94af76e461dcb0335825aecc7692231` | PyPI reports full provenance for wheel and sdist; GitHub Actions publisher identity |
| `rpds-py` | 0.30.0 (2025-11-30) | Python >=3.10; CPython 3.12 Windows x86-64 wheel exists: `cp312-cp312-win_amd64` | MIT | Windows CPython 3.12 x64 wheel: `a090322ca841abd453d43456ac34db46e8b05fd9b3b4ac0c78bcde8b089f959b` | PyPI reports provenance for all 115 release files; wheel attestation identifies GitHub Actions and `crate-py/rpds` |
| `typing-extensions` | 4.16.0 (2026-07-02) | Python >=3.9; universal `py3-none-any` | PSF-2.0 | `481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8` | PyPI reports full provenance for wheel and sdist; GitHub Actions publisher identity |

The SHA-256 values above are the checksums displayed by PyPI for the named
artifacts. They have **not** been recomputed from downloaded bytes in this project.
They are artifact-specific references, not a lockfile and not proof that the
artifacts were independently verified. A future lock must list every permitted
artifact hash, not just the wheel shown here.

### 18.2 Dependency edges and Python 3.12 marker evaluation

The exact release-source metadata already identified in §10 establishes:

- `jsonschema-specifications 2025.9.1` requires `referencing>=0.31.0`.
- `referencing 0.37.0` requires `attrs>=22.2.0` and `rpds-py>=0.7.0`.
- The same referencing release declares
  `typing-extensions>=4.4.0; python_version<'3.13'`; this marker is active
  for the repository's Python 3.12 baseline.
- The observed `attrs 26.1.0` release's exact upstream `pyproject.toml`
  declares no runtime dependencies.
- `rpds-py 0.30.0` is a Rust-backed native extension. Its source-build path
  uses maturin and a Rust toolchain; the upstream crate manifest identifies
  Rust crates `rpds 1.2.0`, `archery 1.2.2` and PyO3 `0.27.2`.
  These are source-build inputs, not evidence of additional Python runtime
  dependencies when the compatible prebuilt wheel is used.

Consequently, for the *observed* release combination, the core candidate graph
includes `attrs`, `jsonschema-specifications`, `referencing`,
`rpds-py`, and conditionally `typing-extensions` on Python 3.12.
This is a graph illustration only. It is not a resolver result: the root and
all dependency constraints must still be resolved together, including the
checker branch described in §17.

### 18.3 Windows / Python 3.12 implications

- A CPython 3.12 Windows x86-64 wheel is published for the observed
  `rpds-py 0.30.0` release. This materially reduces the need for a local Rust
  source build on that exact platform/ABI, provided binary-only installation
  is adopted and the wheel is later verified.
- The `rpds-py` release is classified as Alpha by PyPI, despite its MIT
  license and wheel/provenance availability. This is a maintenance/assurance
  consideration for the decision holder, not evidence of incompatibility.
- The wheel does not cover every Windows architecture or interpreter ABI.
  PyPI also lists CPython 3.12 Windows ARM64 and win32 wheels for this observed
  release; free-threaded Python, PyPy, and other interpreter/ABI targets still
  require separate artifact selection.
- If source distributions remain permitted, maturin, Rust toolchain, Rust
  crate versions, build isolation dependencies, compiler/linker availability,
  and reproducible build provenance must be audited separately. A wheel-only
  policy would avoid making these source-build tools part of the deployed
  runtime closure, but would need to be explicitly adopted and enforced.

### 18.4 Round-ten disposition

- Four core direct dependency candidates have artifact/license/provenance
  observations recorded; `typing-extensions` is included as the active
  Python 3.12 conditional dependency for the observed referencing release.
- PyPI reports provenance for all five observed core artifacts/releases above;
  this is origin evidence, not a security review or independent attestation
  verification by this project.
- `rpds-py` has a matching CPython 3.12 Windows x86-64 wheel and a published
  wheel checksum; local hash verification and runtime compatibility testing
  have not occurred.
- The candidate versions remain observations, not a mutually resolved set.
  The exact full graph, all transitive edges, all permitted artifact hashes,
  license policy disposition, source-build policy, and reproducible lock remain
  incomplete.
- No dependency version is approved or selected. No lockfile, dependency
  declaration, download, install, import, execution, or test was performed.
- Validator implementation remains **NOT AUTHORIZED / NOT STARTED**.
  F17 is unchanged; PR #102 remains Open / Draft / Unmerged.

Primary release records:
- PyPI attrs 26.1.0: https://pypi.org/project/attrs/26.1.0/
- PyPI jsonschema-specifications 2025.9.1: https://pypi.org/project/jsonschema-specifications/2025.9.1/
- PyPI referencing 0.37.0: https://pypi.org/project/referencing/0.37.0/
- PyPI rpds-py 0.30.0: https://pypi.org/project/rpds-py/0.30.0/
- PyPI typing-extensions 4.16.0: https://pypi.org/project/typing-extensions/4.16.0/


## 19. Round-eleven combined runtime closure and build-boundary audit — 2026-12-13

### 19.1 Candidate graph merged across the core and required format checkers

This section joins the observed core candidate set from §18 with the narrow
format-checker candidate set from §17. It is a **manually reconciled candidate
graph**, not the output of a package resolver and not an approved lock.

| Candidate distribution | Observed candidate version | Required by / edge | Python 3.12 status | Runtime role |
|---|---:|---|---|---|
| jsonschema | 4.26.0 | Root | Requires Python >=3.10 | Schema validation |
| attrs | 26.1.0 | jsonschema >=22.2.0; referencing >=22.2.0 | Candidate satisfies observed lower bounds | Core runtime |
| jsonschema-specifications | 2025.9.1 | jsonschema >=2023.03.6 | Candidate satisfies observed lower bound | Core runtime |
| referencing | 0.37.0 | jsonschema >=0.28.4; jsonschema-specifications >=0.31.0 | Candidate satisfies both observed lower bounds; Requires Python >=3.10 | Core runtime |
| rpds-py | 0.30.0 | jsonschema >=0.25.0; referencing >=0.7.0 | Candidate satisfies both observed lower bounds; native extension wheel exists | Core runtime |
| typing-extensions | 4.16.0 | referencing >=4.4.0 when python_version <3.13 | Marker is active on Python 3.12; candidate satisfies observed lower bound | Conditional core runtime |
| rfc3339-validator | 0.1.4 | Explicit schema date-time checker | Universal pure-Python wheel; Python metadata is old | Format runtime |
| six | 1.17.0 | rfc3339-validator 0.1.4 runtime dependency | Universal pure-Python wheel | Transitive format runtime |
| rfc3986-validator | 0.1.1 | Explicit schema URI checker fallback | Universal pure-Python wheel; Python metadata is old | Format runtime |

The source/metadata evidence reviewed in earlier rounds supports the following
runtime edge list for these observed candidates:

- jsonschema -> attrs, jsonschema-specifications, referencing, rpds-py.
- jsonschema-specifications -> referencing.
- referencing -> attrs, rpds-py, and typing-extensions on Python 3.12.
- rfc3339-validator -> six.
- attrs, rpds-py, typing-extensions, six, and rfc3986-validator have no
  additional Python runtime dependency edge established by the exact package
  source/metadata reviewed in the preceding rounds. This is a bounded finding
  for the reviewed candidate releases, not a general claim about future versions.

The candidate versions satisfy the surfaced lower-bound constraints when read
together. This does **not** establish that a real resolver selected this set:
the full release metadata must be fed to a pinned resolver under the exact
Python 3.12/Windows target, including all markers, wheel tags and permitted
artifact policy, before it can become a lock.

### 19.2 Runtime wheel path versus source-build path

For CPython 3.12 on Windows, PyPI lists `rpds-py 0.30.0` wheels for
`win_amd64`, `win_arm64`, and `win32`. The existence of those artifacts
means a compatible wheel path is available for those three interpreter/platform
combinations. It does not establish which architecture the eventual deployment
uses or validate the wheel bytes locally.

If a future decision adopts a **wheel-only** policy, the deployed runtime
closure need not include maturin, Rust, Cargo build dependencies or compiler
tooling for this package. The policy must fail closed when no permitted wheel
matches; it must not silently fall back to an sdist.

If source distributions are permitted, a separate build closure is required:
maturin/build-backend versions, Rust toolchain and target, Rust crate graph,
compiler/linker, build isolation dependencies, build environment and provenance
must be pinned and reviewed. Build dependencies must not be confused with
runtime dependencies, and a source build must not be assumed reproducible merely
because the sdist has a published checksum.

### 19.3 Combined closure disposition

- The narrow candidate graph now includes the root, four core direct packages,
  the Python 3.12 conditional package, two format checker packages and the
  checker transitive `six` edge.
- The observed versions satisfy the surfaced lower-bound constraints, but no
  package resolver has run and no exact selected set is recorded.
- The complete allowed artifact inventory (wheel and/or sdist), hashes for
  every permitted file, independent hash verification, license policy decision,
  provenance verification and reproducible lock are still outstanding.
- A wheel-only deployment policy is a possible risk-reduction option, not an
  adopted project policy. The sdist/build closure remains open until the
  decision holder explicitly chooses a policy.
- No dependency declaration, lockfile, download, installation, import,
  execution or test was performed. No package version is approved.
- Validator implementation remains **NOT AUTHORIZED / NOT STARTED**.
  F17 remains unchanged; PR #102 remains Open / Draft / Unmerged.

Primary references:
- jsonschema 4.26.0 release metadata and provenance:
  https://pypi.org/project/jsonschema/4.26.0/
- rpds-py 0.30.0 release artifacts:
  https://pypi.org/project/rpds-py/0.30.0/
- referencing 0.37.0 dependency metadata:
  https://referencing.readthedocs.io/en/stable/changes/
- jsonschema core dependency declaration:
  https://github.com/python-jsonschema/jsonschema/blob/v4.26.0/pyproject.toml
- PyPI statistics metadata corroborating jsonschema required and optional
  dependency names:
  https://pypistats.org/packages/jsonschema
- PyPI statistics metadata corroborating rfc3339-validator -> six:
  https://pypistats.org/packages/rfc3339-validator

All PyPI/third-party checksums remain publisher- or third-party-displayed
references until independently recomputed from artifact bytes. Third-party lock
files are corroboration only and are not adopted as this repository's lock.


## 20. Round-twelve license compatibility and supply-chain policy review — 2026-12-13

> **RESEARCH ONLY — NO LICENSE APPROVAL, DEPENDENCY APPROVAL, OR INSTALL AUTHORIZATION**

### 20.1 Scope correction: evaluate the schema-scoped candidate first

The schema uses only `date-time` and `uri`. The narrow candidate remains
`jsonschema==4.26.0` plus separately selected `rfc3339-validator` and
`rfc3986-validator`, with the observed `six` edge retained where required.
The broad `format-nongpl` extra is not the preferred candidate. Its packages
are not automatically part of the narrow candidate closure.

In particular, the optional `fqdn` package (observed MPL-2.0) and
`rfc3987-syntax` (not needed for the schema's current `uri` check path) should
remain outside the narrow closure unless a separately documented format
requirement justifies them. The same exclusion applies to optional-only
`idna`, `isoduration`, `jsonpointer`, `uri-template`, and `webcolors`
until a required schema format actually uses them.

### 20.2 Observed license inventory and review status

The following is a package-metadata/source review summary from prior rounds,
not a legal conclusion and not a project policy approval. Exact release
artifacts and license texts must be bound to the eventual resolved versions.

| Candidate package / observed version | Observed license | Scope in narrow candidate | Review note |
|---|---|---|---|
| jsonschema 4.26.0 | MIT | Root | Preserve copyright and license notices in distributions. |
| attrs 26.1.0 | MIT | Core transitive candidate | Preserve notices; observed version only. |
| jsonschema-specifications 2025.9.1 | MIT | Core transitive candidate | Preserve notices; observed version only. |
| referencing 0.37.0 | MIT | Core transitive candidate | Preserve notices; observed version only. |
| rpds-py 0.30.0 | MIT | Core transitive candidate | Preserve notices; native/source build policy is a separate issue. |
| rfc3339-validator 0.1.4 | MIT | Required format checker candidate | Older release; source/provenance and compatibility review remain open. |
| rfc3986-validator 0.1.1 | MIT | Required format checker candidate | Older release; source/provenance and compatibility review remain open. |
| six 1.17.0 | MIT | Transitive candidate via rfc3339-validator | Preserve notices; observed version only. |
| typing-extensions 4.16.0 | PSF-2.0 | Conditional core candidate for Python 3.12 | Preserve the applicable PSF license notice; exact release remains an observed candidate. |
| fqdn (observed 1.6.0) | MPL-2.0 | Optional broad-extra only | Excluded from the narrow candidate; if ever included, assess source/notice obligations, especially modifications. |
| idna (observed 3.22) | BSD-3-Clause | Optional broad-extra only | Preserve notices and disclaimer; non-endorsement condition applies. |
| isoduration (observed 20.11.0) | ISC | Optional broad-extra only | Preserve copyright and permission notice. |
| jsonpointer (observed 3.12) | BSD-3-Clause | Optional broad-extra only | Preserve notices and disclaimer; non-endorsement condition applies. |
| rfc3987-syntax (observed 1.1.0) | Upstream source indicates MIT; PyPI classifier discrepancy previously noted | Not needed for current `uri` path | Exclude unless needed; resolve metadata discrepancy before any future inclusion. |
| uri-template (observed 1.3.0) | MIT (prior metadata observation) | Optional broad-extra only | Reconfirm exact release license file before selection. |
| webcolors (observed 25.10.0) | BSD-3-Clause | Optional broad-extra only | Preserve notices and disclaimer; non-endorsement condition applies. |
| arrow / python-dateutil / tzdata / lark | Mixed; exact release evidence must be checked if selected | Not in narrow graph | These arise only through optional broad-extra branches reviewed earlier; do not carry them into the narrow graph without need. |

The observed MIT, BSD-3-Clause, ISC, MPL-2.0 and PSF-2.0 identifiers are
not, by themselves, a project-specific compatibility decision. The inventory
must be refreshed against the exact selected release metadata and license
files before distribution.

### 20.3 Practical notice obligations and policy questions

For permissive licenses such as MIT, BSD-3-Clause and ISC, the distribution
process should preserve the applicable copyright, license and disclaimer
notices. BSD-3-Clause additionally includes a non-endorsement condition.
PSF-2.0 must be handled using its own license text and notices rather than
being silently normalized to MIT.

MPL-2.0 has file-level copyleft conditions for covered source files. If a
future dependency set includes MPL-covered code and the project distributes
modified covered source or executable forms, the relevant source-availability,
notice and recipient-information conditions require a specific review.
The current narrow candidate avoids the known MPL-2.0 `fqdn` branch.

Before any dependency approval, the authorized project decision holder should
answer:
1. Is the intended product distributed externally, internally only, or both?
2. Will third-party packages be redistributed as wheels, bundled application
   files, source archives, or more than one form?
3. Must the repository include a consolidated third-party notices directory
   and per-package license texts?
4. Are any license families prohibited by written project policy?
5. Who is authorized to accept exceptions or resolve ambiguous/multiple
   license metadata?

This worksheet does not supply those answers. Commercial use alone does not
settle the compliance analysis; distribution model, modifications, notices,
and the exact license terms matter. Obtain qualified legal review where the
project's distribution or modification facts require it.

### 20.4 `rpds-py`: wheel-only versus source-distribution policy

| Policy | Benefits | Risks / obligations | Research disposition |
|---|---|---|---|
| Verified wheel-only | For CPython 3.12, PyPI lists Windows x86-64, ARM64 and win32 wheels for observed 0.30.0; avoids building the Rust extension locally when a compatible wheel is available. | Must fail closed when no exact compatible wheel exists; still verify artifact hash, provenance/attestation, publisher and platform tag. A wheel does not eliminate native-binary review. | **Preferred proposal** for a bounded Windows CPython 3.12 target, not adopted. |
| Allow sdist / source build | Supports platforms without a published compatible wheel and permits controlled local builds. | Adds maturin, Rust toolchain, Cargo registry/crate graph, compiler/linker, build isolation, build backend versions, and reproducibility/provenance review. | Not preferred for the initial bounded target; requires a separate complete build-closure audit and authorization. |
| Fallback to another package/version | May avoid a missing wheel or unacceptable build path. | Requires a fresh compatibility, behavior, license, provenance and security comparison; no substitute is pre-approved. | Defer until a concrete platform gap is identified. |

A wheel-only policy must specify the exact supported interpreter ABI and
architecture matrix. It must not silently fall back to an sdist. If no
compatible, hash-verified wheel is available, installation must stop and
request a new decision. PyPI's published hash and provenance indicator are
not independent local hash verification or a completed attestation validation.

### 20.5 Round-twelve disposition

- Narrow candidate remains **PROPOSED / NOT APPROVED**.
- License inventory is materially improved but remains **PROVISIONAL** and
  requires exact selected-release license-file review and project policy disposition.
- The broad extra's MPL-2.0 and other optional license branches are not required
  by the current schema-scoped candidate and should not be included by default.
- Verified wheel-only for the declared Windows CPython 3.12 matrix is the
  recommended policy proposal for `rpds-py`; it is **NOT ADOPTED**.
- Full resolver output, exact compatible versions, every permitted artifact
  hash, independent hash checks, provenance validation, complete notice bundle,
  license policy approval and reproducible lock remain outstanding.
- No artifact was downloaded, installed, imported, executed or tested.
- No dependency file, lockfile, package metadata, runtime code or CI was changed.
- Implementation remains **NOT AUTHORIZED / NOT STARTED**; F17 remains unchanged.


## 21. Round-thirteen reproducible resolution and lock acceptance specification — 2026-12-13

> **DESIGN SPECIFICATION — NOT A RESOLUTION, NOT A LOCKFILE, NOT AN APPROVAL**

### 21.1 Candidate resolution-tool approach

A resolver must be selected and version-pinned before any real resolution run.
The current research candidate is **uv**, because its documented resolver supports
both platform-specific and universal resolution, and its pip interface can produce
a requirements lock. This is a tool candidate only; no uv version is selected,
downloaded, installed, or executed by this round.

For the current bounded deployment target, prefer a **target-specific lock** over
a universal lock unless the project formally expands its supported environment
matrix. The lock-generation record must state:
- resolver name and exact version, binary/source checksum, and acquisition source;
- exact command line and all environment variables/configuration affecting resolution;
- Python implementation, exact Python version, ABI, OS release, architecture,
  and target platform tag;
- index URL(s), index priority, trusted-host exceptions (default none), and
  whether prereleases/yanked releases were allowed (default no);
- input requirement file and its SHA-256, including the narrow root/checker scope;
- resolution timestamp (UTC), resolver output, warnings, and exit status.

The project must not infer that a lock is universal merely because a resolver can
produce universal locks. The chosen lock scope and platform matrix must be explicit.

### 21.2 Initial target matrix proposal

| Target ID | OS | Python | Implementation / ABI | Architecture | Status |
|---|---|---|---|---|---|
| WIN11-CP312-X64 | Windows 11 | CPython 3.12 (exact patch recorded at run time) | CPython 3.12 ABI | x86-64 / AMD64 | **PROPOSED BASELINE** |
| WIN11-CP312-ARM64 | Windows 11 on ARM64 | CPython 3.12 | CPython 3.12 ABI | ARM64 | Optional expansion; not assumed |
| WIN11-CP312-WIN32 | Windows 11 | CPython 3.12 | CPython 3.12 ABI | 32-bit | Excluded from baseline unless explicitly required |

The project must approve the target matrix before resolution. A result for one
target must not be represented as covering another architecture or ABI. The
actual deployment machine's architecture must be verified before an installation
request is prepared.

### 21.3 Resolution and artifact acceptance gates

A candidate lock is acceptable for review only if all of the following are present:

1. **Complete graph:** every direct and transitive runtime requirement is listed
   with normalized name, exact version, dependency parent/edge, and evaluated
   environment marker. No unresolved dependency or undeclared package is allowed.
2. **Deterministic inputs:** resolver version, exact inputs, index configuration,
   target tags, prerelease/yanked policy, and environment are recorded.
3. **Artifact allowlist:** each package has exact permitted wheel filename(s),
   compatibility tags, index URL, SHA-256, file size, and release metadata. A
   wheel hash is tied to the exact filename and version, not merely the package.
4. **Independent hash verification:** SHA-256 is recomputed from each artifact
   byte stream in a controlled review environment and compared with the lock's
   locally recorded digest. A remote index's hash is a reference, not independent
   verification.
5. **Wheel-only enforcement:** installation/export validation must reject sdists,
   VCS URLs, editable/local directories, direct unreviewed URLs, and implicit
   source builds. If no allowlisted compatible wheel exists, fail closed.
6. **Provenance:** record publisher, release project, attestation availability,
   attestation verification result and verifier identity/tool version. Missing
   provenance is explicitly recorded as a risk; it is not silently treated as
   verified.
7. **License/notice closure:** exact release license files and SPDX identifiers,
   policy disposition, and required notice bundle are linked to each package.
8. **Reproducibility:** a second clean resolution using identical pinned inputs
   must produce the same normalized graph, versions, artifact allowlist and hashes.
   Any difference is a failed acceptance requiring investigation.
9. **No runtime network:** the validator itself must not resolve or fetch
   dependencies or contact package indexes at runtime.

The pip documentation confirms that hash-checking mode requires exact pins and
hashes for all requirements and dependencies, and documents `--only-binary :all:`
as a way to disallow source distributions. These are candidate installation
controls, not evidence that they have been applied to this repository.

### 21.4 Proposed artifact manifest fields

The eventual machine-readable artifact manifest should contain, at minimum:

| Field | Requirement |
|---|---|
| package | PEP 503 normalized distribution name |
| version | Exact version |
| dependency_path | Direct/transitive parent chain |
| marker | Original marker and evaluated result per target |
| filename | Exact wheel filename |
| tags | Parsed wheel compatibility tags |
| index_url | Approved index and file URL |
| sha256 | Independently recomputed digest |
| size_bytes | Exact artifact size |
| license | SPDX expression plus license-file references |
| provenance | Attestation reference and verification status |
| target_ids | Exact target IDs for which artifact is allowed |

If multiple wheels are permitted for a package, every filename and digest must
be listed separately. A single package version can have multiple artifact hashes;
the manifest must not collapse them into an unqualified package-level hash.

### 21.5 Required negative acceptance cases

Before a lock is accepted, the review plan must prove that the gate rejects:
- an unpinned dependency;
- a missing hash for any transitive dependency;
- a hash mismatch;
- an sdist when wheel-only is required;
- a wheel with incompatible Python/ABI/platform tags;
- an unreviewed index or direct URL;
- a VCS or editable dependency;
- an unresolved or unsupported environment marker;
- a package missing license evidence or policy disposition;
- a package with absent/failed provenance verification when policy requires it;
- a resolver/tool version mismatch;
- a second-run graph/hash mismatch.

These are acceptance criteria for a future controlled lock workflow; no test
has been written or executed in this round.

### 21.6 Round-thirteen disposition

- uv is a **candidate resolver**, not an approved or installed tool.
- WIN11-CP312-X64 is the proposed baseline; architecture and Python patch level
  must be confirmed before resolution.
- A target-specific, wheel-only, all-transitive-hashes lock is the preferred
  design for the initial Windows baseline.
- Exact versions, lock format, resolver version, and artifact hashes remain
  **UNSELECTED / UNRESOLVED**.
- No resolver run, artifact download, hash computation, install, import, execution,
  test, dependency file, lockfile or code change occurred.
- Dependency candidate remains **PROPOSED / NOT APPROVED**; implementation
  remains **NOT AUTHORIZED / NOT STARTED**.

## 22. Round-fourteen artifact provenance and independent verification protocol — 2026-12-13

> **CONTROL DESIGN — NOT AN ATTESTATION VERIFICATION, NOT A PACKAGE APPROVAL**

### 22.1 Evidence layers and what each one proves

| Evidence layer | Required check | What a pass establishes | What it does not establish |
|---|---|---|---|
| Artifact identity | Exact normalized package name, version, filename, target tags, file size and release URL match the approved manifest. | Reviewed bytes are associated with the intended distribution record. | That the package is benign or suitable. |
| Integrity | Independently compute SHA-256 from downloaded bytes and compare with the index digest and approved manifest. | Local bytes match the selected digest. | Publisher identity or code safety. |
| Publisher / publish attestation | Cryptographically verify the PyPI PEP 740 attestation, including subject digest, signer identity, OIDC issuer and transparency-log inclusion evidence. | The file is bound to the attested publisher identity and digest under the verification policy. | That the publisher, repository or workflow should be trusted. |
| Source/build provenance | Where SLSA provenance exists, verify source repository, immutable commit, workflow identity/ref, build platform and subject digest against an allowlist. | The claimed source/build relationship is verifiable. | Reproducible build or absence of malicious source/build steps. |
| Source review | Compare claimed source commit/tag with upstream release; inspect release changes and build workflow; record reviewer and scope. | Declared source and build configuration were reviewed within a defined scope. | Exhaustive proof of no vulnerabilities or malicious behavior. |
| License | Inspect exact artifact/release license files and metadata; reconcile SPDX expression, notices and policy. | License evidence is recorded for selected artifact/version. | Legal approval beyond documented project policy. |
| Independent reproduction / review | A second reviewer independently re-fetches evidence, recomputes digest and verifies attestations against the same written policy. | Evidence checks are reproducible and independently witnessed. | A guarantee that the package is secure. |

PyPI's security model warns that attestations identify origin but do not establish trustworthiness. A valid signature proves access to an identity at build/publish time, not that the identity or its output is benign. The policy must pin acceptable publisher identities and source/workflow constraints; attestation presence alone is never a pass.

### 22.2 Per-artifact evidence bundle

For every allowed wheel, retain:
1. package name, version, exact filename, target tags, index URL, upload timestamp and file size;
2. original artifact SHA-256, independently recomputed SHA-256, tool/version and verification timestamp;
3. PyPI release-file metadata and raw PEP 740 attestation bundle / Integrity API response;
4. predicate type, subject name/digest, OIDC issuer, certificate identity, repository, workflow path/ref, source commit and transparency-log inclusion proof identifiers;
5. verification command/tool version, verification policy file digest, trust-root/TUF metadata version where applicable, exit status and redacted log;
6. SLSA provenance details if present, or explicit NO_ATTESTATION / NO_SLSA_PROVENANCE status with risk disposition;
7. exact upstream source tag/commit and release workflow evidence;
8. exact license metadata, license files, copyright notices and policy decision;
9. reviewer identity, review date, exceptions, unresolved findings and final disposition.

The attestation bundle and raw API response are evidence inputs, not self-authenticating approval records. Bind each to the exact artifact digest and manifest revision.

### 22.3 Identity policy — no wildcard publisher trust

The verification policy must explicitly allow-list, per package: expected PyPI project name; publishing repository owner/name; OIDC issuer; publishing workflow path; allowed source ref or immutable commit constraints; permitted build environment where available; allowed attestation predicate(s); exact subject filename and SHA-256 digest.

Do not accept any publisher merely because it shares a broad organization name. Do not accept arbitrary workflows, branches, tags, forks or OIDC issuers. A source repository URL in package metadata is not proof of provenance.

Where a project has no attestation, record NO_ATTESTATION; do not fabricate a substitute or infer a verified publisher. For the proposed high-assurance baseline, default to REJECT / FAIL CLOSED unless an attributable risk exception is granted.

### 22.4 Verification procedure and independent roles

**Primary verifier**
1. Acquire the exact allow-listed artifact and provenance bundle from approved HTTPS endpoints.
2. Hash the artifact before opening, extracting or importing it.
3. Verify PEP 740 signatures, subject digest, certificate identity, OIDC issuer and transparency-log inclusion.
4. Compare repository/workflow/ref/commit claims against the package-specific allowlist.
5. Verify SLSA provenance when available; separately review source and release workflow.
6. Verify wheel tags and reject any sdist or incompatible artifact.
7. Inspect license files and complete the package evidence bundle.
8. Produce a deterministic PASS / FAIL / EXCEPTION / NOT VERIFIED report per control.

**Independent reviewer**
1. Independently obtains the manifest and evidence bundle; does not rely solely on the primary verifier's conclusion.
2. Recomputes SHA-256 from retained artifact bytes.
3. Re-verifies the attestation against the same approved identity policy.
4. Checks repository, workflow, immutable commit and artifact subject.
5. Checks license evidence and recorded exceptions.
6. Records a review result tied to the exact manifest and evidence-bundle digests.

The independent reviewer must be a real, appointed, qualified person with disclosed conflicts and no authorship of the evidence under review. This protocol does not appoint a reviewer or claim a review has occurred.

### 22.5 Tooling constraints and bootstrap risk

PyPI documents pypi-attestations as a way to verify PEP 740 attestations, including checking the publisher repository argument and cryptographically verifying the artifact. This is a candidate verification tool, not an approved project dependency or command authorization.

The verifier itself has a supply chain. Before use, its exact release, interpreter compatibility, transitive dependencies, license, artifact hashes and provenance must undergo the same review. Do not bootstrap a verifier by installing an unpinned package from the same unverified dependency path it is intended to validate. Prefer a separately provisioned, policy-pinned verification environment or reviewed standalone verifier, with its own provenance and integrity evidence.

Verification may require network access to retrieve evidence and transparency metadata. Record allowed HTTPS hosts, timeout/redirect/response-size policy, time source, trust metadata update policy and evidence timestamp. Do not allow the application validator runtime to inherit this network capability.

### 22.6 Fail-closed outcomes

Reject the artifact or hold it in quarantine if any of these occur:
- digest mismatch, missing digest, wrong filename/subject or ambiguous package identity;
- invalid signature, missing required transparency inclusion proof, unsupported predicate or unverifiable trust metadata;
- publisher identity, OIDC issuer, repository, workflow, ref, commit or environment outside the package-specific allowlist;
- no attestation where policy requires one, unless a separately approved exception applies;
- incompatible wheel tags, sdist, VCS, editable or unreviewed direct URL;
- license evidence absent, conflicting or not dispositioned;
- independent verification cannot reproduce the primary result;
- evidence bundle is incomplete, altered or cannot be bound to the exact manifest revision.

A failed or unavailable check is not a warning-only pass. Record the exact failure, preserve the artifact in quarantine if retention is permitted, and require a new attributable disposition.

### 22.7 Round-fourteen disposition

- PyPI PEP 740 / SLSA evidence is a source-of-origin control, not a trustworthiness verdict.
- Package-specific publisher/workflow allowlists and independent verification are proposed mandatory controls.
- pypi-attestations is a verification-tool candidate only; no tool version or dependency is selected.
- No attestation was retrieved or verified; no artifact was downloaded, hashed, unpacked, imported, installed or executed.
- No reviewer was appointed; no independent review was performed.
- No package, dependency, lockfile, runtime code, CI or policy exception was approved.
- Implementation remains NOT AUTHORIZED / NOT STARTED.
## 23. Round-fifteen package-level supply-chain evidence register — 2026-12-13

> **RESEARCH REGISTER TEMPLATE — NO LIVE ATTESTATION CHECKS PERFORMED; NO PACKAGE APPROVED**

### 23.1 Candidate inventory and current evidence status

The following rows consolidate the previously researched candidate runtime closure. They are not a resolver-generated lock, do not establish that these exact versions are selected, and do not claim that a live PyPI provenance query has been performed. Previously observed wheel hashes are index/publisher-displayed values from the earlier research record; none has been independently recomputed from artifact bytes in this project.

| Distribution | Candidate version | Prior wheel / platform observation | License observation | Provenance / publisher status | Current disposition |
|---|---:|---|---|---|---|
| jsonschema | 4.26.0 | Wheel filename, exact target artifact and digest must be reselected from live release metadata. | MIT (prior metadata/source observation). | NOT CHECKED for each file; publisher identity and attestation unknown. | Candidate root; not approved. |
| attrs | 26.1.0 | Prior Windows/Python compatibility and wheel SHA recorded in §18; exact filename/URL must be rebound. | MIT (prior metadata/source observation). | NOT CHECKED for each file; publisher identity and attestation unknown. | Candidate transitive dependency; not approved. |
| jsonschema-specifications | 2025.9.1 | Prior wheel SHA recorded in §18; exact filename/URL must be rebound. | MIT (prior metadata/source observation). | NOT CHECKED for each file; publisher identity and attestation unknown. | Candidate transitive dependency; not approved. |
| referencing | 0.37.0 | Prior wheel SHA recorded in §18; exact filename/URL must be rebound. | MIT (prior metadata/source observation). | NOT CHECKED for each file; publisher identity and attestation unknown. | Candidate transitive dependency; not approved. |
| rpds-py | 0.30.0 | Prior Windows CPython 3.12 x64 wheel SHA recorded in §18; wheel tags and exact file must be revalidated. | MIT (prior metadata/source observation). | NOT CHECKED for each file; publisher identity and attestation unknown. | Candidate transitive dependency; wheel-only policy proposed, not approved. |
| typing-extensions | 4.16.0 | Prior wheel SHA recorded in §18; exact filename/URL and marker applicability must be rebound. | PSF-2.0 (prior metadata/source observation). | NOT CHECKED for each file; publisher identity and attestation unknown. | Candidate transitive dependency; not approved. |
| rfc3339-validator | 0.1.4 | Prior wheel SHA recorded in §18; exact filename/URL must be rebound. | MIT (prior metadata/source observation). | NOT CHECKED; earlier research noted no provenance evidence in the examined metadata, but this is not a current release-file determination. | Candidate format checker; not approved. |
| rfc3986-validator | 0.1.1 | Prior wheel SHA recorded in §18; exact filename/URL must be rebound. | MIT (prior metadata/source observation). | NOT CHECKED; earlier research noted no provenance evidence in the examined metadata, but this is not a current release-file determination. | Candidate format checker; not approved. |
| six | 1.17.0 | Prior wheel SHA recorded in §18; exact filename/URL must be rebound. | MIT (prior metadata/source observation). | NOT CHECKED; earlier research noted no provenance evidence in the examined metadata, but this is not a current release-file determination. | Candidate transitive dependency; not approved. |

Optional broad-extra packages are intentionally not part of this initial candidate closure: fqdn, idna, isoduration, jsonpointer, rfc3987-syntax, uri-template, webcolors, arrow, python-dateutil, tzdata and lark. If any becomes required, add it as a new row with its own artifact-level evidence; do not infer its status from another release or dependency.

### 23.2 Required per-file capture fields

For every selected distribution file, the evidence register must capture:
- canonical project name and exact version; exact filename; package type (wheel/sdist); parsed wheel tags; Requires-Python; size; upload timestamp in UTC; yanked state and reason;
- canonical PyPI project/release URL, exact file URL, Index API response and retrieval timestamp;
- PyPI JSON API SHA-256 as an index-published digest, explicitly labeled as such; independently recomputed SHA-256 from the retained bytes; equality result;
- provenance URL / Integrity API response, whether a provenance object exists, attestation predicate types, exact subject filename and SHA-256;
- publisher kind and claims, OIDC issuer, signer identity, repository, workflow path/ref, source commit and transparency-log evidence as actually verified;
- SLSA provenance presence and verification result, distinct from the PyPI Publish attestation result;
- upstream source tag/commit, release workflow link, source-review outcome, license files and notices;
- primary verifier and tool versions, verification policy digest, UTC timestamp, full result, exceptions, independent reviewer and independent result.

Do not treat project-level JSON metadata as artifact contents: PyPI documents that some metadata is supplied at upload time and may not match uploaded file contents. The file-specific SHA-256 in the API is a useful comparison input, not a replacement for hashing the retained bytes.

### 23.3 Capture and verification state machine

| State | Meaning | Allowed transition |
|---|---|---|
| NOT CHECKED | No current artifact-level evidence query has been made. | To METADATA CAPTURED only after a dated, file-specific metadata capture. |
| METADATA CAPTURED | File metadata and index digest recorded; artifact not independently hashed. | To BYTES VERIFIED only after controlled retrieval and independent SHA-256. |
| BYTES VERIFIED | Retained artifact bytes match the recorded index digest. | To ATTESTATION VERIFIED or NO ATTESTATION only after file-specific provenance retrieval and verification. |
| ATTESTATION VERIFIED | Cryptographic verification succeeded and identity claims were compared with an approved package allowlist. | To SOURCE/LICENSE REVIEW only after separate source and license checks. |
| NO ATTESTATION | No provenance object/attestation for this exact file was found in the queried source at the recorded time. | Reject by default, or hold for an attributable exception decision. |
| SOURCE/LICENSE REVIEW | Source/build and license evidence independently assessed. | To INDEPENDENTLY REVIEWED only after a second real reviewer completes checks. |
| INDEPENDENTLY REVIEWED | Independent reviewer binds result to exact manifest and evidence-bundle digests. | To APPROVED only through a separate attributable package/dependency approval. |
| FAIL / QUARANTINE | Any required control failed, evidence is ambiguous, or required check unavailable. | No automatic promotion; requires remediation and new evidence revision. |

State is per artifact file, not per package name or version. A wheel and an sdist, or two platform wheels, have separate records. A package may not inherit a sibling artifact's attestation.

### 23.4 Candidate SHA-256 values are not verified artifact hashes

The prior worksheet's eight observed SHA-256 values are research notes only. They must not be copied into a final lock or labeled VERIFIED until the exact filenames are rebound to the approved target matrix, bytes are acquired under an authorized procedure, and a second independent digest calculation is recorded. Any changed filename, version, target tag or digest invalidates the corresponding row.

### 23.5 Round-fifteen disposition

- Nine candidate distributions are inventoried; no candidate version or artifact is approved by this register.
- All nine provenance states remain NOT CHECKED for the exact selected file. Historical notes about missing provenance are not promoted to current verified absence.
- Existing displayed digests remain unverified until independently recomputed from artifact bytes.
- No live PyPI JSON/Index/Integrity API response was retrieved in this round; no artifact was downloaded.
- No license files were acquired or legally approved; prior license labels remain provisional research observations.
- No resolver, verifier or package was installed or executed; no independent reviewer was appointed.
- No lockfile, dependency declaration, runtime code, CI or implementation authorization was created.
## 24. Round-sixteen evidence acquisition runbook — 2026-12-13

> **PROPOSED READ-ONLY ACQUISITION PLAN — NOT EXECUTED; NOT AN EXECUTION AUTHORIZATION**

### 24.1 Scope and target set

This runbook covers only the nine candidate distributions already listed in §23. It does not select final versions, resolve dependencies, select a wheel, or approve any package. Candidate versions are research inputs only. Before an acquisition run, the authorized target matrix and exact release/file selection must be approved.

| Project | Research version | Release metadata endpoint | File-specific provenance endpoint template |
|---|---:|---|---|
| jsonschema | 4.26.0 | `https://pypi.org/pypi/jsonschema/4.26.0/json` | `https://pypi.org/integrity/jsonschema/4.26.0/{filename}/provenance` |
| attrs | 26.1.0 | `https://pypi.org/pypi/attrs/26.1.0/json` | `https://pypi.org/integrity/attrs/26.1.0/{filename}/provenance` |
| jsonschema-specifications | 2025.9.1 | `https://pypi.org/pypi/jsonschema-specifications/2025.9.1/json` | `https://pypi.org/integrity/jsonschema-specifications/2025.9.1/{filename}/provenance` |
| referencing | 0.37.0 | `https://pypi.org/pypi/referencing/0.37.0/json` | `https://pypi.org/integrity/referencing/0.37.0/{filename}/provenance` |
| rpds-py | 0.30.0 | `https://pypi.org/pypi/rpds-py/0.30.0/json` | `https://pypi.org/integrity/rpds-py/0.30.0/{filename}/provenance` |
| typing-extensions | 4.16.0 | `https://pypi.org/pypi/typing-extensions/4.16.0/json` | `https://pypi.org/integrity/typing-extensions/4.16.0/{filename}/provenance` |
| rfc3339-validator | 0.1.4 | `https://pypi.org/pypi/rfc3339-validator/0.1.4/json` | `https://pypi.org/integrity/rfc3339-validator/0.1.4/{filename}/provenance` |
| rfc3986-validator | 0.1.1 | `https://pypi.org/pypi/rfc3986-validator/0.1.1/json` | `https://pypi.org/integrity/rfc3986-validator/0.1.1/{filename}/provenance` |
| six | 1.17.0 | `https://pypi.org/pypi/six/1.17.0/json` | `https://pypi.org/integrity/six/1.17.0/{filename}/provenance` |

The provenance endpoint is file-specific: `{filename}` must be the exact URL-encoded distribution filename from the release metadata. Preserve the raw response and HTTP status. A 404/empty response means only that no provenance was returned by that endpoint at that time; record `NO_ATTESTATION_OBSERVED` with timestamp and response, not a universal claim that the publisher never attests.

### 24.2 Approved acquisition sequence (future run only)

1. **Freeze run identity:** record run ID, authorizing decision ID, approved package/version list, target OS/Python/ABI/architecture, UTC start time and collector version.
2. **Fetch release metadata:** issue GET to the release JSON endpoint for each exact project/version. Save raw bytes, HTTP status, response headers relevant to caching, retrieval time and SHA-256 of the response file.
3. **Select files deterministically:** from the response, enumerate every file; retain only wheel candidates whose parsed tags match the approved target. Record sdists but mark `REJECTED_BY_WHEEL_ONLY_POLICY`; do not download them. Do not choose a wheel based only on filename substring.
4. **Check release constraints:** record `requires_python`, yanked flag/reason, filename, package type, size, upload time, file URL and index-published SHA-256. Reject yanked, incompatible, missing-digest or ambiguous candidates unless the approved policy explicitly defines another disposition.
5. **Fetch provenance per selected file:** GET the exact Integrity API endpoint for that filename. Save the raw JSON response and status; record each attestation predicate and publisher identity separately. Do not infer that a release-level attestation covers every file.
6. **Acquire artifact bytes only after acquisition authorization:** download the exact approved wheel URL to a quarantine directory; enforce HTTPS, approved host allowlist, no credential forwarding, redirect restrictions, size limit, timeout and content-length checks. Preserve the original filename and response metadata.
7. **Compute local digest:** independently compute SHA-256 over the retained bytes before archive inspection. Compare it with the release JSON digest and the attestation subject digest. Any mismatch is `FAIL / QUARANTINE`.
8. **Verify attestation:** use a separately reviewed verifier and package-specific identity policy. Preserve the verifier version, policy digest, exit status and full output. Inspecting/printing an attestation is not verification.
9. **Inspect package contents and license:** only after digest verification, inspect archive paths without importing/executing package code. Extract license/notice files into a controlled evidence directory and record their hashes.
10. **Independent re-check:** a second reviewer independently verifies the exact evidence bundle and artifact digest. Bind their report to the manifest digest.
11. **Seal evidence:** produce a manifest with hashes of every retained file, a canonical file list, UTC timestamps and final per-file state. Make the bundle read-only/immutable under the approved retention policy.

### 24.3 Proposed evidence directory layout

```text
evidence/supply-chain/<run-id>/
  run-manifest.json
  policy/
    acquisition-policy.json
    publisher-allowlist.json
  metadata/
    <project>/<version>/release.json
    <project>/<version>/provenance/<exact-filename>.json
  artifacts/
    <project>/<version>/<exact-wheel-filename>
  verification/
    <project>/<version>/<exact-filename>.sha256.txt
    <project>/<version>/<exact-filename>.verification.json
    <project>/<version>/<exact-filename>.verification.log
  licenses/
    <project>/<version>/<exact-filename>/
  reviews/
    primary-review.json
    independent-review.json
  bundle-sha256.txt
```

This is a proposed evidence layout, not a directory created in the repository. Actual artifact bytes and potentially sensitive verifier logs must be stored only in an approved controlled evidence location, not committed to a public Git repository.

### 24.4 API and tool behavior constraints

- PyPI JSON API file digests and metadata are publisher/index-provided discovery evidence. The API documentation warns that upload-time metadata may not match the uploaded file contents; retain the exact file bytes and independently hash them.
- PyPI Integrity API returns provenance objects containing one or more attestations for a specific file. Extract and verify the individual attestations appropriate to the policy.
- The `pypi-attestations` CLI is documented as experimental / not a stable interface. Do not make it a production dependency solely because example commands are published. Evaluate a pinned library API or another independently reviewed verifier before execution authorization.
- Never use `inspect` output as a cryptographic verification result.
- The verification toolchain's own interpreter, binary/package hashes, dependencies, licenses, provenance and trust roots must be separately pinned and reviewed.
- Do not use `pip install`, resolver commands, package imports, build hooks, setup.py, or execute any code from candidate artifacts during acquisition.

### 24.5 Failure handling

| Condition | Required result |
|---|---|
| HTTP 404/410 for provenance | Record exact status/body/time as NO_ATTESTATION_OBSERVED; default reject or await attributable exception. |
| HTTP 429/5xx/network timeout | `RETRYABLE_INCOMPLETE`; no state promotion. Apply bounded retries/backoff only if approved. |
| JSON invalid or schema unexpected | `FAIL_METADATA`; preserve response and stop that artifact. |
| Missing/ambiguous wheel or Requires-Python mismatch | `FAIL_SELECTION`; do not guess a file. |
| Yanked file | `REJECTED_YANKED` unless a separately approved exception exists. |
| Hash mismatch | `FAIL_QUARANTINE`; preserve bytes and evidence; do not inspect/import. |
| Missing/invalid attestation or identity mismatch | `FAIL_PROVENANCE` or `NO_ATTESTATION_OBSERVED`; no automatic override. |
| Missing license/notice or source mismatch | `HOLD_POLICY_REVIEW`; no approval. |
| Independent verifier disagreement | `FAIL_INDEPENDENT_REVIEW`; reopen investigation. |

### 24.6 Round-sixteen disposition

- The nine release JSON and Integrity API endpoint templates are documented for a future authorized run.
- Exact wheel selection is deliberately deferred until the target matrix and package resolution are approved.
- No API endpoint was queried in this round; no artifact or attestation was downloaded; no SHA-256 was computed.
- No directory, collector, script, lockfile or dependency declaration was created.
- No verifier was installed or run; no source/license inspection or independent review occurred.
- This runbook grants no network, acquisition, verification, installation, test or implementation authority.

## 25. Round-seventeen evidence collector architecture and security boundary — 2026-12-13

> **ARCHITECTURE PROPOSAL — NOT IMPLEMENTED, NOT APPROVED, NOT A NETWORK OR ACQUISITION AUTHORIZATION**

### 25.1 Component separation and trust zones

The proposed collector is a bounded evidence-acquisition utility, not a package manager,
resolver, installer, verifier or validator. Keep the following stages separate:

1. **Request planner (offline):** accepts only an approved, immutable manifest of
   project, version, exact filenames, expected target tags, source hosts, size limits,
   policy revision and run identifier. Reject free-form URLs and arbitrary user URL
   input. The planner does not access the network.
2. **Metadata fetcher (network):** performs read-only HTTPS GET requests to retrieve
   the approved PyPI release JSON and per-file Integrity API responses. It stores
   bounded raw response bytes and retrieval metadata; it does not decide trust.
3. **Artifact fetcher (network, separately authorized):** retrieves only the exact
   artifact URL selected by the approved manifest and metadata-selection rules.
   It writes bytes to quarantine and computes a local digest while streaming. It
   does not extract, import or execute the artifact.
4. **Offline verifier (separate process/environment):** consumes sealed evidence
   and applies pinned policy/tool inputs. It must not silently fetch missing evidence.
5. **Independent reviewer:** receives the immutable evidence manifest and verifies
   the exact retained bytes, digests, provenance and policy decision independently.

Network-enabled stages must not share writable state or executable search paths with
the verifier. No stage may invoke a shell, package installer, resolver, Python import
of candidate package contents, build backend, or project runtime.

### 25.2 Network destination policy

Proposed default allowlist is exact DNS host equality, lowercase ASCII after
normalization, with HTTPS and TCP port 443 only:

- `pypi.org` — release JSON and Integrity API.
- `files.pythonhosted.org` — only if an approved artifact URL explicitly requires
  this host for the exact selected distribution file.

No wildcard, suffix match, substring match, arbitrary port, IP-literal URL, userinfo,
fragment, alternate scheme, or caller-supplied host is permitted. The allowlist is
not a general-purpose browsing capability. Do not add hosts merely because a response
redirects to them; any additional host requires a documented decision and a revised
authorization.

**Redirect policy:** default DENY. Treat every 3xx response as a distinct policy event.
If a later approved workflow requires a redirect, disable automatic redirect handling,
parse and validate each Location independently, require HTTPS/443 and exact allowlist
membership, cap hops (proposed maximum: 2), prohibit HTTPS-to-HTTP downgrade, and
strip all credentials/cookies/authorization headers. Cross-host redirects require
explicit host authorization before the request is sent. Never forward a signed query
string or authorization header to a different host.

**DNS/connection policy:** resolve each approved hostname through the designated
resolver, record the answers and resolution time, reject loopback, private, link-local,
multicast, unspecified, reserved, IPv4-mapped prohibited, and other non-global
destinations, and ensure the actual socket connects to a validated address while
preserving the approved hostname for TLS SNI, Host and certificate hostname checks.
Do not validate one DNS answer and then allow the HTTP client to perform an
uncontrolled second lookup. Revalidate on each new connection and redirect. If the
selected HTTP stack cannot bind a connection to the validated address while retaining
TLS hostname validation, the network operation must fail closed or be isolated behind
an egress proxy that enforces the same policy. DNS answers alone are not a substitute
for network egress controls.

The acquisition environment should deny access to internal networks and metadata
services at the network layer as defense in depth. Proxy environment variables must
not silently redirect traffic; either disable ambient proxy discovery or require an
explicit, separately approved proxy with equivalent destination enforcement.

### 25.3 TLS, HTTP and request semantics

- Use the platform trust store and certificate-chain plus hostname verification.
  In Python, the design baseline is a correctly configured client TLS context
  equivalent to `ssl.create_default_context()`; never disable verification.
- GET only; no POST/PUT/PATCH/DELETE, cookies, client certificates, credentials,
  API tokens or authenticated sessions.
- Send a fixed, minimal User-Agent identifying the approved collector build.
  Accept only expected response media types; reject unexpected content encodings
  and malformed or ambiguous Content-Length/Transfer-Encoding combinations.
- Set explicit connect, read-idle and total wall-clock deadlines. Proposed initial
  policy values must be reviewed and approved before implementation; do not inherit
  unbounded library defaults.
- Bound response bytes while streaming, including decompressed bytes. Metadata and
  provenance responses have small independent caps; artifact size has a separately
  approved per-file cap. Reject an over-limit response before it consumes unbounded
  memory or disk.
- Retry only transient network failures and 429/selected 5xx responses, with a
  bounded attempt count, exponential backoff, jitter and Retry-After handling.
  Do not retry policy failures, invalid TLS, host violations, digest mismatch,
  malformed JSON or identity-policy failures.
- Record UTC start/end times, request URL (redacting sensitive query values),
  status, selected response headers, byte count, response SHA-256, redirect chain
  (if explicitly allowed), DNS observations and collector build/policy identifiers.
  Never log credentials, cookies, signed URL secrets or environment values.

Python's standard URL client has redirect-handling behavior that must be explicitly
controlled; its defaults are not an allowlist policy. TLS client verification must
include hostname checking, not certificate validation alone. See §25.8 references.

### 25.4 Input and metadata validation

- Construct API endpoints from validated normalized project/version/filename fields;
  do not accept a complete URL from an untrusted manifest field.
- Encode each path segment independently using strict UTF-8 percent-encoding.
  Reject control characters, path separators in project/version/filename tokens,
  dot-segment traversal, NUL, malformed Unicode and unexpected normalization.
- Parse JSON with strict UTF-8; reject duplicate object keys, non-finite numeric
  values, excessive nesting, oversized strings and trailing data.
- Validate required fields and types, then cross-check project name, version,
  filename, file type, yanked state, URL host, declared digest and provenance subject.
  A successful HTTP status or valid JSON syntax is not evidence of artifact trust.
- Do not treat API-provided URLs as authority to fetch. Reconstruct/validate the
  expected endpoint and compare the returned URL's scheme, host, path and filename
  with the approved request manifest.

### 25.5 Quarantine storage and evidence integrity

- Use a dedicated evidence root outside the repository and outside public Git.
  No user profile, application data or production-data directory is in scope.
- Create a unique run directory with restrictive permissions. Refuse symlinks,
  reparse points, path traversal, pre-existing target files and overwrite attempts.
- Stream each object to a newly created temporary file in the same filesystem;
  enforce byte limits, compute SHA-256 incrementally, flush and atomically rename
  only after successful completion. Preserve failed partial downloads only under
  an explicitly marked quarantine-failure name, or securely discard them according
  to the approved retention policy.
- Store raw response bytes unchanged alongside a canonical manifest. The manifest
  records original byte digest and length, source, timestamp, collector version,
  policy digest and relationship to the exact artifact. Canonicalization applies
  only to derived manifests; never rewrite raw source evidence.
- Make sealed evidence read-only after finalization. A manifest digest must cover
  the complete inventory; any later change invalidates the seal and requires a new
  run identifier. Do not place secrets in the manifest.
- The collector must not extract archives. Any later archive inspection is a
  separate, offline, resource-limited stage after independently verified digest
  equality. It must reject absolute paths, traversal, symlinks/hardlinks and
  special files, and enforce entry-count, nesting, expanded-size and compression
  ratio limits.

### 25.6 Threat model and required controls

| Threat | Required mitigation / fail-closed outcome |
|---|---|
| SSRF via crafted metadata URL | Construct URLs from approved fields; exact host allowlist; no arbitrary URL input |
| Redirect to internal or unapproved host | Redirects denied by default; validate every hop before connection |
| DNS rebinding / TOCTOU | Validate and pin actual connection address; preserve TLS hostname; egress deny rules |
| TLS interception or hostname mismatch | Verified TLS chain and hostname; hard failure |
| Malicious or oversized response | Streaming byte caps, deadlines, bounded decompression, strict parser |
| Path traversal / symlink overwrite | Segment validation, no-follow creation, exclusive create, atomic rename |
| Archive bomb / hostile archive paths | No extraction in collector; separate isolated bounded inspection |
| Artifact substitution | Exact filename, independent local SHA-256, index digest and attestation subject comparison |
| Compromised collector or policy | Pinned build/policy digest, reproducible records, independent re-hash and review |
| Log leakage | Minimal headers, query redaction, no credentials/cookies, restricted log access |
| Resource exhaustion / retry storm | Per-host concurrency/rate limits, total deadlines, bounded retries and disk quota |

### 25.7 Proposed state machine and observability

Each evidence object has its own state; do not collapse package/version status into one
boolean:

`PLANNED -> REQUESTED -> CAPTURED -> STRUCTURALLY_VALIDATED -> SEALED`

Any transition may instead terminate as `REJECTED_POLICY`, `FAILED_PERMANENT`,
`RETRYABLE_INCOMPLETE` or `QUARANTINED`. A missing provenance response is
`NO_ATTESTATION_OBSERVED` with timestamp and endpoint context, not a permanent
global assertion. A 429/5xx or timeout is incomplete, not a negative trust result.
Digest mismatch, host violation, TLS failure, malformed response or identity mismatch
must never be auto-retried into success or promoted by a later unrelated successful
request.

Every transition records the run ID, object ID, prior/new state, UTC timestamp,
reason code, evidence digest (if present), collector/policy revision and actor.
There is no automatic transition from evidence capture to VERIFIED, APPROVED,
INSTALLED or IMPLEMENTATION_AUTHORIZED.

### 25.8 Verification and test design (not executed)

Before any implementation proposal can be accepted, the design requires tests for:
- exact host matching, case normalization, deceptive suffixes, IP literals,
  userinfo, alternate ports/schemes and malformed URLs;
- redirect denial, hop limits, downgrade, cross-host redirects and credential stripping;
- private/loopback/link-local/multicast/reserved and IPv4-mapped IPv6 answers,
  DNS answer changes and connection pinning;
- TLS untrusted/expired/wrong-host certificates;
- timeout, 429, 5xx, truncated body, invalid content type, oversized compressed and
  uncompressed bodies, malformed JSON and duplicate keys;
- encoded traversal, control characters, Unicode edge cases, symlinks/reparse points,
  overwrite attempts, disk-full and interrupted atomic writes;
- digest mismatch, metadata/attestation subject disagreement, replayed evidence,
  modified sealed files and manifest inventory mismatch;
- archive path traversal, link entries, entry-count and expansion limits in the
  later isolated inspection stage.

Tests must use local deterministic fixtures or a controlled mock transport. They
must not contact PyPI, download packages, install dependencies, access credentials
or mutate F17. No tests are authorized or performed by this worksheet.

### 25.9 Round-seventeen disposition

- Collector architecture: **PROPOSED / NOT APPROVED**.
- Host, redirect, DNS, TLS, HTTP and storage policies: **PROPOSED / NOT APPROVED**.
- Resource-limit values and operational environment: **TO BE DECIDED BEFORE IMPLEMENTATION**.
- Collector code, network access, API queries, artifact download, hash computation,
  archive inspection and verifier execution: **NOT AUTHORIZED / NOT PERFORMED**.
- Independent review and technical approval: **PENDING REAL ATTRIBUTABLE EVIDENCE**.
- This section is a design artifact only; it grants no authority to access the network.


## 26. Round-eighteen operational limits and security acceptance criteria — 2026-12-13

> **PROPOSED PROFILE — NOT APPROVED, NOT IMPLEMENTED, NOT AN EXECUTION AUTHORIZATION**

This section converts the architecture in §25 into a concrete, deliberately conservative
initial profile for review. Values are policy proposals, not claims about observed
package sizes or service guarantees. Any exception requires an attributable decision
against this exact revision and must not be introduced through environment defaults.

### 26.1 Proposed initial resource profile

| Control | Proposed limit | Enforcement point | Required failure behavior |
|---|---:|---|---|
| Redirects | 0 automatic or manual hops | HTTP transport | Reject every 3xx; record policy failure |
| Connect timeout | 5 seconds | Per connection | Abort request; transient network outcome |
| Read-idle timeout | 15 seconds | Streaming read | Abort request; incomplete evidence |
| Metadata total deadline | 60 seconds | Whole request | Abort and mark incomplete |
| Artifact total deadline | 300 seconds | Whole request | Abort, retain only marked partial quarantine evidence |
| Release JSON response | 2 MiB | Compressed and decoded stream | Reject over limit |
| Integrity/provenance response | 5 MiB | Compressed and decoded stream | Reject over limit |
| Artifact response | 100 MiB per exact file | Streaming byte counter | Abort before writing beyond cap |
| Retries | 2 retries after initial attempt | Request scheduler | Maximum 3 attempts per object |
| Backoff | 1s then 4s plus bounded jitter | Retry scheduler | No unbounded wait; respect smaller Retry-After only within total deadline |
| Per-host concurrency | 1 active request | Scheduler | Queue; never exceed |
| Global concurrency | 2 active requests | Scheduler | Queue; never exceed |
| Request pacing | At least 1 second between starts per host | Scheduler | Delay; do not burst |
| Redirect chain | Not applicable (zero allowed) | HTTP transport | Any Location is rejected and recorded |
| Evidence-root quota | 1 GiB per run | Filesystem quota / preflight | Stop before quota exhaustion |
| Single object count | 64 objects per run | Manifest validator | Reject oversized manifest |
| Retention | 30 days proposed, then explicit review | Evidence custodian | No automatic deletion before review; no indefinite retention by default |
| JSON nesting | 32 levels | Strict parser | Reject excessive nesting |
| JSON string | 256 KiB per string | Strict parser | Reject oversized field |
| Archive extraction | Disabled in collector | Architecture boundary | No extraction operation exists in collector |

The artifact cap is an upper bound, not a target. The run planner must use a lower
per-file cap when the approved package/file inventory justifies it. Do not raise a
limit automatically after a failed request. Retry-After values exceeding the total
deadline result in incomplete evidence rather than an extended run.

### 26.2 Retry classification

Retryable, subject to the three-attempt cap and total deadline:
- connection reset, temporary name-resolution failure, connect/read timeout;
- HTTP 429 and selected 500, 502, 503 or 504 responses;
- interrupted transfer where the response can safely be restarted from byte zero.

Never retry automatically:
- invalid certificate, hostname mismatch, prohibited DNS address, host/port/scheme
  violation, redirect, authentication challenge, malformed URL;
- 400/401/403/404/410, malformed or oversized JSON, unexpected media type;
- yanked or mismatched file metadata, filename mismatch, digest mismatch,
  attestation subject mismatch, invalid identity or policy violation;
- local path, permission, symlink, quota or manifest-integrity failure.

A retry creates a new attempt record. It must not overwrite or silently complete a
prior partial record. HTTP 404/410 for provenance can support only a timestamped
`NO_ATTESTATION_OBSERVED` observation for that exact endpoint/file at that time.
It is not a permanent absence claim.

### 26.3 Measurable acceptance criteria (design-only)

A future implementation review should require deterministic local tests proving:

1. **Destination controls:** every non-allowlisted hostname, deceptive suffix,
   userinfo URL, IP literal, non-443 port, non-HTTPS scheme and any 3xx response
   is rejected before a second connection is attempted.
2. **Address controls:** loopback, private, link-local, multicast, reserved and
   prohibited IPv4-mapped IPv6 destinations are rejected; a changed DNS answer
   cannot cause the transport to connect to an unvalidated address.
3. **TLS:** untrusted, expired and wrong-host certificates fail; there is no
   configuration switch that disables certificate or hostname validation.
4. **Bounded work:** simulated slow connect/read, endless stream, compressed
   expansion, 2 MiB + 1 byte JSON, 5 MiB + 1 byte provenance, 100 MiB + 1 byte
   artifact, 65-object manifest and 1 GiB quota exhaustion all terminate within
   the configured bounds and leave no sealed-success record.
5. **Retry accounting:** no object exceeds three attempts; only the retryable
   classes are retried; Retry-After cannot extend the total deadline.
6. **Storage safety:** existing files, symlinks/reparse points, traversal paths,
   interrupted writes and disk-full conditions cannot overwrite trusted evidence
   or produce a sealed manifest.
7. **Integrity:** a one-byte artifact mutation, mismatched index digest, mismatched
   provenance subject, modified raw response or changed inventory invalidates
   sealing and cannot produce VERIFIED.
8. **State semantics:** 429/5xx/timeouts remain incomplete; provenance 404/410 is
   time-bounded absence observation; no capture event transitions directly to
   VERIFIED, APPROVED, INSTALLED or IMPLEMENTATION_AUTHORIZED.
9. **No side effects:** fixture tests prove no subprocess, shell, package installer,
   resolver, candidate import, archive extraction, project runtime, production
   credential or external network request is invoked.
10. **Reproducibility:** the same fixture bytes, manifest, policy and collector
    build produce the same canonical evidence manifest and object digests.

Acceptance evidence must include test source revision, fixture digests, exact
collector/policy digests, test command, environment identity, result and reviewer
identity. A test report alone is not independent review.

### 26.4 Operational prerequisites and open decisions

Before any implementation authorization can be considered, a decision holder must
approve or amend each of the following:
- resource values in §26.1, including whether 100 MiB artifact/1 GiB run quotas
  are appropriate for the exact approved package inventory;
- whether retention is 30 days and who is the named evidence custodian;
- the actual isolation mechanism (host firewall/egress proxy/container or dedicated
  machine), DNS resolver and proof that the socket uses validated addresses;
- filesystem, access-control and backup policy for the evidence root;
- exact collector build, policy digest, manifest, permitted hosts and package/file
  list;
- whether any future artifact download is separately authorized from metadata-only
  capture, and who may perform it;
- test operator and a genuinely independent reviewer with accepted appointment.

### 26.5 Round-eighteen disposition

All numeric values above are **PROPOSED / NOT APPROVED**. No collector exists,
no limits have been exercised, no benchmark or test has been run, no DNS lookup or
network request has occurred, and no artifact has been downloaded or hashed.
No operational, network, acquisition, archive-inspection, verification, installation,
test or implementation authority is granted.


## 27. Round-nineteen evidence-bundle format and reproducibility — 2026-12-13

> **PROPOSED FORMAT — NOT APPROVED; NO EVIDENCE WAS ACQUIRED OR SEALED**

This section proposes a portable, inspectable evidence-bundle contract for a future
collector/verifier. It does not create a bundle, certify any package, or authorize
network access, downloads, hashing, verification, installation, tests or code.

### 27.1 Bundle layout

A bundle is a directory or archive with a versioned root manifest and content-addressed
objects. The logical layout is:

```text
evidence-bundle-v1/
  manifest.json
  objects/sha256/ab/<64-lowercase-hex-digest>
  records/requests/<request-id>.json
  records/responses/<request-id>-<attempt>.json
  attestations/<package>/<version>/<artifact-id>.json
  logs/events.jsonl
  checksums.sha256
  seal.json                 # optional detached envelope; absent unless authorized
```

The manifest is the authoritative inventory of logical records and object references;
filesystem enumeration alone is not. Paths are relative, normalized, case-collision
checked, and must not contain absolute roots, dot-dot segments, alternate separators,
reserved device names, symlinks, hardlinks, or path traversal. The collector must not
extract package archives. Raw response bodies and artifact bytes are immutable objects;
metadata records refer to them by SHA-256 and exact byte length. Identical bytes may be
stored once and referenced by multiple logical records.

### 27.2 Required manifest envelope

Proposed required fields:

- `bundle_format`: fixed format identifier and major/minor version;
- `run_id`: unique opaque run identifier, not a person identifier;
- `evidence_class`: exactly `REAL` or `SYNTHETIC`;
- `created_at`: UTC RFC 3339 timestamp with explicit offset;
- `collector`: source revision/build digest and declared policy revision/digest;
- `environment`: OS, architecture, Python/runtime version, locale and relevant tool versions;
- `inputs`: package normalized name, version, target tags, index identity and requested artifact policy;
- `objects`: logical object ID, relative path, media type, byte length and SHA-256;
- `requests`: sanitized URL, method, attempt ordinal, start/end timestamps, status and allowlisted response metadata;
- `attestations`: subject name/digest, predicate/type, issuer identity, retrieval object reference and verification state;
- `outcomes`: per-package/per-artifact state, reason code and completeness classification;
- `limitations`: omitted evidence, unsupported checks, policy exceptions and unresolved dependencies.

Credentials, authorization headers, cookies, query parameters containing secrets,
local usernames, home-directory paths and unrelated environment variables must never
be serialized. Preserve the exact source URL only when it is public and policy-approved;
otherwise store a redacted display URL plus a separately controlled, access-restricted
source reference. Response headers are allowlisted; never persist Set-Cookie or
credential-bearing headers.

### 27.3 Raw bytes, canonical metadata and digest domains

Raw source bytes MUST be preserved byte-for-byte. Do not parse and reserialize a raw
HTTP body and then claim it is the original response. Record its SHA-256 over the exact
stored bytes and its exact byte length. A parsed/normalized interpretation, if needed,
is a separate derived object linked to the raw object and explicitly labeled as derived.

For deterministic manifest hashing, propose UTF-8 JSON canonicalization using RFC 8785
(JSON Canonicalization Scheme, JCS), subject to explicit project approval and a pinned,
reviewed implementation. Reject duplicate object keys before canonicalization; reject
NaN/Infinity and values outside the selected JSON/I-JSON constraints. Do not silently
coerce timestamps, numbers, Unicode, or strings. The manifest digest is
`SHA-256(JCS(manifest.json))`; object digests are `SHA-256(raw object bytes)`.

The checksum inventory is generated from the manifest's object list in a stable,
lexicographic path order and uses lowercase hexadecimal SHA-256. The inventory does
not include itself. The manifest does not include its own digest. A detached seal
records the manifest digest and inventory digest, signer identity/key identifier,
signature algorithm, signing time and signature bytes; it must be absent unless a
separately approved signing identity, key custody, algorithm and signing procedure
exist. An unsigned bundle is explicitly `UNSEALED`, not authenticated. Git blob IDs
(SHA-1 in this repository) are source-control object identifiers and MUST NOT be
substituted for SHA-256 evidence digests.

### 27.4 Reproducibility contract

Reproducibility is defined at three distinct levels:

1. **Object integrity:** identical raw bytes produce identical SHA-256 and byte length.
2. **Manifest determinism:** identical manifest inputs, object digests and normalized
   metadata produce identical JCS bytes and manifest digest. Volatile timestamps,
   run IDs, host-specific paths and nondeterministic ordering are excluded from any
   separately defined comparison projection, not falsified or overwritten in the raw
   acquisition record.
3. **Acquisition comparability:** separate runs may legitimately differ because
   timestamps, repository state, index metadata, attestations or artifacts changed.
   A stable comparison projection may compare package identity, selected artifact,
   object digests, provenance subject and policy revision; it MUST retain each run's
   original manifest and MUST NOT call different runs byte-for-byte reproducible.

Record the exact canonicalization profile/version, manifest schema digest, collector
revision, policy digest, target platform tags and all selection inputs. A future
verifier must be able to recompute every object digest, verify byte lengths, rebuild
the checksum inventory, canonicalize the manifest, recompute its digest and report
which checks were actually performed. Reproduction of an acquisition additionally
requires equivalent external source state and is not guaranteed by a deterministic
manifest format.

### 27.5 Completeness and state semantics

Proposed bundle states: `PLANNED`, `ACQUIRING`, `INCOMPLETE`, `COMPLETE_UNSEALED`,
`SEALED`, `INTEGRITY_FAILED`, `POLICY_REJECTED`. A bundle is never `COMPLETE` merely
because a manifest exists. Completeness requires every required package/artifact row
and required provenance lookup to have a terminal, explicit outcome; missing evidence
is represented as a reason-coded absence, not omitted. A 404/410 remains a
 time-bounded `NO_ATTESTATION_OBSERVED` observation for that exact endpoint and time.

Only an independently authorized verifier may assign a verification result, and it
must distinguish `NOT_CHECKED`, `CHECKED_PASS`, `CHECKED_FAIL` and `NOT_APPLICABLE` per
check. Collector self-report is not independent verification. A checksum match proves
byte consistency against the stated digest, not publisher identity, provenance truth,
license compliance or package safety. A signature on a seal proves only what the
approved signing identity and signed statement establish; it does not automatically
prove the truth of every source assertion.

### 27.6 Proposed acceptance cases

- Reordered manifest object keys canonicalize to identical bytes; semantically changed
  values do not.
- Duplicate JSON keys, invalid UTF-8, NaN/Infinity and unsupported numeric forms fail
  closed before a manifest digest is accepted.
- One-byte object mutation, truncation, path substitution and missing object are detected.
- Duplicate content is stored once while all logical references remain intact.
- Symlink, hardlink, traversal, case-collision and reserved-name inputs are rejected.
- Raw HTTP response bytes remain byte-identical to the captured object; derived JSON
  never replaces the raw record.
- Secrets in URLs/headers/environment are redacted or rejected before persistence.
- Manifest/checksum self-reference is impossible; detached seal references exact digests.
- Unsigned bundle remains `COMPLETE_UNSEALED`, never `SEALED` or authenticated.
- Synthetic bundle cannot be relabeled REAL or mixed into a REAL authoritative bundle.
- Missing required provenance is represented explicitly and prevents completeness.
- Independent verifier reports each performed check and never inherits collector claims.

These are proposed test cases only; no tests or verifier were run.

### 27.7 Round-nineteen disposition

Bundle format, JCS profile, field set, path rules, redaction policy, signing model,
completeness semantics, comparison projection and acceptance cases all remain
**PROPOSED / NOT APPROVED**. No bundle was generated; no raw response or artifact was
acquired; no digest, signature, verifier or test was produced or executed. This section
grants no acquisition, network, storage, signing, verification, installation or
implementation authority.


## 28. Round-twenty manifest schema and validator interface contract — 2026-12-13

> **INTERFACE PROPOSAL — NOT A SCHEMA RELEASE, IMPLEMENTATION OR TEST AUTHORIZATION**

This section refines §27 into a reviewable contract. It deliberately does not create a
normative JSON Schema file or executable validator until the bundle format, schema
version, canonicalization profile, dependency policy and implementation scope receive
attributable approval.

### 28.1 Manifest envelope: required structure

The proposed top-level object uses `additionalProperties: false` (or the Draft
2020-12 equivalent with correctly composed `unevaluatedProperties: false`) and requires:

| Field | Type / constraint | Meaning |
|---|---|---|
| `schema_version` | fixed string, initially `1.0` proposal | Manifest contract version |
| `bundle_id` | opaque non-empty string | Unique bundle identity; not a person identity |
| `evidence_class` | `REAL` or `SYNTHETIC` | Evidence trust domain |
| `created_at` | RFC 3339 date-time | Manifest creation time, UTC recommended |
| `collector` | closed object | Collector revision, build digest, policy revision/digest |
| `environment` | closed object | OS, architecture, runtime and target tags; no user-specific paths |
| `subjects` | non-empty array | Package/version/platform subjects covered by this bundle |
| `objects` | array of closed object descriptors | Content-addressed raw and derived objects |
| `observations` | array of closed records | Requests, attempts, responses and provenance observations |
| `outcomes` | non-empty array | Terminal or explicitly pending status for every required subject/artifact |
| `limitations` | array of strings/codes | Missing evidence, unsupported checks and policy exceptions |

Object descriptor minimum: `object_id`, `path`, `media_type`, `byte_length`,
`sha256`, `role` (`raw_response`, `artifact`, `attestation`, `derived_record`,
`log`), and `derived_from` (empty or unique object IDs). SHA-256 is exactly 64
lowercase hexadecimal characters; byte length is a non-negative integer; object IDs
and paths are unique. A path must resolve beneath the bundle root and must not alias
another path under case-folding or platform normalization.

Observation minimum: `observation_id`, `subject_id`, `kind`, `observed_at`,
`request_ref`, `response_ref`, `http_status`, `source_ref`, and `result_code`.
Optional values must be explicitly nullable only where the schema permits; omission
must not ambiguously mean both “not applicable” and “not collected”. Do not embed raw
headers, credentials or unrestricted environment dumps in the manifest.

Outcome minimum: `subject_id`, `artifact_id` (nullable only for subject-level results),
`state`, `required_evidence_complete`, `integrity_check`, `provenance_check`, and
`reason_codes`. A schema-valid outcome may still be unverified; schema validation
must never set any check result to PASS merely because a field is present.

### 28.2 Cross-record semantic invariants

JSON Schema handles local shape and basic constraints. A separate offline semantic
layer is required for:

1. Every object reference resolves to exactly one manifest object; no dangling or
   duplicate IDs exist.
2. Every object path is unique after normalization and remains within the bundle root.
3. Every object has a valid digest syntax and declared byte length; actual byte checks
   are a distinct verifier operation, not a schema operation.
4. Every `derived_from` reference exists; cycles are rejected; raw objects cannot be
   silently replaced by derived representations.
5. Every required subject/artifact has exactly one terminal outcome per defined
   outcome key; duplicate or contradictory outcomes fail closed.
6. `evidence_class=SYNTHETIC` is never accepted as REAL; REAL bundles reject synthetic
   fixture markers and synthetic-only source kinds.
7. `SEALED` requires a separately validated detached seal; an absent seal maps only to
   `COMPLETE_UNSEALED` when all other completeness rules pass.
8. A claimed `CHECKED_PASS` requires a verifier report reference identifying the
   verifier build, policy, check, timestamp and evidence inputs. Collector assertions
   alone cannot satisfy it.
9. HTTP status, missing provenance and retrieval time are consistent with the stated
   reason code; a 404/410 observation cannot be generalized beyond its exact query.
10. All referenced schema, policy, collector and verifier revisions are pinned and
    internally consistent.

### 28.3 Validator interface: proposed read-only contract

**Input:** one bundle-root path supplied explicitly by the caller; no implicit current
working directory, environment-variable path expansion, network lookup, credential
lookup or repository mutation. The validator opens only manifest-declared objects and
required control files beneath that root, using safe path resolution and read-only
handles. Symlinks, path escapes, unsupported file types and undeclared files in
protected namespaces are rejected or reported according to the approved policy.

**Output:** a machine-readable report plus a concise human-readable summary. Proposed
report envelope:

- `report_version`, `bundle_id`, `manifest_sha256`, `validator_build`,
  `policy_digest`, `started_at`, `finished_at`;
- `overall_status`: `PASS`, `PASS_WITH_WARNINGS`, `INCOMPLETE`, `FAIL`, or
  `NOT_RUN`;
- `checks[]`: stable `check_id`, `status`, `severity`, `subject_ref`,
  `object_ref`, `reason_codes[]`, and safe diagnostic text;
- `counts`: total/pass/warning/fail/not-run counts;
- `limitations[]`: checks not performed and why.

The validator must be deterministic for identical bundle bytes, validator build,
policy and declared options, excluding explicitly volatile report timestamps. It must
not repair, rewrite, delete, re-hash-in-place, normalize or otherwise mutate the bundle.
It must not perform network calls, resolve URLs, verify live identities, execute
package code, extract archives, or change governance registers. Report output is a
separate file/stream selected by the caller and must not be written inside the evidence
bundle by default.

### 28.4 Stable error and exit-code proposal

| Code | Exit | Meaning | Default severity |
|---|---:|---|---|
| `E_INPUT_NOT_FOUND` | 2 | Bundle root or manifest missing | ERROR |
| `E_MANIFEST_PARSE` | 3 | Invalid UTF-8/JSON, duplicate keys or malformed document | ERROR |
| `E_SCHEMA_INVALID` | 4 | Manifest violates pinned schema | ERROR |
| `E_PATH_UNSAFE` | 5 | Traversal, symlink, hardlink, alias or path escape | BLOCKER |
| `E_OBJECT_MISSING` | 6 | Manifest references absent object | ERROR |
| `E_OBJECT_SIZE` | 7 | Actual byte length differs | BLOCKER |
| `E_OBJECT_DIGEST` | 8 | SHA-256 mismatch | BLOCKER |
| `E_REFERENCE_INVALID` | 9 | Dangling, duplicate or cyclic references | ERROR |
| `E_STATE_INCONSISTENT` | 10 | Contradictory outcome/completeness/seal claims | ERROR |
| `E_CLASS_MIXED` | 11 | REAL/SYNTHETIC boundary violation | BLOCKER |
| `E_POLICY_MISMATCH` | 12 | Schema/policy/collector revision mismatch | ERROR |
| `E_INTERNAL` | 70 | Unexpected validator failure | ERROR |
| `E_USAGE` | 64 | Invalid CLI invocation | ERROR |

Exit codes are process outcomes, not substitutes for per-check details. A nonzero
exit is required for any ERROR/BLOCKER finding. Warning-only results may use zero only
when all required checks passed and the report clearly retains warnings. Exact mapping
and precedence require approval; do not collapse integrity failures into warnings.

### 28.5 Validation layers and non-claims

- Layer A — safe input discovery and bounded parse.
- Layer B — JSON Schema structural validation against a pinned schema digest.
- Layer C — offline cross-record semantic invariants.
- Layer D — object byte length and SHA-256 integrity checks.
- Layer E — detached-seal cryptographic verification, only if an approved trust/key
  policy and verifier implementation are supplied.
- Layer F — provenance/signature semantics, only if separately authorized evidence
  and trust roots are supplied.

A successful Layer A–D result means only that the local bundle is structurally
consistent and its referenced bytes match its declared digests under the stated
policy. It does not establish source authenticity, publisher identity, provenance
truth, license compliance, package safety, technical approval, reviewer independence
or implementation authorization. Layer E/F cannot be claimed unless actually run with
approved trust inputs.

### 28.6 Acceptance matrix proposal

| Area | Positive case | Negative case |
|---|---|---|
| Parse | Valid UTF-8 manifest | Duplicate keys, invalid UTF-8, NaN/Infinity |
| Schema | Required fields and enums valid | Unknown fields, invalid digest, invalid date-time |
| References | All IDs resolve uniquely | Dangling, duplicate, cyclic references |
| Paths | Normalized in-root regular files | Traversal, symlink, hardlink, case alias |
| Integrity | Size and digest match bytes | Truncation, one-byte mutation, swapped object |
| State | Complete and incomplete correctly distinguished | False SEALED/PASS or contradictory terminal states |
| Evidence class | REAL and SYNTHETIC each isolated | Synthetic relabeled REAL or mixed bundle |
| Determinism | Same inputs yield same stable report projection | Unstable ordering or hidden environment dependence |
| Read-only | Bundle unchanged after validation | Any write/delete/repair attempt |
| Offline | No network dependency | URL resolution or unexpected socket attempt |

These cases are design inputs only; no validator, schema, fixture or test was created
or executed in this round.

### 28.7 Round-twenty disposition

The manifest schema, semantic invariants, validator interface, report shape, error
codes, exit mapping and acceptance matrix remain **PROPOSED / NOT APPROVED**. The
existing approval-evidence event schema is not silently repurposed as a bundle schema.
No schema file or source code was modified or created; no dependency was installed;
no bundle was parsed, hashed, sealed or verified; no tests were run. No implementation,
installation, execution, network, acquisition or governance authority is granted.

## 29. Round-twenty-one JSON Schema Draft 2020-12 design review — 2026-12-13

> SCHEMA DESIGN REVIEW — NOT A NORMATIVE SCHEMA, RELEASE OR IMPLEMENTATION AUTHORIZATION

This review maps the §28 manifest contract to Draft 2020-12 constructs and identifies
what JSON Schema cannot safely enforce. It is a design checklist, not an executable
schema. The existing approval-evidence event schema remains separate and unchanged.

### 29.1 Recommended schema document architecture

If separately approved, a future manifest schema should:

- Declare the exact Draft 2020-12 meta-schema URI and a stable project $id under an
  approved namespace; do not invent a production URI in this worksheet.
- Put reusable closed records under $defs: digest, object descriptor, subject,
  collector, environment, observation, outcome, limitation and report reference.
- Use type: object, explicit required fields, and unevaluatedProperties: false at
  composed object boundaries. Avoid assuming additionalProperties: false in one
  branch understands properties declared by sibling branches.
- Use $ref for reusable definitions and keep each definition independently reviewable.
  Avoid recursive references unless a concrete data requirement demands them.
- Use explicit enums and bounded string/array sizes where policy values are stable.
- Keep structural validation separate from filesystem checks, digest recomputation,
  uniqueness-by-selected-property, graph-cycle detection and trust/signature checks.

### 29.2 Object closure and composition rules

For simple objects, prefer one object schema with properties, required and
additionalProperties: false. For objects composed through allOf, conditional branches
or $ref, prefer an outer unevaluatedProperties: false only after tests prove that all
intended properties are evaluated under the chosen validator and reference behavior.
Do not combine closed child schemas mechanically: additionalProperties: false inside
a child may reject properties declared in another allOf branch.

For discriminated record variants, use a required discriminator and oneOf branches
whose discriminator values are mutually exclusive. Each branch must require the fields
it owns and reject fields belonging to incompatible variants. Test valid branches and
near-miss payloads that satisfy zero or multiple branches.

### 29.3 Conditional REAL/SYNTHETIC policy

The proposed top-level discriminator is evidence_class with exactly two values.
Use if/then/else or mutually exclusive oneOf branches to apply structural restrictions.
The SYNTHETIC branch may require a synthetic fixture marker and forbid claims of
authenticated publisher provenance; the REAL branch must forbid the synthetic marker
and synthetic-only source kinds.

The schema can constrain marker presence and enum values. It cannot prove that a
source is real, that a person is who they claim to be, or that a synthetic record has
not been disguised upstream. These require semantic checks and independently
attributable source evidence. A schema-valid REAL label is not proof of REAL evidence.

### 29.4 Local structural constraints versus semantic constraints

| Requirement | JSON Schema capability | Required separate check |
|---|---|---|
| SHA-256 syntax | pattern for 64 lowercase hex | Recompute digest from bytes |
| Non-negative byte length | integer type and minimum 0 | Compare actual file size |
| Required fields / enums | required and enum | Authority and truth of claims |
| Date-time syntax | format annotation unless checker asserts it | Explicit format assertion and policy validation |
| URI syntax | format annotation unless checker asserts it | Scheme/host allowlist and safe retrieval policy |
| Unique scalar array items | uniqueItems true | Uniqueness of object_id, path and observation_id |
| Conditional required fields | if/then/else, dependentRequired | Cross-record consistency |
| Array size / nesting | minItems, maxItems | Aggregate bundle quotas and safe traversal |
| Relative path string shape | Partial pattern only | Canonical path parsing, symlink/hardlink and root containment |
| References | String pattern/format | Resolve IDs, detect dangling refs and cycles |
| State compatibility | Conditional enums | State machine and completeness invariants |
| Seal envelope shape | Object schema | Cryptographic signature and trust-root verification |

The project must explicitly choose format assertion behavior. Draft 2020-12
implementations may treat format as annotation unless format assertion is enabled.
A future validator must fail initialization or fail the relevant check if required
date-time and uri checkers are unavailable; silently skipped formats are not
acceptable. The exact dependency and checker registration remain unapproved.

### 29.5 Numeric, string and timestamp policy

- Reject duplicate JSON object keys at parse time; JSON Schema receives an already
  parsed instance and cannot recover duplicate-key information lost by a parser.
- Reject NaN and infinities in the parser; they are not valid interoperable JSON values.
- Define integer limits and maximum manifest/object counts before schema release.
- Specify UTF-8 decoding strictly; do not replace invalid bytes or normalize raw
  evidence strings silently.
- Define whether timestamps require UTC Z or permit any explicit RFC 3339 offset;
  retain the original source timestamp and do not silently rewrite it.
- Avoid a schema format check being mistaken for clock accuracy, trusted timestamping
  or proof of event occurrence.

### 29.6 $ref, identifiers and schema supply-chain controls

A future validator must use a fixed, locally bundled schema set and a controlled
reference registry. It must not resolve remote $ref values or fetch unknown schema
IDs at runtime. Reject unrecognized schema IDs, unexpected remote references and
reference cycles unless explicitly designed and reviewed. Pin the exact schema bytes
and meta-schema identity in the report. Schema evolution requires a new version and
compatibility review; do not mutate an already released schema in place.

### 29.7 Design-review checklist before schema authoring

- [ ] Decision holder approves manifest format version and namespace / $id policy.
- [ ] Every field has owner, type, required/optional/null semantics and privacy class.
- [ ] Closed-object strategy is specified for direct and composed schemas.
- [ ] Discriminator and oneOf branches are mutually exclusive and exhaustively tested.
- [ ] REAL/SYNTHETIC structural rules are explicit without overclaiming authenticity.
- [ ] Format assertion and required checker behavior are approved.
- [ ] Numeric, timestamp, string, array, object and parser limits are specified.
- [ ] $ref resolution is local-only, pinned and fail-closed.
- [ ] Schema-only versus semantic versus filesystem versus cryptographic checks are
  separated in the test matrix and report.
- [ ] Positive and negative synthetic cases cover every branch and boundary.
- [ ] Exact schema revision, test fixtures, validator build and policy are pinned before
  any implementation or execution request.

### 29.8 Round-twenty-one disposition

No manifest JSON Schema file was created or modified. No schema validator was run;
no dependency was installed; no fixture was added; no bundle was parsed or hashed.
All Draft 2020-12 mappings, conditional policies and checklist items remain
PROPOSED / NOT APPROVED. No schema release, code implementation, dependency,
network, acquisition, test or verification authority is granted.

## 30. Round-twenty-two manifest field dictionary and integrity review — 2026-12-13

> FIELD DICTIONARY — PROPOSED / NOT APPROVED; NOT A RELEASED SCHEMA

This dictionary refines the proposed manifest envelope in §28. Field names are
provisional until an authorized decision holder approves the contract. “Required”
means proposed requiredness within the stated object. Omission and null are distinct:
omission means not supplied; null is permitted only where explicitly stated.

### 30.1 Top-level envelope

| Field | Type / proposed constraint | Required | Null | Privacy / validation |
|---|---|---:|---:|---|
| schema_version | String; exact supported version enum | Yes | No | Low; schema + policy |
| bundle_id | ASCII identifier, 1–128 chars, stable in bundle | Yes | No | Low; schema + uniqueness |
| evidence_class | Enum REAL / SYNTHETIC | Yes | No | High consequence; schema + provenance |
| created_at | RFC 3339 date-time with explicit offset | Yes | No | Medium; format + chronology |
| collector | Closed object: collector_id, collector_version, method | Yes | No | Medium; avoid usernames/hostnames |
| environment | Closed object: platform, runtime, policy_profile | Yes | No | Medium; minimize host fingerprint |
| subjects | Non-empty array of subject records, max 256 | Yes | No | Potentially high; references |
| objects | Array of object descriptors, max 4096 | Yes | No | Path/content metadata |
| observations | Array of observations, max 8192 | Yes | No | Source references may expose accounts |
| outcomes | Array of outcomes, 1–256 | Yes | No | High consequence; state machine |
| limitations | Array of reason records, max 256; empty allowed | Yes | No | Low/medium; privacy review |

### 30.2 Object descriptor

| Field | Type / proposed constraint | Required | Null | Validation |
|---|---|---:|---:|---|
| object_id | ASCII identifier; unique in bundle | Yes | No | Schema + semantic |
| path | Relative POSIX-style path; reject absolute, dot-dot, empty and backslash segments | Yes | No | Schema partial + filesystem |
| media_type | Bounded media-type string; allowlist pending | Yes | No | Schema + policy |
| byte_length | Integer >= 0; bounded by per-object quota | Yes | No | Schema + actual file size |
| sha256 | Exactly 64 lowercase hexadecimal characters | Yes | No | Schema + recomputation |
| role | Controlled enum: source, response, report, attestation, derived (catalog pending) | Yes | No | Schema + policy |
| derived_from | Array of object_id references; empty for original | Yes | No | Schema + graph validation |

### 30.3 Observation, outcome and limitation records

| Field | Type / proposed constraint | Required | Null | Validation |
|---|---|---:|---:|---|
| observation_id | ASCII identifier, unique among observations | Yes | No | Schema + semantic |
| subject_id | subject reference | Yes | No | Schema + reference resolution |
| kind | Controlled observation-kind enum; catalog pending | Yes | No | Schema + policy |
| observed_at | RFC 3339 date-time with explicit offset | Yes | No | Format + chronology |
| request_ref | object_id reference; omit when not applicable | Conditional | No | Schema + semantic |
| response_ref | object_id reference; omit when not applicable | Conditional | No | Schema + semantic |
| http_status | Integer 100–599; only for HTTP observations | Conditional | No | Schema + semantic |
| source_ref | Bounded source identifier/URI; no credential-bearing URL | Conditional | No | Schema + source policy |
| result_code | Controlled bounded token | Conditional | No | Schema + semantic |
| outcome.subject_id | subject reference | Yes | No | Schema + reference |
| outcome.artifact_id | object_id reference | Yes | No | Schema + reference |
| outcome.state | Controlled state enum | Yes | No | Schema + state machine |
| required_evidence_complete | Boolean | Yes | No | Schema + evidence matrix |
| integrity_check | NOT_RUN / PASS / FAIL / INCOMPLETE | Yes | No | Schema + verifier report |
| provenance_check | NOT_RUN / PASS / FAIL / INCOMPLETE | Yes | No | Schema + trust policy |
| reason_codes | Array of registered reason-code strings | Yes | No | Schema + registry |
| limitation.code | Registered bounded code | Yes | No | Schema + policy |
| limitation.description | Plain text, max 4096 code points; redact secrets/PII | Yes | No | Schema + privacy review |

### 30.4 Nullability and omission

1. No field is nullable by default. Required fields must be present and non-null.
2. Conditionally applicable fields are omitted when inapplicable; null is not a
   substitute for absent request, response, HTTP status or source reference.
3. Empty arrays mean “known to be none” only; they do not mean unknown or not collected.
4. If unknown is legitimate, use an explicit enum state, not null, empty string, zero
   or empty array.
5. Do not silently trim, case-fold or Unicode-normalize strings. Restrict identifiers
   to ASCII; human descriptions may be Unicode.
6. JSON Schema default annotations do not insert values. The validator must not mutate
   a manifest to fill defaults.
7. Redaction occurs before bundle creation by an authorized collector. Diagnostics
   must not echo secret-bearing values.

### 30.5 Provisional limits

| Item | Proposed ceiling / shape | Enforcement |
|---|---|---|
| Identifier | 1–128 ASCII chars: [A-Za-z0-9][A-Za-z0-9._:-]* | Schema |
| SHA-256 | 64 lowercase hex chars | Schema |
| Media type | 1–127 ASCII chars | Schema + semantic parser |
| Reason code | 1–64 ASCII chars, registered | Schema |
| Description | 0–4096 Unicode code points | Schema + source redaction |
| subjects | 1–256 | Schema |
| objects | 0–4096 | Schema |
| observations | 0–8192 | Schema |
| outcomes | 1–256 | Schema |
| limitations | 0–256 | Schema |
| Manifest bytes | 2 MiB | Parser/runtime |
| JSON nesting | 32 levels | Parser/runtime |
| Object bytes | 100 MiB each; 1 GiB aggregate | Filesystem/runtime |
| Path | 1024 chars, 16 segments | Schema partial + filesystem |

These are design ceilings, not measured safe limits. Schema maxLength counts characters,
not UTF-8 bytes; parser byte limits and aggregate quotas are separate controls.

### 30.6 Cross-field and cross-record invariants

- object_id, observation_id and subject_id are unique within their namespaces.
- Every reference resolves to exactly one record of the correct type.
- Paths are unique after canonical normalization and remain inside the bundle root.
- derived_from references exist; the graph is acyclic; derived objects preserve lineage.
- HTTP status and request/response refs agree with observation kind.
- Terminal outcome uniqueness uses an approved key; conflicting terminal outcomes fail.
- REAL and SYNTHETIC records cannot be mixed in one bundle or linked as one lineage.
- PASS/SEALED requires verifier/seal evidence and a pinned policy revision.
- Timestamp ordering allows a documented clock-skew window; client clocks are not
  trusted timestamp authorities.

### 30.7 Error-code mapping proposal

| Condition | Proposed code | Layer |
|---|---|---|
| Missing required property, wrong type, unknown property/enum | E_SCHEMA_INVALID | Schema |
| Invalid date-time / URI | E_SCHEMA_INVALID | Format assertion |
| Duplicate JSON key / non-finite number | E_MANIFEST_PARSE | Parser |
| Duplicate IDs / dangling refs | E_REFERENCE_INVALID | Semantic |
| Duplicate normalized path / traversal / symlink escape | E_PATH_UNSAFE | Filesystem |
| Actual size mismatch | E_OBJECT_SIZE | Integrity |
| SHA-256 mismatch | E_OBJECT_DIGEST | Integrity |
| REAL/SYNTHETIC contamination | E_CLASS_MIXED | Semantic |
| Illegal state / conflicting terminal outcome | E_STATE_INCONSISTENT | Semantic |
| Unknown schema/policy revision | E_POLICY_MISMATCH | Policy |
| Resource quota exceeded | E_RESOURCE_LIMIT (new code proposed) | Parser/runtime |

Multiple findings may appear in one report. Exit code must follow an approved severity
precedence, not whichever issue is encountered first. Diagnostics should include JSON
Pointer and stable check/reason codes, never raw secrets.

### 30.8 Decisions required

The decision holder must approve or revise the field catalog, observation-kind and
role enums, source_ref URI policy, identifier alphabet, null/omission semantics, limits,
terminal-outcome key, clock-skew policy, path normalization and symlink/hardlink policy,
error-code additions and exit precedence, privacy labels and redaction owner. This is
a proposal, not a formal decision.

### 30.9 Round-twenty-two disposition

No manifest schema, fixture, parser or validator code was created. No tests, dependency
operations, bundle processing, filesystem checks or digest calculations were run.
The field dictionary and limits remain PROPOSED / NOT APPROVED. No implementation,
acquisition, execution, installation or verification authority is granted.


## 31. Round-twenty-three bundle state machine and evidence-completeness review — 2026-12-13

> STATE-MACHINE DESIGN — PROPOSED / NOT APPROVED

Bundle lifecycle state is distinct from an approval decision and from an individual outcome. This proposal does not change the existing approval-event schema, F17 status, or any live approval state.

### 31.1 States

| State | Meaning | Minimum evidence |
|---|---|---|
| PLANNED | Collection plan exists; no acquisition-success claim | Bundle ID, schema/policy pins, subjects and plan |
| ACQUIRING | Bounded acquisition attempt active | Attempt ID, start event, collector/policy identity |
| INCOMPLETE | Attempt stopped without required evidence | Stop event, inventory, missing-item reasons, retry disposition |
| COMPLETE_UNSEALED | Required evidence present and required structural/integrity checks pass; no trusted seal | Frozen manifest, complete-to-plan inventory, checks report, limitations |
| SEALED | Complete bundle covered by approved detached seal that verifies | Seal, signer/key evidence, algorithm policy pin, verification report |
| INTEGRITY_FAILED | Integrity contradiction established | Failure report and affected references |
| POLICY_REJECTED | Pinned policy/trust requirement violated | Policy revision, rejection code and affected references |

COMPLETE_UNSEALED means complete only against the pinned plan and policy. It does not prove all conceivable sources were collected, source claims are true, publisher identity is authenticated, or an approval occurred.

### 31.2 Allowed transitions

| From | To | Guard |
|---|---|---|
| PLANNED | ACQUIRING | Authorized run; attempt ID and start event |
| ACQUIRING | INCOMPLETE | Stop/failure event and missing-evidence inventory |
| ACQUIRING | COMPLETE_UNSEALED | Plan satisfied; manifest frozen; required offline checks pass |
| INCOMPLETE | ACQUIRING | New attempt ID; old attempt retained; retry permitted |
| COMPLETE_UNSEALED | SEALED | Separately authorized sealing; detached seal verifies |
| Any nonterminal state | INTEGRITY_FAILED | Integrity contradiction confirmed and recorded |
| Any nonterminal state | POLICY_REJECTED | Pinned policy violation established and recorded |

No other transition is permitted by default. SEALED, INTEGRITY_FAILED and POLICY_REJECTED are terminal and immutable. A corrected/recollected bundle receives a new bundle_id and links to prior lineage; never rewrite a terminal bundle. Retry creates a new attempt record. Reuse of bundle identity after INCOMPLETE requires explicit policy; safe default is only before manifest freeze.

### 31.3 State invariants

- PLANNED has no acquisition-success assertion or terminal outcome.
- ACQUIRING has exactly one active attempt; concurrent writers are prohibited absent a reviewed concurrency protocol.
- INCOMPLETE lists every required item not obtained or checked; scheduling retry does not upgrade state.
- COMPLETE_UNSEALED requires frozen manifest, complete required-object inventory, unique IDs/paths, resolved references, matching sizes and SHA-256, and passing schema/semantic checks against pinned revisions. Limitations remain visible.
- SEALED additionally requires approved signer/key policy, detached seal over a defined canonical subject, and successful verification. A checksum inventory alone is not a seal.
- Later verified integrity contradiction supersedes a prior success with INTEGRITY_FAILED.
- POLICY_REJECTED is distinct from byte-integrity failure.
- Transitions are append-only and attributable to collector/verifier identity and pinned software/policy revision. A manifest cannot self-certify validity.

### 31.4 Evidence matrix

| Gate | PLANNED | ACQUIRING | INCOMPLETE | COMPLETE_UNSEALED | SEALED |
|---|---|---|---|---|---|
| Plan and schema/policy pins | Required | Required | Required | Required | Required |
| Attempt log | Plan | Start + active attempt | Stop + gaps | Closed attempt | Closed attempt |
| Manifest/inventory | Draft | Partial, marked | Partial, gaps explicit | Frozen, complete to plan | Same immutable inventory |
| Required object bytes | None | Partial | Partial | All required | Same immutable bytes |
| Size/hash checks | Not run | May be pending | Gaps disclosed | All required pass | Re-verified before seal |
| References/semantics | Plan only | Partial | Gaps disclosed | Required refs resolve | Same |
| Limitations | Assumptions | Observed so far | Missing evidence explained | Complete register | Same |
| Detached seal | Absent | Absent | Absent | Absent | Required and verified |
| Independent trust assessment | Not implied | Not implied | Not implied | Not implied | Only if separately evidenced |

No bundle state establishes technical approval, reviewer appointment, independent review or implementation authorization. Those remain separate governance records.

### 31.5 Result precedence

Individual checks use PASS, FAIL, INCOMPLETE, NOT_RUN and optionally NOT_APPLICABLE. Aggregate result is derived:

1. FAIL if any mandatory integrity or policy check fails; map to INTEGRITY_FAILED or POLICY_REJECTED as appropriate.
2. INCOMPLETE if no mandatory failure exists but required evidence/check is missing, unresolved, expired under policy, or NOT_RUN.
3. PASS_WITH_WARNINGS if all mandatory checks pass and only explicitly permitted non-blocking warnings remain.
4. PASS only if all required checks pass and no warning remains.
5. NOT_RUN if evaluation did not begin; never treat as pass.

Mixed FAIL and INCOMPLETE is overall FAIL while retaining both finding classes. Severity precedence is versioned and pinned. PASS cannot override a known integrity contradiction.

### 31.6 Exceptional evidence cases

- Missing: record expected role, absent reference, reason, discovery time and retry policy. Required missing evidence yields INCOMPLETE, not PASS.
- Conflicting: preserve all source objects/observations; never choose silently. If a mandatory assertion is affected, fail closed and leave adjudication unresolved.
- Expired: evaluate against explicit validity interval and trusted evaluation time. Retain historical evidence, but it cannot satisfy a current-validity gate. Without trusted time, return INCOMPLETE.
- Revoked: append a revocation observation with issuer, effective time, reason and source. Re-evaluate dependent outcomes; never delete original evidence. Unauthenticated revocation claims remain unverified.
- Superseded: preserve prior evidence and add an explicit supersession link.
- Unavailable source: distinguish unavailable, access denied, not found at observation time and confirmed absence. One 404/410 does not prove permanent absence.

### 31.7 Audit report and acceptance

Every transition/result identifies bundle_id, prior/new state, attempt ID, event time, actor, validator build, schema digest, policy digest, reason codes and evidence references. Re-runs create new reports; never overwrite prior PASS reports after later FAIL findings.

- [ ] Every allowed transition has positive and negative cases; all unlisted transitions reject.
- [ ] Terminal states cannot mutate/reopen; retry preserves history and gets a new attempt ID.
- [ ] COMPLETE_UNSEALED cannot be inferred from partial inventory; SEALED requires verifiable detached seal.
- [ ] Result precedence is deterministic and policy-pinned.
- [ ] Missing, conflict, expiry, revocation and supersession cases are covered.
- [ ] Bundle state never implies approval, independent review or implementation authority.
- [ ] Re-verification preserves historical reports.

### 31.8 Round-twenty-three disposition

This state machine is PROPOSED / NOT APPROVED. No live state changed; no bundle was acquired, sealed or verified; no schema, parser, validator, fixture or test was created or run. No signer, trust root or transition authority is appointed.

## 32. Round-twenty-four state-machine / manifest-field consistency audit — 2026-12-13

> CONSISTENCY REVIEW — PROPOSED / NOT APPROVED

This audit crosswalks the Round 22 manifest field dictionary (§30) and Round 23 lifecycle proposal (§31). It identifies field coverage and unresolved semantic gaps; it does not amend the approval-event schema or establish an implementation contract.

### 32.1 Field-to-state crosswalk

| Manifest field / group | PLANNED | ACQUIRING | INCOMPLETE | COMPLETE_UNSEALED | SEALED / failure terminal |
|---|---|---|---|---|---|
| schema_version, bundle_id, evidence_class | Required; pin format | Immutable | Immutable | Immutable | Immutable |
| created_at, collector, environment | Plan creator/context | Active collector context | Preserve attempt context | Finalized provenance | Preserve; add verifier/sealer identity in events, not overwrite collector |
| subjects | Planned subjects | Collected/observed subjects may be partial | Partial with gaps | Required plan coverage resolved | Same frozen set; failures retain references |
| objects[] descriptors | Expected roles may be planned separately | Partial inventory | Partial inventory with missing-role reasons | Complete required inventory; byte length and SHA-256 verified | Same immutable inventory |
| observations[] | Planning observations only | Append acquisition observations | Append stop/failure observations | Closed acquisition observations | Append verification/seal/revocation observations without rewriting prior records |
| outcomes[] | No success outcome | Provisional / NOT_RUN only | INCOMPLETE or NOT_RUN as applicable | Required outcomes resolved by pinned policy | SEALED does not itself change outcome; later integrity/policy failure recorded separately |
| limitations[] | Known plan constraints | Add observed limitations | Explicitly describe gaps | Complete limitation register | Retain; append new limitations if discovered |
| event/transition record | Plan-created event | Attempt-start and progress | Stop event and reasons | Completion/check events | Seal or terminal-failure event; append-only |

### 32.2 Outcome state is not bundle state

The current Round 22 dictionary names outcome.state but does not yet define its enum or the exact relation to bundle lifecycle state. Round 23 defines bundle states and check-result states separately. They must not be collapsed into one field.

Proposed separation:
- bundle_state: lifecycle of the evidence container (the seven states in §31).
- check_result: PASS, PASS_WITH_WARNINGS, INCOMPLETE, FAIL, NOT_RUN, optionally NOT_APPLICABLE; scoped to one named check and policy revision.
- outcome.state: status of one subject-specific decision/evidence assertion. Its enum remains undecided and must not reuse bundle_state by implication.
- approval_disposition: a governance decision such as APPROVED / REJECTED / DEFERRED only where a valid attributable approval record exists; not inferred from outcome.state or bundle_state.

### 32.3 Required field gaps

| Gap | Why current dictionary is insufficient | Proposed resolution for decision |
|---|---|---|
| bundle_state absent from top-level field dictionary | §31 lifecycle cannot be serialized unambiguously | Add explicit bundle_state enum, or define an external append-only lifecycle event stream as the sole authoritative state source |
| transition event shape not defined | prior/new state, actor, attempt and reason cannot be validated consistently | Define transition_id, bundle_id, from_state, to_state, occurred_at, actor_ref, attempt_id, reason_codes, policy_ref, evidence_refs |
| attempt identity absent | retries and concurrent attempts cannot be distinguished | Add attempt_id and attempt sequence; define uniqueness and retry lineage |
| check identity/result absent or under-specified | aggregate precedence cannot be reproduced | Define check_id, check_kind, check_result, mandatory flag, policy_ref, evaluated_at, finding_refs |
| manifest freeze/version absent | completion and sealing need a stable subject | Define immutable manifest digest, canonicalization profile and freeze event; exact fields await approval |
| seal metadata absent | SEALED cannot be evidenced by current field list | Define detached seal object reference, signed subject digest, algorithm, key identifier, signer identity and verification result; never store private key material |
| trusted time/validity absent | expiry and revocation decisions cannot be evaluated deterministically | Define time source, observed_at, effective_at, valid_from/valid_until and uncertainty handling |
| revocation/supersession relations absent | dependent outcomes cannot be traced | Define typed source/evidence relation with issuer, effective time, reason and supersedes/revokes reference |
| terminal finding provenance absent | later failure must not overwrite prior PASS | Append finding/report IDs with validator build, schema/policy digest and source evidence references |

### 32.4 Cross-field invariants to resolve

1. bundle_id, attempt_id, transition_id, check_id and outcome identifiers have distinct namespaces and uniqueness scopes.
2. Every transition references exactly one bundle and, when applicable, one attempt; from_state must equal the immediately preceding accepted state.
3. A transition to COMPLETE_UNSEALED requires a frozen manifest digest and all mandatory checks to have passing results under the same pinned policy.
4. A transition to SEALED requires the seal to cover the exact frozen manifest digest and the approved canonicalization/signature profile.
5. A later INTEGRITY_FAILED or POLICY_REJECTED event does not mutate earlier outcome/check records; it appends a new finding and updates the derived current bundle state.
6. Missing required objects cannot be represented by an empty objects array; empty means known none, while missing/unknown must use explicit gap records and reason codes.
7. REAL and SYNTHETIC evidence-class separation applies to every referenced object and event; mixed-class bundles must be rejected under the current proposed rule.
8. Event timestamps, source timestamps, effective timestamps and evaluation timestamps are distinct concepts; no implicit substitution is allowed.
9. A seal proves only the signed bytes/subject under a key policy; it does not prove source truth, approval authority, reviewer independence or implementation authorization.

### 32.5 Serialization design options

- Option A — snapshot: include current bundle_state and a transition/event history in manifest. Simpler read, but every state update changes the manifest and complicates stable sealing.
- Option B — immutable manifest plus append-only lifecycle log: freeze manifest once; store state transitions and check reports as separate objects, each referencing the manifest digest. Preferred because the sealed subject remains stable and history is preserved.
- Option C — external state database: operationally convenient but introduces a mutable authority and synchronization/recovery requirements; not suitable as the sole evidence record without an independently verifiable export.

Recommended direction: Option B. This is a recommendation only; the decision holder must choose the authoritative state source, event encoding, canonicalization, concurrency/CAS semantics and recovery behavior.

### 32.6 Unresolved decisions before schema drafting

- Whether bundle_state is a manifest field or derived solely from lifecycle events.
- Exact enum and semantics for outcome.state, check_result and approval_disposition.
- Required transition/check/seal/revocation/supersession record shapes and identifier scopes.
- Whether each check report is a separate object or embedded observation/outcome.
- Canonical manifest freeze point, digest algorithm/profile and seal subject definition.
- How concurrent writers are excluded and how append-only history is protected from rollback.
- Exact REAL/SYNTHETIC propagation and whether separate bundles may reference each other across evidence classes.
- Whether expiry/revocation invalidates only current eligibility or also triggers terminal POLICY_REJECTED; define policy-specific mapping.

### 32.7 Round-twenty-four disposition

The crosswalk exposes concrete serialization gaps; it is not a schema approval. Option B is recommended but not adopted. No JSON Schema, fixture, parser, validator, test or runtime code was created or run. No bundle was acquired, sealed or verified, and no live approval/review/authorization status changed.

## 33. Round-twenty-five pre-schema architecture outline — 2026-12-13

> PRE-SCHEMA DESIGN OUTLINE — PROPOSED / NOT APPROVED; NOT A JSON SCHEMA ARTIFACT

This section converts the Round 22–24 decisions and gaps into a candidate object model. The snippets below are illustrative JSON-like shapes only. They are not machine-validated, normative, or ready for implementation.

### 33.1 Proposed document/object boundaries

| Object | Storage boundary | Mutability | Purpose |
|---|---|---|---|
| Manifest | `manifest.json` | Immutable after freeze | Identifies bundle, evidence class, subjects, objects, collection scope and limitations |
| Acquisition attempt | `events/attempts/*.json` or event stream | Append-only | Records each bounded collection attempt and retry lineage |
| Lifecycle transition | `events/transitions/*.json` or event stream | Append-only | Records accepted state changes and their guards/evidence |
| Check report | `checks/*.json` | Immutable per run | Records schema/semantic/integrity/policy check outcomes |
| Seal envelope | `seal.json` | Detached, immutable | Signs a precisely defined frozen manifest subject; optional until trusted seal policy approved |
| Evidence objects | `objects/sha256/<prefix>/<digest>` | Immutable | Exact source bytes and derived artifacts, separately identified |

Preferred conceptual model is the Round 24 Option B: immutable manifest plus separately referenced append-only lifecycle/check records. The event-log file encoding, transaction boundary and rollback protection remain undecided.

### 33.2 Illustrative manifest shape

```json
{
  "schema_version": "1.0-draft",
  "bundle_id": "bundle-example-001",
  "evidence_class": "SYNTHETIC",
  "created_at": "2026-12-13T00:00:00Z",
  "collector": { "actor_ref": "actor-example", "software_ref": "collector-build-example" },
  "environment": { "platform": "example-platform" },
  "subjects": [{ "subject_id": "subject-example", "kind": "approval-evidence" }],
  "objects": [{
    "object_id": "object-example",
    "path": "objects/sha256/ab/example-digest",
    "media_type": "application/json",
    "byte_length": 123,
    "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "role": "source-record",
    "derived_from": []
  }],
  "observations": [],
  "outcomes": [],
  "limitations": []
}
```

The values are placeholders and do not constitute evidence. `bundle_state` is intentionally omitted from this immutable manifest in the preferred design; the current state is derived from the validated append-only transition history. This choice remains subject to explicit approval.

### 33.3 Illustrative append-only event records

Attempt record (illustrative):

```json
{
  "event_type": "attempt_started",
  "event_id": "event-example-001",
  "bundle_id": "bundle-example-001",
  "attempt_id": "attempt-example-001",
  "occurred_at": "2026-12-13T00:00:00Z",
  "actor_ref": "actor-example",
  "policy_ref": "policy-digest-example",
  "manifest_ref": "manifest-digest-example"
}
```

Transition record (illustrative):

```json
{
  "event_type": "bundle_transition",
  "event_id": "event-example-002",
  "bundle_id": "bundle-example-001",
  "from_state": "PLANNED",
  "to_state": "ACQUIRING",
  "attempt_id": "attempt-example-001",
  "occurred_at": "2026-12-13T00:00:01Z",
  "actor_ref": "actor-example",
  "reason_codes": ["AUTHORIZED_ATTEMPT_STARTED"],
  "policy_ref": "policy-digest-example",
  "evidence_refs": []
}
```

Check report (illustrative):

```json
{
  "check_report_id": "check-example-001",
  "bundle_id": "bundle-example-001",
  "manifest_ref": "manifest-digest-example",
  "validator_ref": "validator-build-example",
  "schema_ref": "schema-digest-example",
  "policy_ref": "policy-digest-example",
  "evaluated_at": "2026-12-13T00:01:00Z",
  "checks": [{
    "check_id": "check-example-structural",
    "check_kind": "manifest-structure",
    "mandatory": true,
    "check_result": "PASS",
    "finding_refs": []
  }]
}
```

### 33.4 Candidate responsibility separation

- Manifest schema validates the immutable snapshot's field shape, local types, required fields and simple constraints.
- Event schema validates individual attempt/transition records; a semantic state-machine validator checks ordering, predecessor state, uniqueness, actor/policy references and allowed transitions.
- Check-report schema validates report shape; semantic aggregation applies pinned precedence and mandatory-check policy.
- Object verifier checks path containment, byte length and digest against exact bytes; schema validation alone cannot establish these facts.
- Seal verifier checks signature and signed subject under an independently approved trust policy; a `SEALED` state is not accepted merely because a seal-shaped JSON object exists.
- External trust/revocation checks are separate, time-sensitive and must preserve source observations and policy revisions.

### 33.5 Candidate schema composition (not normative)

A future Draft 2020-12 design may use separate schema resources for manifest, attempt event, transition event, check report and seal envelope, each with a stable `$id` and pinned `$schema`. Prefer explicit discriminators and `unevaluatedProperties: false` at the composed top-level boundary. Use local-only `$ref`; remote schema retrieval is out of scope. Cross-record ordering, digest verification, filesystem safety, signature trust and revocation cannot be expressed by JSON Schema and require separate validators.

No `$id`, schema version, field enum, `format` assertion behavior, canonicalization profile or seal algorithm is selected by this outline. Avoid implying that the illustrative `1.0-draft` value is a registered version.

### 33.6 Pre-schema approval gates

Before a formal schema artifact is created, the decision holder must settle: (a) immutable manifest versus event source of truth; (b) exact manifest fields and requiredness; (c) event record types and ordering/CAS model; (d) distinct enum domains; (e) identifier namespaces; (f) canonicalization/digest and freeze semantics; (g) seal subject and trust policy; (h) REAL/SYNTHETIC reference propagation; (i) time/expiry/revocation semantics; and (j) schema ownership/versioning and compatibility policy.

### 33.7 Round-twenty-five disposition

This is a design outline only. No `.schema.json` or fixture file was created, no JSON Schema validator was run, and no code, dependency, test, bundle, seal or live approval record was created or changed. All object shapes and sample values are illustrative and non-authoritative.


## 34. Round-twenty-six field dictionary and type-constraint review — 2026-12-13

> FIELD CONTRACT REVIEW — PROPOSED / NOT APPROVED; NOT A SCHEMA FILE

This section turns the Round 22–25 outline into a reviewable field contract. Names and constraints below are candidate normative vocabulary only; the decision holder must approve them before a formal schema is authored. `REQUIRED`, `OPTIONAL` and `CONDITIONAL` describe this proposal, not an approved contract.

### 34.1 Common scalar conventions

| Type | Proposed constraint | Notes |
|---|---|---|
| Identifier | ASCII string, 1–128 chars, `^[A-Za-z0-9][A-Za-z0-9._:-]*$` | Case-sensitive; no trim, casefold or Unicode normalization |
| SHA-256 | 64 lowercase hexadecimal chars | Digest algorithm must be explicit in field semantics; never confuse Git object IDs with evidence digests |
| UTC timestamp | RFC 3339 date-time with explicit `Z` or numeric offset | Preserve original lexical value; trusted-time policy and skew tolerance are separate decisions |
| Media type | ASCII `type/subtype`, 1–127 chars | Parameter policy and registry validation remain to be decided |
| Relative object path | `/` separators, no absolute path, empty segment, `.` or `..`, backslash, drive prefix or encoded traversal | Runtime must enforce canonicalization and root containment; regex alone is insufficient |
| Reason code | ASCII identifier, 1–64 chars | Controlled registry, unknown-code handling to be decided |
| URI/reference | Absolute URI string under an explicit scheme allowlist | No implicit network fetch; URI format assertion requires registered checker and fail-closed initialization |
| Count/length | Non-negative integer; bounded by separately approved quotas | JSON Schema max values do not replace runtime byte/aggregate quotas |
| Boolean | JSON boolean only | No string or numeric coercion |

### 34.2 Immutable manifest fields

| Field | Proposed type | Requiredness | Constraint / semantic rule |
|---|---|---|---|
| schema_version | string | REQUIRED | Exact schema version identifier; no implicit compatibility fallback |
| bundle_id | Identifier | REQUIRED | Globally unique within the defined issuer namespace; namespace still needs approval |
| evidence_class | enum `REAL`, `SYNTHETIC` | REQUIRED | One class per bundle; transitive reference mixing prohibited unless explicitly approved |
| created_at | timestamp | REQUIRED | Manifest creation time, not proof of trusted time |
| collector | object | REQUIRED | `actor_ref`, `software_ref`; both typed references |
| environment | object | REQUIRED | Explicitly allowlisted descriptive fields; no secrets or unrestricted environment dump |
| subjects | array of subject descriptors | REQUIRED | Proposed min 1; unique `subject_id`; exact descriptor fields need decision |
| objects | array of object descriptors | REQUIRED | Empty only when known to contain no objects; required roles/gaps separately represented |
| observations | array | REQUIRED | Empty means none recorded, not unknown; unique observation IDs |
| outcomes | array | REQUIRED | Proposed min 1; outcome enum unresolved; unique outcome IDs |
| limitations | array | REQUIRED | Empty means none known; each limitation has code and description |

### 34.3 Object descriptor fields

| Field | Proposed type | Requiredness | Constraint / semantic rule |
|---|---|---|---|
| object_id | Identifier | REQUIRED | Unique within bundle |
| path | relative object path | REQUIRED | Canonical, unique, bundle-root contained |
| media_type | media type | REQUIRED | Syntactic type/subtype; registry policy separate |
| byte_length | non-negative integer | REQUIRED | Must equal exact stored byte count; maximum enforced at runtime |
| sha256 | SHA-256 | REQUIRED | Must match exact raw object bytes |
| role | controlled string/enum | REQUIRED | Role vocabulary and extensibility policy unresolved |
| derived_from | array of object IDs | REQUIRED | Empty means no known parent; every reference resolves exactly once; graph acyclic |

### 34.4 Attempt and transition event fields

Attempt-start candidate fields: `event_id`, `event_type=attempt_started`, `bundle_id`, `attempt_id`, `occurred_at`, `actor_ref`, `policy_ref`, `manifest_ref`. Stop/completion events additionally require terminal disposition, reason codes and referenced check report. Attempt IDs are unique per bundle; event IDs unique within the event authority namespace.

Transition candidate fields: `event_id`, `event_type=bundle_transition`, `bundle_id`, `from_state`, `to_state`, `attempt_id` when applicable, `occurred_at`, `actor_ref`, `reason_codes`, `policy_ref`, `evidence_refs`, and `predecessor_event_ref` or an equivalent sequence/CAS token. A transition must have exactly one valid predecessor; genesis is separately defined. Allowed transitions and terminal-state rules are in §31.

### 34.5 Check report fields

| Field | Proposed type | Requiredness | Constraint / semantic rule |
|---|---|---|---|
| check_report_id | Identifier | REQUIRED | Unique per report |
| bundle_id | Identifier | REQUIRED | References exactly one bundle |
| manifest_ref | SHA-256/digest reference | REQUIRED | Identifies frozen manifest bytes and canonicalization profile |
| validator_ref | immutable software/build reference | REQUIRED | Identifies exact validator build |
| schema_ref | immutable schema digest reference | REQUIRED | Identifies exact schema revision |
| policy_ref | immutable policy digest reference | REQUIRED | Identifies exact policy revision |
| evaluated_at | timestamp | REQUIRED | Evaluation time, not source observation time |
| checks | array | REQUIRED | At least one check; unique check_id |
| check_id | Identifier | REQUIRED | Unique within report |
| check_kind | controlled string/enum | REQUIRED | Registry and versioning unresolved |
| mandatory | boolean | REQUIRED | Determines aggregation under pinned policy |
| check_result | enum `PASS`, `FAIL`, `INCOMPLETE`, `NOT_RUN`, `NOT_APPLICABLE` | REQUIRED | `NOT_APPLICABLE` requires explicit policy reason |
| finding_refs | array of references | REQUIRED | Every reference resolves; empty means no findings |

### 34.6 Seal and exceptional-evidence fields

Seal envelope candidate: `seal_id`, `bundle_id`, `manifest_digest`, `canonicalization_profile`, `signature_algorithm`, `key_id`, `signer_ref`, `signed_at`, `signature_object_ref`, `trust_policy_ref`, `verification_report_ref`. Private key material is prohibited. Required algorithms, key custody, trust roots and signed-subject encoding remain unapproved.

Revocation/supersession observation candidate: `observation_id`, `kind`, `subject_ref`, `issuer_ref`, `effective_at` when known, `observed_at`, `reason_code`, `source_ref`, `authenticity_result`, and `supersedes_ref` or `revokes_ref` as applicable. Missing, unknown and unverified values must not be represented by invented defaults or empty strings.

### 34.7 Requiredness, nullability and unknowns

- Default: fields are required unless explicitly designated optional/conditional in the approved dictionary.
- Null is disallowed by default. Inapplicable conditional fields are omitted, not null.
- Empty arrays mean known none; they never stand for not collected, unknown or not evaluated.
- Unknown values use explicit status/observation records; do not invent a sentinel string in a typed value field.
- JSON Schema `default` is annotation only; validators must not mutate input or fill fields.
- Unknown properties are rejected at each normative object boundary after composition is complete.

### 34.8 Constraints requiring non-schema validation

JSON Schema can check local type, requiredness, enum, simple bounds, patterns, array uniqueness and selected local conditionals. Separate semantic/runtime checks are required for: unique IDs across arrays; reference resolution; path canonicalization/root containment; byte length and digest; derived_from acyclicity; event ordering/predecessor/CAS; transition permissions; state aggregation; trusted time/expiry/revocation; evidence-class closure; cryptographic signature and trust; concurrency/anti-rollback; privacy/redaction and quota enforcement.

### 34.9 Decision blockers before formal schema authoring

1. Identifier namespace and global-vs-bundle uniqueness scopes.
2. Exact subject, observation, outcome, limitation and role dictionaries.
3. Whether event records use one discriminated envelope or separate schema resources.
4. Exact attempt terminal statuses, transition genesis/predecessor and CAS semantics.
5. Digest reference encoding and canonicalization profile for manifest bytes.
6. URI schemes, media-type parameters and reason-code registry policy.
7. Trusted timestamp source, skew, expiry and revocation semantics.
8. Seal algorithms, key/trust policy and signed subject definition.
9. REAL/SYNTHETIC cross-reference closure and whether cross-bundle lineage is allowed.
10. Approved maximum sizes/counts and operational quotas.
11. Schema `$id`, ownership, versioning, compatibility and format assertion policy.

### 34.10 Round-twenty-six disposition

This is a proposed field dictionary only. It does not create or approve a formal schema. No JSON Schema artifact, fixture, code, test, dependency installation, evidence acquisition, seal or verification was created or run. No live approval, review or authorization status changed.


## 35. Round-twenty-seven schema ambiguity and boundary-condition defect review — 2026-12-13

> DESIGN DEFECT REGISTER — PROPOSED / NOT APPROVED; NO FORMAL SCHEMA OR IMPLEMENTATION

This review stress-tests the Round 22–26 vocabulary against ambiguous states, missing evidence, cross-record references and temporal changes. Findings are design defects or unresolved contract choices, not claims that a runtime implementation currently behaves incorrectly.

### 35.1 Severity model

- **BLOCKER**: a formal schema/validator cannot be specified safely until the authority resolves the semantic contract.
- **HIGH**: a schema could be drafted, but independent semantic rules and negative cases must be specified first.
- **MEDIUM**: wording or interoperability choice that must be pinned before conformance claims.

### 35.2 Defect register

| ID | Severity | Ambiguity / failure mode | Required resolution / safe interim rule |
|---|---|---|---|
| D27-01 | BLOCKER | `outcome.state`, `check_result` and `bundle_state` can all appear to express PASS/FAIL or completion | Give each a disjoint domain: check_result = one check execution result; outcome.state = evidence acquisition/subject outcome; bundle state = lifecycle projection from transition history. No field may be copied or inferred from another without a named aggregation rule. |
| D27-02 | BLOCKER | A PASS check may coexist with a later integrity failure, revocation or policy rejection | Reports are immutable snapshots at `evaluated_at`; current status is a projection over ordered events and applicable later observations. Never overwrite historical PASS; current status may be FAIL/REVOKED/SUPERSEDED under a pinned policy. Define precedence and trusted-time semantics. |
| D27-03 | BLOCKER | REAL/SYNTHETIC classification could be bypassed through references, derived objects, cross-bundle links or embedded source material | Define transitive evidence-class closure across every referenced object/event/report/manifest. Until approved, prohibit cross-class references and classify all generated fixtures SYNTHETIC. REAL records must not contain synthetic provenance. |
| D27-04 | BLOCKER | Identifier uniqueness scopes differ (within array, bundle, issuer, repository or globally) | Define a namespace tuple and scope for each ID type; reject duplicate IDs within the declared scope. Never assume globally unique from a regex. |
| D27-05 | HIGH | Missing, null, empty and unknown may be conflated | Missing required = invalid; null = invalid unless explicitly permitted; empty collection = known none; unknown/unobserved = explicit status with provenance; not evaluated = NOT_RUN. |
| D27-06 | HIGH | Timestamp lexical values, offsets, clock skew and effective-vs-observed time are unclear | Separate `occurred_at`, `observed_at`, `effective_at`, `evaluated_at`, `signed_at`; require explicit offset; preserve lexical input; compare instants only under pinned time policy. An untrusted timestamp never proves trusted time. |
| D27-07 | HIGH | Transition events lack a fully defined genesis/predecessor and concurrency model | Require genesis event, monotonically increasing sequence or predecessor digest, and compare-and-swap append semantics; reject forks, gaps, duplicate sequence and rollback. Exact mechanism remains a decision. |
| D27-08 | HIGH | `manifest_ref`/`schema_ref`/`policy_ref` digest representation is not explicit | Use typed digest references carrying algorithm, digest and immutable subject identity; pin canonicalization profile for manifest digest. Bare string digest must not ambiguously identify different byte domains. |
| D27-09 | HIGH | `NOT_APPLICABLE`, `NOT_RUN`, `INCOMPLETE`, warning and mandatory-check aggregation can conflict | Pin per-check applicability reason, mandatory semantics and aggregation truth table. A mandatory NOT_RUN cannot yield PASS; non-mandatory NOT_RUN must remain visible. |
| D27-10 | HIGH | A seal can be valid for old bytes but misrepresented as current after manifest change or revocation | Seal binds exact immutable subject digest and canonicalization profile. Any new manifest means new bundle revision/identity; later revocation is an appended observation, not mutation of seal. Current trust requires a separate policy evaluation. |
| D27-11 | HIGH | URI and source reference validation may accidentally trigger network access or allow unsafe schemes | JSON Schema format validation is syntax-only. External acquisition requires a separate explicit policy gate, HTTPS allowlist, DNS/IP/redirect controls and independent acquisition authorization. No dereference during validation. |
| D27-12 | MEDIUM | Path strings may have platform-specific aliases, Unicode normalization, case-fold collisions, symlink/hardlink escape or encoded separators | Adopt a canonical path grammar and collision policy; reject ambiguous encodings; runtime uses descriptor-relative no-follow operations and verifies containment. JSON Schema pattern is not filesystem proof. |
| D27-13 | MEDIUM | Outcome and observation enum vocabularies are open-ended but schema may freeze them accidentally | Version registries and unknown-code policy; unknown mandatory semantics fail closed, unknown descriptive observations may be preserved but cannot grant PASS. |
| D27-14 | MEDIUM | `maxLength` counts characters, not UTF-8 bytes; nested objects can exceed resource limits | Enforce byte-size, depth, count and aggregate quotas in parser/runtime before expensive validation; schema limits are additional only. |

### 35.3 Explicit state separation proposal

- `check_result`: `PASS | FAIL | INCOMPLETE | NOT_RUN | NOT_APPLICABLE`; one validator check at one evaluation point.
- `outcome.state`: proposed separate acquisition/subject lifecycle domain such as `OBSERVED | NOT_OBSERVED | PARTIAL | CONFLICTING | REVOKED | SUPERSEDED`; exact enum not selected.
- `bundle_state`: not stored in immutable manifest; derived from append-only lifecycle events under a pinned state-machine version. Candidate states remain those in §23.
- `current_assessment`: derived from immutable check reports plus subsequent revocation/supersession/trust observations under a named policy and trusted-time basis. It is not an editable field in the original report.

### 35.4 Required cross-record invariants

1. Every reference resolves to exactly one typed subject in the declared namespace; dangling and ambiguous refs fail.
2. Every event has a unique ID and exactly one predecessor except the single genesis event; forks and rollback fail closed.
3. A check report identifies exact manifest, schema, validator and policy digests; no floating branch/tag reference.
4. A PASS assessment requires every mandatory check to be PASS, no unresolved mandatory check, complete required evidence, valid object digests, and any required trust/seal conditions under the pinned policy.
5. Later adverse observations do not rewrite old reports; they create a new current assessment and preserve prior state history.
6. Synthetic fixtures and their descendants remain SYNTHETIC; a REAL bundle cannot cite a synthetic object as source evidence.
7. Empty arrays never mean “not collected”; a collection failure must create a failed/incomplete attempt event.
8. Path safety, byte length, digest, graph acyclicity, signature validity and trusted-time evaluation require non-schema checks.

### 35.5 Minimum negative-case additions for a future test plan

- A PASS check followed by a later digest mismatch must not leave current assessment PASS.
- A mandatory check with NOT_RUN must not aggregate to PASS.
- Cross-class reference REAL → SYNTHETIC and SYNTHETIC → REAL must be rejected unless an explicit, approved exception model exists.
- Duplicate IDs across two different arrays but within the same declared namespace must fail.
- Two genesis events, a fork, a sequence gap and a predecessor cycle must fail.
- A seal over digest A must not validate manifest bytes B.
- A syntactically valid `file:` or unapproved URI must not cause dereferencing or acquisition.
- A Unicode/case-fold/path-separator collision must be rejected by the runtime path policy.
- Missing required field, explicit null, empty list and explicit unknown state must produce distinct outcomes.
- An untrusted future timestamp must not satisfy expiry or revocation checks.

### 35.6 Disposition and blockers

D27-01 through D27-04 are formal-schema blockers. D27-05 through D27-11 are high-priority semantic contract blockers. D27-12 through D27-14 require explicit runtime-policy treatment before conformance testing. The recommended interim posture is fail-closed, no network dereferencing, immutable historical records, append-only adverse observations, and no REAL/SYNTHETIC mixing.

No formal schema, fixtures, code, tests, validator execution, dependency installation, evidence acquisition or seal was created or performed. No approval, appointment, independent review, F17 state or implementation authorization changed.


## 36. Round-twenty-eight disposition matrix for D27-01..D27-14 — 2026-12-13

> DISPOSITION MATRIX — RECOMMENDATIONS ONLY; NO FORMAL APPROVAL

### 36.1 Authority classes

- **A — accountable policy/decision holder:** must approve semantic meaning, risk acceptance, authority boundaries, evidence classes, trust policy and lifecycle effects. A technical author cannot decide these by implementation choice.
- **T — technical specification owner:** may draft syntax, deterministic algorithms, bounds and conformance rules, but the accountable holder must approve the resulting normative contract before it is treated as binding.
- **I — implementation/operations owner:** may later implement only within a separately granted, path- and action-bounded authorization. This role cannot approve policy or independently review its own work.
- **R — independent reviewer:** a real, separately appointed and accepting qualified person who did not author the reviewed material. Not appointed; this matrix does not appoint one.

### 36.2 Issue-by-issue disposition matrix

| Finding | Recommended disposition | Decision class | Required approval / acceptance evidence | Proposed acceptance criterion |
|---|---|---|---|---|
| D27-01 state domains overlap | Reserve `check_result` for one check; `outcome.state` for acquisition/subject outcome; `bundle_state` as event-derived lifecycle projection; `current_assessment` as policy-derived present assessment | A + T | Attributable policy decision approving four definitions and their transition/aggregation ownership | No field is overloaded; each value has one authoritative producer and a versioned derivation rule |
| D27-02 later adverse event vs PASS | Preserve immutable historical report; append adverse event; recompute current assessment with explicit effective/observed time | A | Decision on retroactivity, effective-time authority, revocation and historical assessment semantics | Old report bytes remain unchanged; current assessment reflects applicable adverse evidence and cites its policy/time basis |
| D27-03 evidence-class closure | Prohibit REAL↔SYNTHETIC references and derived lineage mixing; all generated fixtures SYNTHETIC | A | Decision approving transitive closure scope and any exceptional disclosure mechanism | Traversal of all typed references and derived_from edges finds no class crossing; fail closed on unknown reference type |
| D27-04 identifier uniqueness | Define typed namespace tuple `(issuer_id, record_kind, identifier)` with per-bundle constraints where suitable; avoid claiming global uniqueness without issuer authority | A + T | Decision naming issuer namespace authority and scope for each ID family | Duplicate detection is deterministic across all declared scopes and test vectors cover cross-array duplicates |
| D27-05 missing/null/empty/unknown | Missing required invalid; null invalid by default; empty means known none; unknown/unobserved explicit status; NOT_RUN means not evaluated | A + T | Approval of semantic distinctions and allowed optional fields | Four cases yield distinct deterministic validation/assessment results |
| D27-06 timestamps | Keep occurred/observed/effective/evaluated/signed distinct; require explicit offset; compare instants only; no trusted-time inference from self-asserted timestamp | A + T | Decision on trusted clock sources, skew, expiry and time evidence | Time policy is pinned; tests cover offsets, skew, future timestamps, effective vs observed time |
| D27-07 event ordering/CAS | Single genesis; append sequence + predecessor digest or equivalent CAS; reject forks/gaps/replay/rollback | A + T | Approval of authoritative log store, concurrency model and recovery semantics | Concurrent append yields one valid successor; fork/gap/replay/rollback is detectable and rejected |
| D27-08 typed digest references | Use `{algorithm, digest, subject_kind, subject_id, canonicalization_profile?}` rather than unqualified digest strings | T, with A approval | Technical schema proposal plus approval of digest domains and canonicalization policy | Every digest reference states algorithm and byte domain; exact subject is resolvable and immutable |
| D27-09 aggregation | Mandatory NOT_RUN/INCOMPLETE/FAIL prevents PASS; NOT_APPLICABLE requires policy reason; nonmandatory unresolved remains visible | A + T | Approval of complete aggregation truth table and policy versioning | Exhaustive truth table is deterministic; no mandatory unresolved state can yield PASS |
| D27-10 seal vs later revocation | Seal binds immutable exact digest and canonicalization; revocation is a later event; current trust separately assessed | A | Approval of seal subject, trust roots, algorithms, key custody and revocation effect | Signature verification answers only exact-byte integrity/authenticity under named key; current trust is separately reported |
| D27-11 URI/network boundary | Schema validates syntax only; validator never dereferences; acquisition is separate, allowlisted and separately authorized | A + T | Approval of URI schemes and acquisition trust/safety policy | Validation produces zero network requests; acquisition requires independent explicit gate |
| D27-12 canonical path | Restrict canonical relative path grammar; reject ambiguous encoding/collisions; runtime no-follow/root-contained file operations | T + A | Technical path specification and approval of supported platforms/filesystem threat model | Adversarial path corpus rejects traversal, aliases, case/Unicode collisions, symlink/hardlink escape |
| D27-13 enum registry | Version controlled registries; unknown mandatory semantics fail closed; descriptive unknowns may be preserved but never grant PASS | A + T | Approval of registry owner, compatibility and unknown-code policy | Every enum has versioned owner; unknown mandatory value cannot pass validation/assessment |
| D27-14 quotas | Parser enforces byte/depth/count/aggregate caps before expensive processing; schema bounds supplementary | A + T | Approval of operational limits, threat model and resource budget | Oversize input rejected before resource exhaustion; limits are versioned and tested at boundaries |

### 36.3 Dependency order

1. Resolve D27-01 through D27-04 first: semantic domains, temporal model, class closure and identifier namespace shape the record model.
2. Resolve D27-05 through D27-09 next: presence semantics, time, event log, digest references and aggregation depend on the record model.
3. Resolve D27-10 and D27-11: seal/trust and acquisition boundary depend on immutable identities and digest domains.
4. Resolve D27-12 through D27-14: path, registry and quota policies can be finalized against the chosen platform/threat model.
5. Only after attributable decisions are recorded may the technical owner produce a formal schema proposal and negative/positive fixture plan. Implementation and execution remain separately gated.

### 36.4 Recommended decision packet

For each A-class item, the decision packet must identify: decision holder identity and authority basis; exact finding and proposed disposition; exact worksheet/addendum revision; APPROVE / REJECT / DEFER; rationale and conditions; effective timestamp; signature or attributable source evidence; and any expiry/revocation rule. A repository account name or comment alone does not prove a person's real-world identity or delegated authority.

For T-class items, the technical owner records the exact deterministic specification and conformance corpus proposal, then submits it for accountable approval. For I-class work, a separate authorization must name implementer, allowed paths/actions, prohibited paths/actions, test scope, dependencies, time window and revocation mechanism. R-class review requires separate appointment and acceptance evidence.

### 36.5 Current disposition

All fourteen findings remain OPEN / PROPOSED. This matrix is not an approval, appointment, independent review or implementation authorization. No issue is marked accepted or closed. No formal schema, fixtures, code or tests were created/run; no dependency installed, evidence acquired, signed or verified; F17 status is unchanged.


## 37. Round-twenty-nine pre-schema readiness and dependency audit — 2026-12-13

> READINESS AUDIT — DOCUMENTARY REVIEW ONLY; NO FORMAL APPROVAL

### 37.1 Executive result

**Formal Schema readiness: NOT READY.** The design has enough material for a structured draft outline and a decision packet, but not enough attributable policy decisions to publish a normative schema or claim conformance. The fourteen D27 findings remain OPEN / PROPOSED. No finding is treated as approved merely because a recommendation and acceptance criterion exist.

### 37.2 Ownership and evidence completeness

| Requirement | Current evidence in this workstream | Audit result |
|---|---|---|
| Named accountable decision holder for each A-class decision | No attributable appointment/authority evidence in the reviewed records | NOT EVIDENCED |
| Technical specification owner acceptance | No attributable acceptance tied to a frozen revision | NOT EVIDENCED |
| Independent reviewer appointment and acceptance | F17 records reviewer NOT APPOINTED | NOT SATISFIED |
| Independent review report | F17 records independent review NOT PERFORMED | NOT SATISFIED |
| Exact decision packet per A-class issue | Round 28 defines required fields, but no signed/attributable decision packets supplied | NOT SATISFIED |
| Formal technical approval of the exact document revision | F17 records OPEN / PENDING EVIDENCE | NOT SATISFIED |
| Schema implementation authorization | Existing request remains a request; no attributable approval | NOT GRANTED |
| Validator implementation authorization | Existing request remains a request; no attributable approval | NOT GRANTED |
| Dependency/install authorization | Candidate dependencies remain unapproved; no complete approved lock/provenance packet | NOT GRANTED |

No role is assigned to a person by this audit. A GitHub username, commit author field or repository comment is not by itself identity verification, appointment, acceptance or delegated authority.

### 37.3 D27 issue disposition audit

| Finding | Decision dependency | Current status | Can be finalized without accountable decision? |
|---|---|---|---|
| D27-01 state-domain separation | Authoritative meanings and derivation ownership | OPEN | No |
| D27-02 later adverse event vs historical PASS | Retroactivity, effective time, revocation semantics | OPEN | No |
| D27-03 evidence-class closure | REAL/SYNTHETIC transitive boundary | OPEN | No |
| D27-04 identifier namespace | Issuer authority and uniqueness scope | OPEN | No |
| D27-05 missing/null/empty/unknown | Data meaning and optionality policy | OPEN | No |
| D27-06 timestamp model | Trusted clock, skew and effective-time policy | OPEN | No |
| D27-07 event ordering/CAS | Authoritative event store and concurrency model | OPEN | No |
| D27-08 typed digest references | Digest byte domains and canonicalization | OPEN | No |
| D27-09 result aggregation | Mandatory/applicability truth table | OPEN | No |
| D27-10 seal and revocation | Trust roots, key custody and revocation effect | OPEN | No |
| D27-11 URI/network boundary | Approved URI and acquisition policy | OPEN | No |
| D27-12 canonical path | Supported platform and filesystem threat model | OPEN | Syntax may be drafted; normative runtime guarantee requires approval |
| D27-13 enum registry | Registry owner and unknown-code policy | OPEN | No |
| D27-14 quotas | Threat model and operational resource budget | OPEN | Candidate values may be documented; normative limits require approval |

### 37.4 Dependency graph and cycle audit

Recommended acyclic decision order:

1. **Authority foundation:** accountable decision holder, technical owner, independent reviewer (appointment and acceptance separately evidenced).
2. **Record semantics:** D27-01 through D27-05 (state domains, adverse-event model, class closure, IDs, presence semantics).
3. **Temporal and event model:** D27-06 and D27-07 (trusted time and append-only ordering/CAS).
4. **Integrity and policy:** D27-08 through D27-11 (typed digests, aggregation, seals/revocation, URI/acquisition boundary).
5. **Operational constraints:** D27-12 through D27-14 (path, enum registry, quotas).
6. **Normative schema draft:** field dictionary, object envelopes, local refs, version identity, parser constraints, and schema/semantic split.
7. **Conformance package:** positive/negative fixtures and expected diagnostics, followed by separately authorized test execution.
8. **Technical approval and independent review:** both tied to the exact frozen schema/document digest; reviewer independent of authors and decision holders as policy requires.
9. **Separate implementation authorization:** exact paths/actions, dependencies, tests, time window, prohibitions and revocation.

No circular dependency is required if decisions are staged in this order. Potential circularity must be avoided by fixing immutable identifiers and digest-domain definitions before event references and seal envelopes are frozen. Schema version identity must not depend on a digest that itself includes the schema version's final digest; use a stable schema identifier/version plus separately computed artifact digest.

### 37.5 Work that can safely proceed now

Allowed as non-normative documentation work:
- maintain a draft schema outline and unresolved-decision annotations;
- prepare a blank decision packet template and traceability matrix;
- design a future conformance-test inventory without executing it;
- document candidate JSON Schema vocabulary and parser requirements as proposals;
- refine technical questions and acceptance criteria without closing findings.

Not ready / not authorized:
- publish or label a normative/approved schema;
- mark any D27 finding closed or accepted;
- generate REAL approval evidence or represent synthetic examples as real;
- create fixtures presented as authoritative evidence;
- execute schema validation, tests or live-gate checks;
- install/download dependencies or create lockfiles;
- implement collector, seal, validator or runtime behavior;
- change F17, enable execution, merge PR or grant implementation authority.

### 37.6 Minimum evidence packet to exit readiness hold

For each A-class decision: identifiable person; documented authority/delegation; exact issue and exact frozen revision; explicit APPROVE/REJECT/DEFER; rationale and conditions; effective time; attributable signature/source; expiry/revocation terms. For T-class ownership: named technical owner acceptance and exact scope. For R-class: real independent reviewer appointment, acceptance, qualifications, conflict disclosure and independence statement. For final approval/review: reports must cite the same frozen schema/document digest. Implementation authorization remains a separate subsequent packet.

### 37.7 Audit conclusion

The current work is **design-preparation complete enough to assemble a decision packet, but not schema-approval ready**. The critical blockers are governance evidence and unresolved policy semantics, not a lack of additional prose. The next productive step is to assemble the attributable decision packet and obtain actual decisions; continuing to expand speculative schema details would not close the blockers.

No formal schema, fixtures, code or tests were created/run. No dependencies were installed, no evidence acquired or signed, and no approval/review/implementation state changed.


## 38. Round-thirty formal decision evidence package templates — 2026-12-13

> FILLABLE TEMPLATES — NOT COMPLETED RECORDS, NOT APPROVALS, NOT APPOINTMENTS

These templates are designed for completion by the actual accountable people. Blank fields are intentionally blank. A template, example, repository comment or account handle does not prove identity, authority, acceptance, signature or approval. Store sensitive identity evidence in an approved restricted system; do not commit identity documents, personal contact details, private signatures, credentials or confidential HR material to this public/repository workflow. Commit only a redacted reference and verification outcome where policy permits.

### 38.1 Decision-holder identity and authority attestation

- Record ID: `[to be assigned]`
- Person's legal/organizational identity: `[completed by authorized verifier; do not put sensitive ID data in this repository]`
- Organization / role: `[blank]`
- Authority basis: `[delegation, charter, policy or appointment reference]`
- Scope of authority: `[which decisions and repositories/documents are covered]`
- Validity period / expiry: `[blank]`
- Conflict or limitation: `[blank]`
- Identity verification method and verifier: `[restricted evidence reference]`
- Evidence reference and digest: `[redacted reference + SHA-256 of approved evidence artifact]`
- Attestation: `I confirm that the person identified in the restricted evidence is the person authorized for the scope stated above.`
- Verifier identity / role / signature or attributable approval: `[blank]`
- Verified at (explicit offset): `[blank]`
- Status: `NOT SUBMITTED / PENDING / VERIFIED / REJECTED / EXPIRED / REVOKED`

Acceptance: authority is explicit, in-scope, current, attributable and independently verifiable; account name alone is insufficient.

### 38.2 Technical owner appointment and acceptance

- Appointment record ID: `[blank]`
- Appointing authority and authority-evidence reference: `[blank]`
- Technical owner identity and organizational role: `[blank]`
- Assigned scope: `[exact documents / schema domains / deliverables]`
- Exclusions: `[approval authority, independent review of own work, implementation unless separately authorized]`
- Start/end/effective time: `[blank]`
- Owner acceptance: `ACCEPT / DECLINE / ACCEPT WITH CONDITIONS`
- Conditions / capacity / conflict disclosure: `[blank]`
- Owner attributable signature/approval source: `[blank]`
- Accepted at: `[blank]`

Acceptance: appointment and acceptance are separate, attributable records; neither implies technical approval or implementation permission.

### 38.3 D27-01..D27-14 accountable decision sheet

Complete one row per finding. Do not batch-approve unspecified items.

| Field | Required entry |
|---|---|
| Finding ID | `D27-xx` |
| Decision holder | Identity + authority record reference |
| Exact proposal | Exact worksheet §36 disposition and any revision |
| Frozen revision | Worksheet/addendum commit and blob SHA(s) |
| Disposition | `APPROVE / REJECT / DEFER` |
| Rationale | Reasoned basis, including risk accepted/rejected |
| Conditions | Testable conditions, exclusions and dependencies |
| Effective / expiry | Explicit-offset timestamp and expiry or `NO EXPIRY` rationale |
| Revocation/supersession | Trigger and authoritative source |
| Attribution | Signature or verifiable decision-system record reference |
| Verification | Verifier, method, time and evidence digest |

Finding-specific decision IDs: D27-01 through D27-14. Each requires an explicit disposition; silence, generic “LGTM”, emoji reaction, automated account activity or a comment without authority evidence is not approval.

### 38.4 Independent reviewer appointment, acceptance and conflict declaration

- Reviewer identity and qualification evidence reference: `[blank]`
- Appointing authority and authority reference: `[blank]`
- Independence basis: `[not author, not implementer, no conflicting decision interest]`
- Conflict disclosure: `[blank; include actual/potential/perceived conflicts and mitigation]`
- Review scope and exclusions: `[exact frozen artifacts and criteria]`
- Appointment effective/expiry: `[blank]`
- Reviewer acceptance: `ACCEPT / DECLINE / ACCEPT WITH CONDITIONS`
- Reviewer signature / attributable record: `[blank]`
- Qualification/independence verification by: `[blank]`

Acceptance: reviewer is a real qualified person, separately appointed and accepting. The assistant, document author, implementer or a self-declared role cannot satisfy independent review.

### 38.5 Formal technical approval record

- Approval record ID: `[blank]`
- Approving authority + verified authority reference: `[blank]`
- Exact artifact name, version, commit and blob digest: `[blank]`
- Scope of approval: `[exact schema/spec and included/excluded paths]`
- Decision: `APPROVE / REJECT / DEFER`
- Preconditions / exceptions: `[blank]`
- Evidence reviewed: `[decision records, technical review, conformance plan and exact digests]`
- Effective time / expiry / revocation: `[blank]`
- Approver signature / attributable decision record: `[blank]`
- Verification record: `[blank]`

Approval applies only to the exact frozen revision. Any content change requires impact analysis and, if material, renewed approval and review.

### 38.6 Revision and digest manifest

| Artifact | Path | Version/commit | Blob SHA-1 (Git identity only) | Evidence SHA-256 (if independently computed) |
|---|---|---|---|---|
| Worksheet | `[path]` | `[commit]` | `[sha]` | `[sha256 or NOT COMPUTED]` |
| Decision addendum | `[path]` | `[commit]` | `[sha]` | `[sha256 or NOT COMPUTED]` |
| Schema proposal (future) | `[path]` | `[commit]` | `[sha]` | `[sha256 or NOT COMPUTED]` |
| Conformance plan (future) | `[path]` | `[commit]` | `[sha]` | `[sha256 or NOT COMPUTED]` |

Git blob SHA-1 is a repository object identifier, not a cryptographic evidence digest or signer identity. Do not label it SHA-256.

### 38.7 Implementation authorization request template (separate gate)

- Authorization ID / authority holder: `[blank]`
- Implementer identity and acceptance: `[blank]`
- Exact approved design/spec revision: `[commit + digest]`
- Allowed paths and permitted operations: `[enumerate exact files/actions]`
- Prohibited paths/actions: `[explicit list]`
- Dependencies: `[exact versions, full transitive hashes, provenance/license review and installation scope]`
- Test commands and permitted environments: `[exact]`
- Network/data/credential boundaries: `[exact]`
- Start/end time, budget and expiry: `[exact]`
- Rollback/stop and revocation mechanism: `[exact]`
- Approver signature / attributable authorization evidence: `[blank]`
- Acceptance by implementer: `[blank]`

No implementation may start until this request is separately approved and verified. Technical approval of a document is not implementation authorization.

### 38.8 Evidence handling and status vocabulary

Allowed status values: `NOT SUBMITTED`, `PENDING VERIFICATION`, `VERIFIED`, `REJECTED`, `EXPIRED`, `REVOKED`, `SUPERSEDED`. Status changes require attributable events and evidence references. Never silently replace an earlier decision; append a superseding/revocation record and preserve history. Use `NOT EVIDENCED` when the reviewer has not been provided sufficient evidence; do not infer `REJECTED` from absence.

### 38.9 Current workstream status

All templates above are blank and unexecuted. No person is appointed or accepted by inclusion in this document. No identity or authority is verified. No D27 decision is approved. No independent reviewer is appointed, no independent review is performed, and no implementation permission is granted. The package is a preparation aid only.


## 39. Round-thirty-one decision evidence package completeness audit — 2026-12-13

> DOCUMENTATION AUDIT ONLY — NO EVIDENCE WAS SUBMITTED OR VERIFIED

### 39.1 Scope and method

Reviewed the seven blank template groups in §38 for field completeness, one-decision-per-finding traceability, role separation, exact-revision binding, evidence integrity/custody, lifecycle/revocation and fail-closed acceptance. This is a desk review of the text only. No external identity system, signature, authority record, reviewer, or evidence source was contacted. No template was completed on behalf of any person.

### 39.2 Findings

| Audit ID | Area | Finding | Severity | Required correction before operational use |
|---|---|---|---|---|
| EPA-01 | D27 decision sheet | §38.3 describes D27-01..14 but supplies one generic row, not fourteen individually instantiated records. | HIGH | Provide fourteen separately addressable forms; each must quote its exact issue statement, proposal reference, authority class and prerequisite dependencies. |
| EPA-02 | Decision authority | Authority evidence is referenced but lacks a structured scope-to-decision mapping and explicit issuer verification / delegation chain. | HIGH | Record authority issuer, instrument, delegator's own authority, permitted decision classes, exclusions, validity and verification result. |
| EPA-03 | Technical owner | Qualifications, deliverable acceptance criteria, decision rights and explicit conflict declaration are under-specified. | MEDIUM | Add competence basis, exact deliverables, escalation boundary, conflict declaration and acceptance/rejection rationale. |
| EPA-04 | Independent reviewer | Independence test does not explicitly enumerate prohibited relationships to each author, decision holder, implementer, sponsor and material beneficiary. | HIGH | Add named-role/relationship matrix, financial/organizational/personal conflict disclosures, mitigation and appointing authority's determination. Reviewer must not be an author or bjw; no self-review. |
| EPA-05 | Technical approval | No explicit approval scope matrix for each artifact/requirement, no conditions closure owner, and no approval supersedes/revokes reference. | HIGH | Bind each approval to exact artifact digests and included/excluded clauses; list open conditions, closure evidence, approver and revocation/supersession record IDs. |
| EPA-06 | Evidence manifest | §38.6 is a revision manifest, not a complete evidence-object manifest. It omits evidence issuer/source, collection method, byte length, media type, hash algorithm, collector, custody transfers, access controls and retention. | HIGH | Add per-object provenance and chain-of-custody fields; keep restricted originals outside public repository and reference them through controlled identifiers. |
| EPA-07 | Signature / attribution | “Signature or attributable source” is not operationally defined; no signature method, verification method, key/certificate status or trusted timestamp requirements. | HIGH | Specify an organization-approved attribution method, signer identity binding, signature verification record, key validity/revocation checks and trusted time policy before relying on electronic signatures. Do not invent a signature standard. |
| EPA-08 | Implementation grant | Template does not force a single explicit authorization state, nor a positive list of exact commands and stop conditions. | HIGH | Add NOT REQUESTED / PENDING / GRANTED / DENIED / EXPIRED / REVOKED; require exact executable commands, paths, data classes, network hosts, dependencies, operator, approver and hard stop conditions. A blank or ambiguous grant means NOT GRANTED. |
| EPA-09 | Revision binding | Worksheet/addendum SHA references are requested, but a decision packet may not bind all referenced attachments and transitive supporting evidence to one immutable package manifest. | HIGH | Create a package manifest with stable IDs, digest algorithm, exact byte digests, parent/related evidence links and package-level digest; any change creates a new package revision. |
| EPA-10 | Lifecycle | Status vocabulary exists but no mandatory append-only event structure for submitted, verified, rejected, expired, revoked and superseded transitions. | MEDIUM | Record actor, authority, event type, effective/observed timestamps, prior-event reference, evidence digest and reason for each transition. Preserve history. |
| EPA-11 | Privacy / custody | Repository-safe redaction guidance is present but no data classification, minimum-necessary review, retention owner, access log or breach response field. | MEDIUM | Define approved storage location, classification, authorized access, retention/deletion authority, redaction reviewer and incident escalation. |
| EPA-12 | Acceptance gate | No consolidated gate checklist requires all mandatory records to agree on the same frozen target revision before readiness changes. | HIGH | Add a machine/human-readable gate matrix: authority verified; T-owner accepted; all applicable D27 decisions resolved; R appointed/accepted; independent report completed; technical approval; implementation grant separately approved. |

### 39.3 Per-finding coverage audit

The current template's generic D27 row can capture a finding ID but does not itself guarantee fourteen separate completed records or preserve the exact D27 text and dependency links. Therefore coverage is STRUCTURALLY INCOMPLETE. D27-01..D27-14 remain OPEN / PROPOSED; none is approved, rejected, deferred or closed by this audit.

### 39.4 Role-separation audit

The conceptual separation among accountable decision holder (A), technical owner (T), implementation/operator authority (I) and independent reviewer (R) is present. Operational enforcement is incomplete because the template does not yet require a per-person conflict matrix or explicit non-overlap attestations. No role appointment or acceptance is evidenced.

### 39.5 Readiness determination

- Template usability for preliminary internal discussion: CONDITIONALLY SUITABLE.
- Ready to collect binding approvals without further template refinement: NO — NOT READY.
- Evidence package complete: NO — NOT SUBMITTED.
- Identity/authority verification: NOT EVIDENCED.
- Technical owner appointment/acceptance: NOT EVIDENCED.
- Independent reviewer appointment/acceptance: NOT EVIDENCED.
- Independent review: NOT PERFORMED.
- Formal technical approval: OPEN / PENDING EVIDENCE.
- Implementation authorization: NOT GRANTED.

### 39.6 Required next revision

Before asking people to sign, prepare a revised template annex that instantiates fourteen distinct D27 decision forms, adds evidence-object custody/provenance fields, defines attribution verification as an organization-approved process, strengthens conflict/role-separation attestations, and adds a consolidated fail-closed gate matrix. This is still documentation preparation; it does not authorize collecting sensitive data, contacting people, obtaining signatures, changing F17 or implementing code.


## 40. Round-thirty-two operational decision packet annex and fail-closed gate matrix — 2026-12-13

> TEMPLATE ANNEX — NOT EVIDENCE, NOT AN APPOINTMENT, NOT AN APPROVAL, NOT AN IMPLEMENTATION GRANT

### 40.1 Fourteen individually instantiated D27 decision forms

Each form below is independent. Complete one record per finding; do not infer a decision from another row or batch response. The question and acceptance criterion are derived from the current proposed defect register and disposition matrix. They remain recommendations until an attributable authority decides.

### D27-01 — Disjoint state domains

- Severity: BLOCKER
- Required decision class: A + T
- Exact decision question: Define check_result, outcome.state, bundle_state and current_assessment as distinct domains; name authoritative producers and versioned derivation/aggregation rules.
- Proposed acceptance criterion (not approved): No overlapping semantics; one producer and derivation rule per domain.
- Decision holder identity / authority record: [NOT PROVIDED]
- Decision disposition: [PENDING — APPROVE / REJECT / DEFER]
- Rationale and risk acceptance: [NOT PROVIDED]
- Conditions / dependencies / exclusions: [NOT PROVIDED]
- Frozen worksheet §35/§36 and addendum revision: [commit + blob SHA required]
- Effective time / expiry / revocation: [NOT PROVIDED]
- Attributable signature / decision-system evidence reference: [NOT PROVIDED]
- Evidence verifier / method / timestamp / digest: [NOT PROVIDED]

### D27-02 — Historical PASS versus later adverse evidence

- Severity: BLOCKER
- Required decision class: A
- Exact decision question: Define immutable historical reports, effective/observed time, retroactivity, revocation and current-assessment precedence.
- Proposed acceptance criterion (not approved): Old report bytes remain unchanged; current assessment cites applicable policy and time basis.
- Decision holder identity / authority record: [NOT PROVIDED]
- Decision disposition: [PENDING — APPROVE / REJECT / DEFER]
- Rationale and risk acceptance: [NOT PROVIDED]
- Conditions / dependencies / exclusions: [NOT PROVIDED]
- Frozen worksheet §35/§36 and addendum revision: [commit + blob SHA required]
- Effective time / expiry / revocation: [NOT PROVIDED]
- Attributable signature / decision-system evidence reference: [NOT PROVIDED]
- Evidence verifier / method / timestamp / digest: [NOT PROVIDED]

### D27-03 — REAL/SYNTHETIC transitive evidence-class closure

- Severity: BLOCKER
- Required decision class: A
- Exact decision question: Define traversal scope across every object, event, report, manifest, source and derived_from reference; decide any exception model explicitly.
- Proposed acceptance criterion (not approved): No unknown or cross-class lineage can yield REAL; all generated examples remain SYNTHETIC.
- Decision holder identity / authority record: [NOT PROVIDED]
- Decision disposition: [PENDING — APPROVE / REJECT / DEFER]
- Rationale and risk acceptance: [NOT PROVIDED]
- Conditions / dependencies / exclusions: [NOT PROVIDED]
- Frozen worksheet §35/§36 and addendum revision: [commit + blob SHA required]
- Effective time / expiry / revocation: [NOT PROVIDED]
- Attributable signature / decision-system evidence reference: [NOT PROVIDED]
- Evidence verifier / method / timestamp / digest: [NOT PROVIDED]

### D27-04 — Identifier namespace and uniqueness scope

- Severity: BLOCKER
- Required decision class: A + T
- Exact decision question: Define issuer authority, record-kind namespace, per-bundle/global scope and collision behavior for each ID family.
- Proposed acceptance criterion (not approved): Deterministic duplicate detection across arrays and referenced records.
- Decision holder identity / authority record: [NOT PROVIDED]
- Decision disposition: [PENDING — APPROVE / REJECT / DEFER]
- Rationale and risk acceptance: [NOT PROVIDED]
- Conditions / dependencies / exclusions: [NOT PROVIDED]
- Frozen worksheet §35/§36 and addendum revision: [commit + blob SHA required]
- Effective time / expiry / revocation: [NOT PROVIDED]
- Attributable signature / decision-system evidence reference: [NOT PROVIDED]
- Evidence verifier / method / timestamp / digest: [NOT PROVIDED]

### D27-05 — Missing/null/empty/unknown distinctions

- Severity: HIGH
- Required decision class: A + T
- Exact decision question: Approve required-field, nullability, empty-collection, explicit-unknown and NOT_RUN semantics.
- Proposed acceptance criterion (not approved): Each case has a distinct deterministic result.
- Decision holder identity / authority record: [NOT PROVIDED]
- Decision disposition: [PENDING — APPROVE / REJECT / DEFER]
- Rationale and risk acceptance: [NOT PROVIDED]
- Conditions / dependencies / exclusions: [NOT PROVIDED]
- Frozen worksheet §35/§36 and addendum revision: [commit + blob SHA required]
- Effective time / expiry / revocation: [NOT PROVIDED]
- Attributable signature / decision-system evidence reference: [NOT PROVIDED]
- Evidence verifier / method / timestamp / digest: [NOT PROVIDED]

### D27-06 — Timestamp and trusted-time semantics

- Severity: HIGH
- Required decision class: A + T
- Exact decision question: Approve occurred_at, observed_at, effective_at, evaluated_at and signed_at semantics; offset, skew, trusted clock and expiry rules.
- Proposed acceptance criterion (not approved): Pinned time policy; no self-asserted timestamp treated as trusted time.
- Decision holder identity / authority record: [NOT PROVIDED]
- Decision disposition: [PENDING — APPROVE / REJECT / DEFER]
- Rationale and risk acceptance: [NOT PROVIDED]
- Conditions / dependencies / exclusions: [NOT PROVIDED]
- Frozen worksheet §35/§36 and addendum revision: [commit + blob SHA required]
- Effective time / expiry / revocation: [NOT PROVIDED]
- Attributable signature / decision-system evidence reference: [NOT PROVIDED]
- Evidence verifier / method / timestamp / digest: [NOT PROVIDED]

### D27-07 — Event genesis, predecessor and concurrency/CAS

- Severity: HIGH
- Required decision class: A + T
- Exact decision question: Choose authoritative log model, genesis rule, sequence/predecessor, concurrent append, fork/gap/replay/rollback and recovery behavior.
- Proposed acceptance criterion (not approved): Single valid history; forks, gaps and rollback detectable and rejected.
- Decision holder identity / authority record: [NOT PROVIDED]
- Decision disposition: [PENDING — APPROVE / REJECT / DEFER]
- Rationale and risk acceptance: [NOT PROVIDED]
- Conditions / dependencies / exclusions: [NOT PROVIDED]
- Frozen worksheet §35/§36 and addendum revision: [commit + blob SHA required]
- Effective time / expiry / revocation: [NOT PROVIDED]
- Attributable signature / decision-system evidence reference: [NOT PROVIDED]
- Evidence verifier / method / timestamp / digest: [NOT PROVIDED]

### D27-08 — Typed digest references and canonicalization

- Severity: HIGH
- Required decision class: A + T
- Exact decision question: Approve digest algorithm, byte domain, subject identity, canonicalization profile and schema/policy reference semantics.
- Proposed acceptance criterion (not approved): Every digest identifies algorithm, exact bytes/domain and immutable typed subject.
- Decision holder identity / authority record: [NOT PROVIDED]
- Decision disposition: [PENDING — APPROVE / REJECT / DEFER]
- Rationale and risk acceptance: [NOT PROVIDED]
- Conditions / dependencies / exclusions: [NOT PROVIDED]
- Frozen worksheet §35/§36 and addendum revision: [commit + blob SHA required]
- Effective time / expiry / revocation: [NOT PROVIDED]
- Attributable signature / decision-system evidence reference: [NOT PROVIDED]
- Evidence verifier / method / timestamp / digest: [NOT PROVIDED]

### D27-09 — Mandatory-check aggregation and NOT_APPLICABLE

- Severity: HIGH
- Required decision class: A + T
- Exact decision question: Approve applicability reasons, mandatory flags and complete truth table for PASS/FAIL/INCOMPLETE/NOT_RUN/warnings.
- Proposed acceptance criterion (not approved): No mandatory unresolved or NOT_RUN check can produce PASS.
- Decision holder identity / authority record: [NOT PROVIDED]
- Decision disposition: [PENDING — APPROVE / REJECT / DEFER]
- Rationale and risk acceptance: [NOT PROVIDED]
- Conditions / dependencies / exclusions: [NOT PROVIDED]
- Frozen worksheet §35/§36 and addendum revision: [commit + blob SHA required]
- Effective time / expiry / revocation: [NOT PROVIDED]
- Attributable signature / decision-system evidence reference: [NOT PROVIDED]
- Evidence verifier / method / timestamp / digest: [NOT PROVIDED]

### D27-10 — Seal subject versus later revocation

- Severity: HIGH
- Required decision class: A
- Exact decision question: Approve immutable seal subject, signature/trust roots/key custody, revocation issuer and current-trust evaluation separation.
- Proposed acceptance criterion (not approved): Seal always binds exact bytes; later revocation is appended, never rewrites seal.
- Decision holder identity / authority record: [NOT PROVIDED]
- Decision disposition: [PENDING — APPROVE / REJECT / DEFER]
- Rationale and risk acceptance: [NOT PROVIDED]
- Conditions / dependencies / exclusions: [NOT PROVIDED]
- Frozen worksheet §35/§36 and addendum revision: [commit + blob SHA required]
- Effective time / expiry / revocation: [NOT PROVIDED]
- Attributable signature / decision-system evidence reference: [NOT PROVIDED]
- Evidence verifier / method / timestamp / digest: [NOT PROVIDED]

### D27-11 — URI syntax versus network acquisition

- Severity: HIGH
- Required decision class: A + T
- Exact decision question: Approve allowed URI schemes and separate acquisition policy, allowlist, redirect/DNS/TLS controls and independent authorization boundary.
- Proposed acceptance criterion (not approved): Validation causes zero dereferencing; acquisition requires separate grant.
- Decision holder identity / authority record: [NOT PROVIDED]
- Decision disposition: [PENDING — APPROVE / REJECT / DEFER]
- Rationale and risk acceptance: [NOT PROVIDED]
- Conditions / dependencies / exclusions: [NOT PROVIDED]
- Frozen worksheet §35/§36 and addendum revision: [commit + blob SHA required]
- Effective time / expiry / revocation: [NOT PROVIDED]
- Attributable signature / decision-system evidence reference: [NOT PROVIDED]
- Evidence verifier / method / timestamp / digest: [NOT PROVIDED]

### D27-12 — Canonical paths and filesystem escape

- Severity: MEDIUM
- Required decision class: A + T
- Exact decision question: Approve platform/filesystem threat model, relative path grammar, normalization/case collision and no-follow/root containment requirements.
- Proposed acceptance criterion (not approved): Adversarial traversal, alias, Unicode and link escape corpus rejected.
- Decision holder identity / authority record: [NOT PROVIDED]
- Decision disposition: [PENDING — APPROVE / REJECT / DEFER]
- Rationale and risk acceptance: [NOT PROVIDED]
- Conditions / dependencies / exclusions: [NOT PROVIDED]
- Frozen worksheet §35/§36 and addendum revision: [commit + blob SHA required]
- Effective time / expiry / revocation: [NOT PROVIDED]
- Attributable signature / decision-system evidence reference: [NOT PROVIDED]
- Evidence verifier / method / timestamp / digest: [NOT PROVIDED]

### D27-13 — Versioned enum registries and unknown values

- Severity: MEDIUM
- Required decision class: A + T
- Exact decision question: Approve registry owner, versioning/compatibility and unknown mandatory/descriptive value policy.
- Proposed acceptance criterion (not approved): Unknown mandatory semantics fail closed and cannot grant PASS.
- Decision holder identity / authority record: [NOT PROVIDED]
- Decision disposition: [PENDING — APPROVE / REJECT / DEFER]
- Rationale and risk acceptance: [NOT PROVIDED]
- Conditions / dependencies / exclusions: [NOT PROVIDED]
- Frozen worksheet §35/§36 and addendum revision: [commit + blob SHA required]
- Effective time / expiry / revocation: [NOT PROVIDED]
- Attributable signature / decision-system evidence reference: [NOT PROVIDED]
- Evidence verifier / method / timestamp / digest: [NOT PROVIDED]

### D27-14 — Parser and resource quotas

- Severity: MEDIUM
- Required decision class: A + T
- Exact decision question: Approve byte/depth/count/aggregate limits, resource budget, platform envelope and boundary behavior.
- Proposed acceptance criterion (not approved): Oversize input rejected before expensive processing; limits versioned.
- Decision holder identity / authority record: [NOT PROVIDED]
- Decision disposition: [PENDING — APPROVE / REJECT / DEFER]
- Rationale and risk acceptance: [NOT PROVIDED]
- Conditions / dependencies / exclusions: [NOT PROVIDED]
- Frozen worksheet §35/§36 and addendum revision: [commit + blob SHA required]
- Effective time / expiry / revocation: [NOT PROVIDED]
- Attributable signature / decision-system evidence reference: [NOT PROVIDED]
- Evidence verifier / method / timestamp / digest: [NOT PROVIDED]

### 40.2 Authority and delegation chain record

- Decision-maker identity: [NOT PROVIDED — verify through an approved restricted process]
- Employer / organization / legal entity: [NOT PROVIDED]
- Role and appointment instrument: [NOT PROVIDED]
- Authority issuer and issuer identity: [NOT PROVIDED]
- Delegation chain: [each delegator, instrument, scope and validity; attach controlled references]
- Evidence that each delegator may sub-delegate: [NOT PROVIDED]
- Permitted decision classes and exact findings: [NOT PROVIDED]
- Explicit exclusions / reserved decisions: [NOT PROVIDED]
- Effective time, expiry, suspension and revocation mechanism: [NOT PROVIDED]
- Verification outcome, verifier, method and time: [NOT VERIFIED]
- Restricted source evidence ID and digest: [NOT PROVIDED]
- Public/repository-safe redacted reference: [NOT PROVIDED]

Acceptance: verify the entire chain from an authoritative issuer to the named decision-maker, including scope and validity at decision time. A username, commit author, email address or self-attestation alone is insufficient.

### 40.3 Technical owner capability, scope and acceptance record

- Person / organizational identity reference: [NOT PROVIDED]
- Appointment authority and instrument: [NOT PROVIDED]
- Relevant competence / qualification evidence: [NOT PROVIDED]
- Exact deliverables and artifacts owned: [NOT PROVIDED]
- Acceptance criteria and escalation path: [NOT PROVIDED]
- Permitted technical decisions: [NOT PROVIDED]
- Explicitly excluded policy approval, independent review and implementation authority: [EXCLUDED unless separately granted]
- Conflict / competing interest disclosure: [NOT PROVIDED]
- Acceptance: [PENDING — ACCEPT / DECLINE / ACCEPT WITH CONDITIONS]
- Conditions, signature/attributable record and effective time: [NOT PROVIDED]

### 40.4 Independent reviewer relationship and conflict matrix

For each named person/organization below, record the relationship and disclose actual, potential and perceived conflicts. Use controlled references for sensitive information.

| Relationship category | Person / organization | Relationship / interest | Conflict assessment | Mitigation / disqualification |
|---|---|---|---|---|
| Document author(s) | [NOT PROVIDED] | [NOT PROVIDED] | [PENDING] | [PENDING] |
| Decision holder(s) | [NOT PROVIDED] | [NOT PROVIDED] | [PENDING] | [PENDING] |
| Technical owner(s) | [NOT PROVIDED] | [NOT PROVIDED] | [PENDING] | [PENDING] |
| Implementer(s) / operator(s) | [NOT PROVIDED] | [NOT PROVIDED] | [PENDING] | [PENDING] |
| Sponsor / funding party | [NOT PROVIDED] | [NOT PROVIDED] | [PENDING] | [PENDING] |
| Material beneficiary / vendor | [NOT PROVIDED] | [NOT PROVIDED] | [PENDING] | [PENDING] |
| Personal, financial, employment or reporting relationship | [NOT PROVIDED] | [NOT PROVIDED] | [PENDING] | [PENDING] |

Reviewer qualifications: [NOT PROVIDED]. Appointment authority and basis: [NOT PROVIDED]. Scope and frozen revision: [NOT PROVIDED]. Reviewer acceptance: [PENDING]. Reviewer must not be an author, implementer or bjw, and must not review their own work. Appointing authority must document the conflict determination and any mitigation. No reviewer is appointed by this template.

### 40.5 Evidence-object provenance and chain-of-custody record

Create one record per evidence object. Keep sensitive originals in an approved restricted evidence store; do not commit them to this repository.

- Evidence object ID / package revision: [NOT PROVIDED]
- Evidence class: [PENDING — REAL / SYNTHETIC; never upgrade synthetic material to REAL]
- Issuer / source identity and authority reference: [NOT PROVIDED]
- Source system / original location reference: [NOT PROVIDED]
- Acquisition method / collector identity / tool version: [NOT PROVIDED]
- Collected at (observed time, offset): [NOT PROVIDED]
- Issued/effective/signed times, if applicable: [NOT PROVIDED]
- Original byte length and media type: [NOT PROVIDED]
- Digest algorithm, exact-byte digest and computation tool/version: [NOT PROVIDED]
- Signature/attribution verification reference and outcome: [NOT PROVIDED]
- Custody events: [actor, action, time, prior holder, new holder, integrity check, event reference]
- Storage classification, access policy and access-log reference: [NOT PROVIDED]
- Redaction performed, reason, reviewer and redacted-copy digest: [NOT PROVIDED]
- Retention owner, period, legal hold and authorized deletion process: [NOT PROVIDED]
- Incident / suspected tampering escalation reference: [NOT PROVIDED]

A digest proves byte identity only relative to the bytes hashed; it does not prove issuer identity, truth, authority, signature validity, provenance or legal admissibility.

### 40.6 Attribution and signature verification protocol record

Do not invent or select a signature standard in this template. The organization must identify its approved decision/records system and signature policy.

- Approved policy / system / procedure: [NOT PROVIDED]
- Signer identity binding and identity verifier: [NOT PROVIDED]
- Signer authority verification record: [NOT PROVIDED]
- Signature method and policy version: [NOT PROVIDED]
- Signed payload format and exact digest: [NOT PROVIDED]
- Signature verification tool / version / result: [NOT PROVIDED]
- Certificate/key identity, validity and revocation status, if applicable: [NOT PROVIDED]
- Trusted timestamp source and validation result, if required: [NOT PROVIDED]
- Audit trail / immutable transaction reference: [NOT PROVIDED]
- Verification actor and time: [NOT PROVIDED]

Acceptance: verify attribution, authority, signed content, integrity and applicable validity/revocation status using the organization's approved process. A typed name, pasted signature image, GitHub username or unverified comment is not sufficient by itself.

### 40.7 Immutable package manifest and revision rule

- Package ID / version: [NOT PROVIDED]
- Parent package revision: [NOT PROVIDED]
- Created by / prepared at: [NOT PROVIDED]
- Target repository / PR / branch: [NOT PROVIDED]
- Target decision scope: [NOT PROVIDED]
- Manifest algorithm and canonicalization profile: [NOT PROVIDED — must be approved]
- Entries: stable evidence ID, exact path/reference, media type, byte length, digest algorithm, digest, evidence class, issuer, parent/related IDs.
- Package digest and independent verification record: [NOT COMPUTED]
- Restricted-original store reference and access policy: [NOT PROVIDED]

Any change to a member, metadata, redaction or relationship creates a new package version and digest; never overwrite a signed package in place. Git blob SHA-1 is only a Git object identifier and must not be represented as an evidence SHA-256.

### 40.8 Implementation authorization state and command-level scope

Authorization state must be exactly one of: `NOT REQUESTED`, `PENDING`, `GRANTED`, `DENIED`, `EXPIRED`, `REVOKED`. Current state for this workstream: `NOT GRANTED`.

A GRANTED record is invalid unless it contains all fields below and an attributable approval by the authorized grantor:
- Grantor identity and verified authority: [NOT PROVIDED]
- Implementer/operator identity and acceptance: [NOT PROVIDED]
- Exact approved design revision and digest: [NOT PROVIDED]
- Allowed repository paths and exact operations: [NOT PROVIDED]
- Exact commands / invocation arguments / environment: [NOT PROVIDED]
- Explicit prohibited paths and operations: [NOT PROVIDED]
- Dependencies, exact versions, transitive hashes, licenses and provenance: [NOT PROVIDED]
- Network hosts, protocols, data classes and credentials permitted: [NOT PROVIDED]
- Test scope, fixtures, environments and prohibited production actions: [NOT PROVIDED]
- Start/end time, execution budget and expiry: [NOT PROVIDED]
- Stop conditions, rollback and revocation mechanism: [NOT PROVIDED]
- Approver signature / attributable authorization evidence: [NOT PROVIDED]

Blank, ambiguous, expired or unverifiable authorization means NOT GRANTED. This annex does not change the previously enumerated candidate implementation paths or authorize dependencies, tests, network access or code changes.

### 40.9 Consolidated fail-closed acceptance gate

| Gate | Required evidence | Pass condition | Current status |
|---|---|---|---|
| G1 Decision-holder identity/authority | Verified identity and complete delegation chain | In-scope authority valid at decision time | NOT EVIDENCED |
| G2 Technical owner | Appointment, competence, acceptance, conflict declaration | Exact scope accepted | NOT EVIDENCED |
| G3 D27 decisions | Fourteen individual records | Each applicable finding has attributable APPROVE/REJECT/DEFER and resolved dependencies | OPEN / PROPOSED |
| G4 Frozen package | Complete manifest and exact digest | All decisions and attachments bind same immutable revision | NOT SUBMITTED |
| G5 Independent reviewer | Appointment, acceptance, qualifications, conflict matrix | Qualified and independent person accepted | NOT APPOINTED |
| G6 Independent review | Report and findings bound to exact digest | Review completed; findings dispositioned by proper authority | NOT PERFORMED |
| G7 Formal technical approval | Authority, exact revision, scope, conditions, signature verification | Explicit approval of same frozen artifact digest | OPEN / PENDING EVIDENCE |
| G8 Implementation grant | Separate grant with paths, commands, operator, environment, time and revocation | Explicit verified GRANTED state | NOT GRANTED |
| G9 F17 / operational controls | Authorized status-change record, if any | Change only through authorized process | UNCHANGED; no change authorized |

No downstream gate can compensate for a failed or missing upstream gate. A gate is PASS only when evidence is complete, attributable, verified, current and bound to the same package revision. Unknown, missing, conflicting, expired or unverifiable evidence is NOT PASS and blocks progression.

### 40.10 Round-thirty-two conclusion

The annex materially improves form specificity and traceability but remains an unfilled template. It does not collect evidence, verify a person, appoint a role, approve a finding, perform independent review, change F17 or authorize implementation. The current readiness state remains NOT READY for formal schema approval and NOT GRANTED for implementation.


## 41. Round-thirty-three final structural audit and handoff index — 2026-12-13

> DOCUMENTATION-ONLY AUDIT — NOT A FORMAL APPROVAL, INDEPENDENT REVIEW OR IMPLEMENTATION AUTHORIZATION

### 41.1 D27 traceability audit

The fourteen separately addressable forms in §40.1 are present exactly once for D27-01 through D27-14. Their issue titles, severity and authority classes align with the proposed D27 register/disposition matrix in §§35–36 at the category level. Each form includes a decision question, proposed acceptance criterion, decision disposition, rationale, conditions, revision binding, effective/expiry/revocation and attribution fields.

Limit: the forms restate concise decision questions rather than embedding the full source finding text and all dependency edges. Before a decision holder signs, the packet preparer must attach the exact source text and dependency references from the frozen §35/§36 revisions. The forms remain blank; no disposition is recorded. Result: **FORM COUNT PASS; SOURCE-VERBATIM / DEPENDENCY ATTACHMENT REQUIRED**.

### 41.2 A/T/I/R responsibility separation

| Role | Permitted responsibility in this workflow | Must not be inferred from | Required evidence | Current state |
|---|---|---|---|---|
| A — accountable decision holder | Decide policy/semantic questions assigned to A; approve/reject/defer exact findings within verified authority | Repository ownership, username, commit authorship or informal preference | Identity + complete authority/delegation chain + exact decision record | NOT VERIFIED / NO DECISIONS |
| T — technical specification owner | Own technical definition, assess feasibility, accept exact deliverables and identify technical risks | Authorship alone or A's policy approval | Appointment, competence basis, scope, acceptance and conflicts | NOT APPOINTED/ACCEPTED |
| I — implementation/operator authority | Separately authorize and perform explicitly bounded implementation/operations | Technical approval, reviewer report, or a general “continue” request | Separate grant, named operator, exact paths/commands/environment/dependencies/tests/time/stop conditions | NOT GRANTED |
| R — independent reviewer | Independently assess the exact frozen artifact and report findings | Self-review, author role, implementer role or assistant-generated audit | Appointment by authorized person, qualifications, accepted scope, conflict assessment, report bound to same digest | NOT APPOINTED; REVIEW NOT PERFORMED |

Separation rule: A policy decision does not appoint T, I or R; T acceptance does not approve policy; R reports but does not grant implementation authority; I cannot approve its own work as independent review. One person may not occupy incompatible roles for the same decision/review. The reviewer must not be an author or bjw. The assistant is not an eligible independent reviewer. No role status changes in this round.

### 41.3 Nine-gate bypass audit

Reviewed G1–G9 in §40.9 for explicit required evidence and fail-closed semantics. The matrix states missing, unknown, conflicting, expired or unverifiable evidence is NOT PASS and downstream gates cannot compensate for upstream failure. It also separates formal technical approval (G7) from implementation grant (G8), and protects F17 through G9.

Residual control needed before operational use: gate transitions must be recorded in an append-only, attributable event log with exact package digest, prior event reference, actor authority, observed/effective time and reason. The current worksheet defines the required control but does not implement or independently test a gate engine. Result: **DOCUMENTED FAIL-CLOSED INTENT; ENFORCEMENT NOT IMPLEMENTED OR TESTED**.

### 41.4 Evidence package revision, signature and revocation audit

The §40.5–§40.7 fields cover per-object byte digests, source, issuer, custody, redaction, package membership and package-level revisioning. §40.6 defers signature method selection to an organization-approved policy rather than inventing a standard. §40.8 defines explicit grant states and fail-closed defaults. Revocation and supersession are named but require an authoritative event source and verified issuer/authority before they can be relied on.

Residual gaps: no approved signature policy/system has been identified; no trusted timestamp authority or key/certificate policy has been selected; no actual immutable package digest exists; no controlled evidence store or retention owner has been identified. A digest alone does not authenticate a signer or prove truth. Result: **STRUCTURE DOCUMENTED; OPERATIONAL TRUST ROOTS AND EVIDENCE ABSENT**.

### 41.5 Handoff package index and completion order

Recommended delivery order for real accountable participants:

1. **Packet custodian / preparer** — create a new package ID and frozen revision manifest; attach exact §35/§36 source excerpts, the current §40 forms, and the matching addendum/request revisions. Do not place identity documents, private signatures, tokens or restricted originals in the public repository.
2. **Accountable authority (A)** — provide identity and delegation-chain evidence through the organization's approved restricted process; verify scope; complete each applicable D27 form separately as APPROVE, REJECT or DEFER with reasons and conditions.
3. **Technical owner (T)** — obtain a real appointment; provide competence and conflict disclosures; explicitly accept or decline the exact technical deliverables and frozen revision.
4. **Independent appointing authority** — select a qualified person independent of authors, decision holders and implementers; document conflict review and appointment. The reviewer must separately accept the exact frozen revision.
5. **Independent reviewer (R)** — perform the review outside the authorship/implementation chain; issue a report tied to the same package digest; do not self-approve or authorize implementation.
6. **Authorized technical decision holder** — review all applicable D27 dispositions, technical-owner acceptance and independent report; issue formal approval/rejection/deferment tied to the same frozen artifact digest, with conditions and expiry.
7. **Implementation grantor (I authority)** — only after prior gates are satisfied, issue a separate bounded implementation grant. Reissue the request if any path, command, dependency, test, environment or revision changes.
8. **Packet custodian** — verify attribution, signatures, object hashes, package digest, custody and status-event sequence; preserve a redacted repository-safe index and restricted originals in the approved store.

This order is a process recommendation, not an appointment or authorization. Participants must use their organization's actual authority and evidence systems.

### 41.6 Delivery index

| Item | Artifact / evidence | Owner to supply | Repository handling | State |
|---|---|---|---|---|
| P-01 | Frozen decision package manifest and exact document digests | Packet custodian | Redacted index only | NOT CREATED |
| P-02 | Identity and authority/delegation chain | A / issuer | Restricted original; controlled reference in repo | NOT PROVIDED |
| P-03 | Fourteen individual D27 decision records and supporting evidence | A | Redacted records/references only | BLANK TEMPLATES |
| P-04 | Technical owner appointment, qualifications and acceptance | Appointing authority / T | Restricted evidence as needed; redacted reference | NOT PROVIDED |
| P-05 | Independent reviewer appointment, acceptance and conflict determination | Independent appointing authority / R | Redacted reference | NOT PROVIDED |
| P-06 | Independent review report tied to package digest | R | Approved report or controlled reference | NOT PERFORMED |
| P-07 | Formal technical approval bound to same digest | Authorized decision holder | Redacted attributable record/reference | PENDING EVIDENCE |
| P-08 | Separate implementation authorization with exact scope | I authority / operator | Request and attributable grant reference | NOT GRANTED |
| P-09 | Evidence-object manifest, custody and verification records | Packet custodian / verifiers | No restricted originals in public repo | NOT PROVIDED |
| P-10 | Append-only gate/status event history | Authorized records custodian | Repository-safe event references | NOT ESTABLISHED |

### 41.7 Final structural audit outcome

- D27-01..14 separate form count: PASS (14/14 present).
- Exact source-text and dependency attachment: REQUIRED BEFORE SIGNATURE.
- A/T/I/R conceptual role separation: PASS AS DOCUMENTED; real appointments/authority absent.
- Nine-gate fail-closed matrix: PRESENT; enforcement not implemented or tested.
- Package digest / signature / custody structure: PRESENT AS TEMPLATE; no actual trust roots or evidence.
- Handoff sequence and delivery index: PRESENT.
- Formal schema approval readiness: **NOT READY**.
- Independent review: **NOT PERFORMED**.
- Implementation authorization: **NOT GRANTED**.
- F17: **UNCHANGED**.

This audit does not close any D27 finding, change a status register, create evidence, appoint anyone, approve a technical clause or authorize implementation. Any further progress requiring real identity, authority, acceptance, signature or review must be performed by the named real participants through the approved organizational process.


## 42. Round-thirty-four controlled evidence intake and handoff manifest — 2026-12-13

> INTAKE CONTROL TEMPLATE — NO EVIDENCE RECEIVED OR VERIFIED; NOT AN APPROVAL

### 42.1 Frozen public index manifest

| Manifest key | Exact artifact | Revision identifier | Intended use | Intake state |
|---|---|---|---|---|
| IDX-01 | Dependency closure worksheet | cf2a9de8de4c03ee393d0e7977a01e613dd3ad2b | D27 source, decision forms, structural audit and intake controls | DOCUMENTATION REVISION |
| IDX-02 | Dependency decision addendum | 73ffdc9f0c79f49e46d27b78e84ef65b67d2bf0a | Proposed dependency decision only | NOT APPROVED |
| IDX-03 | Validator implementation authorization request | 3f8111d965ddcc34cb966c0db76f2eb4c982f429 | Separate implementation grant request | NOT GRANTED |
| IDX-04 | Approval evidence record schema | f365561a13e45326bfd81b6c1f58a019f8975d53 | Normative candidate schema under review | NOT APPROVED |
| IDX-05 | Approval evidence test vectors | 378dcee1b758e28c3e3602190b633a04b32e2d62 | Synthetic conformance examples only | NOT EXECUTED |
| IDX-06 | Test-vector plan | 97467071dc2926274cf9f2f9027cd7970ef662d5 | Layered test oracle description | NOT EXECUTED |
| IDX-07 | Validator implementation specification | 72b34a3471b7bef18c1ff36100366c3e5cb9d07e | Proposed implementation constraints | NOT APPROVED |
| IDX-08 | F17 status register | 479a62dca583a49d75ce75a51d9b838a695e3879 | Current governance status reference | UNCHANGED |

These identifiers are Git blob SHA-1 revision references, not evidence-object SHA-256 digests, signatures, identity proofs or package-level cryptographic seals. The manifest is a public documentation index, not an immutable evidence package. Any source revision change requires a new manifest revision and a fresh approval/review scope assessment.

### 42.2 Role-specific intake checklist

| Intake ID | Provider / accountable role | Required submission | Minimum acceptance checks | Reject / quarantine condition |
|---|---|---|---|---|
| IN-AUTH | A and authority issuer | Identity attribution, role, authority instrument, delegation chain, scope, exclusions, validity and revocation channel | Issuer authority and subject identity verified through organization-approved independent method; scope covers each claimed decision | Username-only claim, missing issuer, broken delegation, expired/revoked authority, unverifiable identity |
| IN-D27 | A | Fourteen individually completed D27 decisions with disposition, rationale, conditions, exact source finding, frozen revision, effective time, expiry/revocation and attributable signature | Every decision within A's authority; exact source text and dependencies attached; no implied defaults | Blank, bundled/ambiguous disposition, scope mismatch, missing source revision, unsupported approval |
| IN-TECH | Appointing authority and T | Appointment, competence basis, technical scope, deliverables, acceptance criteria, conflicts, acceptance/refusal | Appointment issuer authorized; T explicitly accepts exact deliverables and revision | Self-appointment, competence unsupported, conflict undisclosed, no acceptance |
| IN-REV | Independent appointing authority and R | Appointment, qualifications, conflict declaration, independence rationale, review scope and explicit acceptance | Reviewer is a real qualified person; not author, implementer or bjw; conflicts assessed by authorized appointing party | Self-review, prohibited relationship, no appointment authority, no reviewer acceptance |
| IN-REVIEW | R | Independent report with findings, methods, limitations, evidence references and exact package digest | Report addresses the frozen package; independence and provenance verified; findings trace to source artifacts | Different revision, missing methods/limitations, author/implementer prepared report as reviewer |
| IN-APPROVAL | Authorized technical decision holder | Formal APPROVE / REJECT / DEFER decision, conditions, scope, rationale, exact package digest, effective/expiry/revocation, attributable signature | Decision-maker authority covers technical approval; all prerequisites satisfied; signature verified under approved policy | GitHub comment alone, missing reviewer report, digest mismatch, expired authority, unresolved blockers |
| IN-IMPL | Separate implementation grantor / operator | Separate grant naming operator, exact paths, commands, dependencies, environment, data/network boundaries, tests, time window, stop/revoke/rollback | Prior gates satisfied; grantor authorized; request and grant bind same revisions; scope is least privilege | Generic “continue”, implicit approval, unbounded scope, dependency scope omitted, stale revision |
| IN-CUSTODY | Evidence custodian / verifier | Object manifest, source/issuer, collection method, byte length, media type, digest, signature-validation result, custody/access/redaction/retention record | Approved storage and verification process; digest recomputed over received bytes; restricted originals controlled | Public posting of secrets/identity documents, unexplained hash mismatch, broken custody, unsupported verification claim |

### 42.3 Intake handling rules

1. Assign a unique intake ID and record received time, receiving person and channel before review; do not overwrite prior submissions.
2. Store originals only in the organization's approved restricted evidence system. Public repository records may contain a redacted index, non-sensitive references and approved digests only.
3. Verify file bytes and digests on receipt; record algorithm and exact byte scope. A sender-provided digest is a claim until independently recomputed.
4. Verify identity, authority, delegation and signatures using the organization's approved verification process. A repository account, commit, issue comment or self-declared role is not sufficient.
5. Keep evidence authenticity, evidence truth, authority, decision validity and technical correctness as separate assessment dimensions.
6. Record every acceptance, rejection, quarantine, supersession and revocation as an attributable append-only event. Never silently replace or delete a prior event.
7. If any mandatory field is missing, conflicting, expired, unverifiable or bound to a different revision, mark the intake NOT ACCEPTED / QUARANTINED and do not advance downstream gates.
8. Never treat this intake checklist, a completed form, a Git commit or an assistant-generated audit as approval or independent review.

### 42.4 Receipt-state vocabulary

Use only these intake states: NOT RECEIVED, RECEIVED_UNVERIFIED, UNDER_VERIFICATION, ACCEPTED_FOR_REVIEW, REJECTED, QUARANTINED, SUPERSEDED, REVOKED. These are intake workflow labels only; they do not replace schema record states or formal governance dispositions.

### 42.5 Round 34 outcome

A controlled public index and role-specific intake contract are now documented. No real evidence has been received, no person or authority has been verified, no signature has been validated, and no formal decision or appointment has been created. D27-01..14 remain OPEN / PROPOSED; technical approval remains OPEN / PENDING EVIDENCE; reviewer NOT APPOINTED; independent review NOT PERFORMED; implementation authorization NOT GRANTED; F17 unchanged.

## 43. Round-thirty-five role-specific submission forms — 2026-12-13

> BLANK CONTROLLED TEMPLATES — NOT SIGNED, NOT VERIFIED, NOT AN APPROVAL OR APPOINTMENT

### 43.1 Form A-01 — decision-holder identity and authority attestation

- Intake ID:
- Person's full legal name (restricted record reference; do not publish identity documents):
- Organization / legal entity:
- Role claimed:
- Authority instrument ID and issuer:
- Issuer identity and authority verification reference:
- Delegation chain, each link and effective dates:
- Exact authority scope covering D27 decisions:
- Explicit exclusions / reserved matters:
- Effective-from / expiry:
- Revocation or suspension lookup method:
- Independent verifier, method, date/time and result:
- Conflict-of-interest declaration:
- Evidence object IDs and restricted-store locations:
- Person's attestation and signature reference:
- Decision: NOT SUBMITTED / ACCEPTED FOR VERIFICATION / REJECTED / QUARANTINED:
- Verifier's name, authority, date/time and rationale:

Acceptance rule: the claimant cannot be the sole verifier of their own identity or authority. Repository authorship, account ownership, issue comments and informal instructions are not authority evidence.

### 43.2 Form A-02 — one decision record per D27 finding

Create fourteen separate copies, one each for D27-01 through D27-14. Do not combine decisions.

- Decision record ID:
- D27 finding ID:
- Exact source finding text and source revision:
- Dependency finding IDs and rationale for dependency order:
- Decision holder identity / authority record ID:
- Decision: APPROVE / REJECT / DEFER:
- Rationale and supporting evidence object IDs:
- Conditions, exceptions and residual risks:
- Exact frozen package manifest ID and digest:
- Effective timestamp and time zone:
- Expiry timestamp / review trigger:
- Revocation and supersession authority / method:
- Signature / attributable decision-source reference:
- Signature verification policy, verifier, time and result:
- Decision holder declaration:
- Independent records verifier and result:

Blank decision fields mean no decision. An APPROVE disposition must not be entered unless the holder's authority and the exact finding scope have been verified.

### 43.3 Form T-01 — technical owner appointment and acceptance

- Appointee full name / restricted identity reference:
- Appointing authority and instrument ID:
- Technical competence basis / relevant experience evidence:
- Assigned technical subject and exact deliverables:
- Source documents and frozen revision IDs:
- Acceptance criteria and boundaries:
- Decisions T may make:
- Decisions reserved to A / formal technical approver:
- Explicitly excluded implementation or operational authority:
- Conflict-of-interest declaration:
- Effective date / expiry / revocation process:
- Appointee response: ACCEPT / DECLINE:
- Acceptance signature and attributable verification reference:
- Appointment verifier / result:

Technical ownership does not imply policy approval, reviewer appointment, implementation authority or permission to alter scope.

### 43.4 Form R-01 — independent reviewer appointment and acceptance

- Reviewer full name / restricted identity reference:
- Appointing authority and instrument ID:
- Qualifications and relevant review experience:
- Independence rationale:
- Relationship/conflict declarations covering author, bjw, A, T, implementer, sponsor and beneficiary:
- Conflict assessment and disposition by appointing authority:
- Exact review scope and exclusions:
- Frozen package manifest ID and digest:
- Access method and confidentiality requirements:
- Review deadline / effective period:
- Reviewer response: ACCEPT / DECLINE:
- Reviewer signature and attributable verification reference:
- Appointment and acceptance verifier / result:

Reviewer must be a real qualified person, must not be an author or implementer, must not be bjw, and must not review their own decisions or work. The assistant cannot fill this role.

### 43.5 Form R-02 — independent review report

- Review report ID:
- Reviewer and verified appointment ID:
- Exact package manifest ID and digest reviewed:
- Review start/end timestamps:
- Review method, criteria and tools:
- Artifacts and evidence objects examined:
- Findings by D27 ID: PASS / FINDING / NOT REVIEWED, with rationale:
- Source-to-decision traceability results:
- Authority, signature, digest and custody checks performed:
- Conflicts and independence reaffirmation:
- Limitations, unavailable evidence and assumptions:
- Required remediation and severity:
- Overall recommendation: ACCEPT / ACCEPT WITH FINDINGS / REJECT / UNABLE TO CONCLUDE:
- Reviewer signature / attributable report source:
- Verification reference:

A review report is advisory evidence. It is not the formal technical approval and does not grant implementation permission.

### 43.6 Form TA-01 — formal technical approval

- Decision-maker identity and verified authority record:
- Technical owner acceptance record ID:
- Independent reviewer appointment and report IDs:
- D27 decision record IDs and unresolved findings:
- Exact frozen package manifest ID and digest:
- Decision: APPROVE / REJECT / DEFER:
- Approved technical scope and explicit exclusions:
- Conditions, limitations and required follow-up:
- Rationale:
- Effective timestamp / expiry:
- Revocation and supersession authority / method:
- Signature / attributable source:
- Signature verification policy, verifier, timestamp and result:

Approval is invalid for this workflow if it is not attributable to a verified authorized role and bound to the exact reviewed package revision. Approval does not authorize implementation.

### 43.7 Form IA-01 — separate implementation authorization

- Grant ID:
- Grantor identity and verified authority:
- Named operator(s):
- Prerequisite formal technical approval ID and exact digest:
- Independent review report ID and exact digest:
- Exact allowed repository paths:
- Exact permitted commands/actions:
- Dependencies and exact versions / hashes / source / license review:
- Environment and isolation requirements:
- Data access and network boundaries:
- Explicitly prohibited paths/actions:
- Tests permitted and test data boundary:
- Start time / expiry:
- Stop conditions:
- Revocation authority and notification method:
- Rollback / cleanup procedure:
- Operator acceptance:
- Grantor signature and verification reference:

No generic “continue”, prior commit, PR comment or technical approval may substitute for this separate grant. Any scope or input revision change requires reauthorization.

### 43.8 Form C-01 — evidence object and custody receipt

- Evidence object ID / intake ID:
- Provider / issuer and verified authority reference:
- Source system and collection method:
- Collector and receiving custodian:
- Received timestamp / channel:
- Original filename, byte length and media type:
- Digest algorithm and digest recomputed over received bytes:
- Sender-claimed digest (if any), separately labeled:
- Signature validation policy, verifier, time and result:
- Custody transfers, access log and storage location:
- Redaction performed, by whom and under which policy:
- Retention period / disposal authority:
- Integrity or custody incident:
- Intake disposition: ACCEPTED FOR REVIEW / REJECTED / QUARANTINED:
- Custodian and verifier signatures / attributable references:

Identity documents, private keys, tokens, unredacted signatures and restricted originals must remain in an approved restricted evidence system, not the public repository.

### 43.9 Submission packaging and sign-off sequence

1. Packet custodian assigns intake IDs and freezes a manifest before soliciting signatures.
2. A-01 is verified before A-02 decisions are accepted.
3. T-01 is separately appointed and accepted.
4. R-01 is appointed by an authorized independent appointing authority and accepted before review access.
5. R-02 is completed against the same frozen manifest digest.
6. TA-01 is decided only after prerequisite evidence and review are available.
7. IA-01 is separately granted only after the technical approval and all required gates pass.
8. C-01 records custody and verification for every evidence object; all state changes are append-only.

### 43.10 Round 35 outcome

These forms make the evidence requests actionable but remain blank. They do not create identities, authority, appointments, decisions, signatures, evidence or permissions. D27-01..14 remain OPEN / PROPOSED; technical approval OPEN / PENDING EVIDENCE; reviewer NOT APPOINTED; independent review NOT PERFORMED; implementation authorization NOT GRANTED; F17 unchanged.

## 44. Round-thirty-six D27 source-traceability and signature-readiness audit — 2026-12-13

> DOCUMENTATION-ONLY CROSSWALK — NOT A DECISION, APPROVAL, APPOINTMENT, INDEPENDENT REVIEW OR IMPLEMENTATION AUTHORIZATION

### 44.1 Audit method and source baseline

This audit compared the actual proposed defect statements and severity model in §35.1–§35.2, the recommended disposition/authority/dependency matrix in §36.1–§36.3, the fourteen blank forms in §40.1, the prior structural audit in §41, and the role-specific submission requirements in §43. It is a repository-document consistency check only. It does not authenticate any person, verify authority, collect evidence, validate signatures, or decide the underlying policy.

The §35 source finding is the controlling text for what each D27 item asks to resolve; §36 supplies recommended authority classes, acceptance criteria and a *grouped dependency order*. The §40 forms intentionally summarize the issue and criterion. §41 already notes that exact source text and dependency links are not embedded in the forms. This round confirms that limitation and adds an item-by-item handoff crosswalk rather than treating the existence of fourteen forms as sufficient traceability.

Status meanings:
- **MATCH** — source wording, severity, authority and acceptance criterion are traceably aligned with no material difference identified.
- **PARTIAL** — category-level alignment exists, but exact source wording, dependency edge, authority wording or other sign-off material remains incomplete.
- **MISMATCH** — a material contradiction exists between source and form.
- **SOURCE_TEXT_REQUIRED** — the exact §35 source text and frozen source revision must accompany the decision packet.
- **NOT_SIGNABLE** — the decision packet is not complete enough to accept a binding decision.

### 44.2 Fourteen-item traceability and sign-off matrix

| Finding | §35 severity | §36 authority / recommendation | §40 form cross-check | Dependency evidence available in §36 | Audit result | Sign-off status |
|---|---|---|---|---|---|---|
| D27-01 | BLOCKER | A + T | State-domain question and one-producer criterion align at category level; source wording is abbreviated. | First resolution group; precedes the remaining record-model decisions. | PARTIAL | SOURCE_TEXT_REQUIRED; NOT_SIGNABLE |
| D27-02 | BLOCKER | A | Historical immutability, time, retroactivity and current-assessment question align at category level. | First resolution group; temporal semantics inform later presence/event/trust decisions. | PARTIAL | SOURCE_TEXT_REQUIRED; NOT_SIGNABLE |
| D27-03 | BLOCKER | A | Transitive evidence-class closure and no-unknown/cross-class PASS criterion align at category level. | First resolution group; affects all later evidence/reference decisions. | PARTIAL | SOURCE_TEXT_REQUIRED; NOT_SIGNABLE |
| D27-04 | BLOCKER | A + T | Namespace/uniqueness question and deterministic duplicate criterion align at category level. | First resolution group; identifier model precedes dependent references and records. | PARTIAL | SOURCE_TEXT_REQUIRED; NOT_SIGNABLE |
| D27-05 | HIGH | A + T | Missing/null/empty/unknown/NOT_RUN distinctions align at category level. | Second resolution group; depends on the chosen record model in D27-01..04. | PARTIAL | SOURCE_TEXT_REQUIRED; NOT_SIGNABLE |
| D27-06 | HIGH | A + T | Timestamp fields, offset/skew/trusted-time and expiry question align at category level. | Second resolution group; depends on record and temporal model decisions. | PARTIAL | SOURCE_TEXT_REQUIRED; NOT_SIGNABLE |
| D27-07 | HIGH | A + T | Genesis, predecessor, concurrency and rejection criteria align at category level. | Second resolution group; depends on the record model and chosen authoritative log/recovery model. | PARTIAL | SOURCE_TEXT_REQUIRED; NOT_SIGNABLE |
| D27-08 | HIGH | T, with A approval | Typed digest, byte-domain, subject and canonicalization question aligns; §40 expresses the class as “A + T”, while §36 describes T ownership with A approval. This is compatible in broad intent but not precise enough to establish who authors versus who decides. | Second resolution group; depends on the record model and identity/digest-domain choices. | PARTIAL | SOURCE_TEXT_REQUIRED; clarify T authorship vs A approval; NOT_SIGNABLE |
| D27-09 | HIGH | A + T | Mandatory-check aggregation and NOT_RUN/INCOMPLETE fail-closed criterion align at category level. | Second resolution group; depends on record/presence semantics and check model. | PARTIAL | SOURCE_TEXT_REQUIRED; NOT_SIGNABLE |
| D27-10 | HIGH | A | Immutable seal subject and later appended revocation align at category level. | Third resolution group; depends on immutable identities and digest domains. | PARTIAL | SOURCE_TEXT_REQUIRED; NOT_SIGNABLE |
| D27-11 | HIGH | A + T | Syntax-only validation and separately authorized acquisition boundary align at category level. | Third resolution group; depends on reference identity and acquisition/trust policy. | PARTIAL | SOURCE_TEXT_REQUIRED; NOT_SIGNABLE |
| D27-12 | MEDIUM | T + A approval | Canonical path grammar, collision and containment criteria align at category level. | Fourth resolution group; depends on supported-platform and filesystem threat-model decisions. | PARTIAL | SOURCE_TEXT_REQUIRED; NOT_SIGNABLE |
| D27-13 | MEDIUM | A + T | Versioned registry ownership and unknown-value policy align at category level. | Fourth resolution group; registry ownership/compatibility policy must be named. | PARTIAL | SOURCE_TEXT_REQUIRED; NOT_SIGNABLE |
| D27-14 | MEDIUM | A + T | Parser byte/depth/count/aggregate quotas and early rejection align at category level. | Fourth resolution group; depends on platform, threat model and resource budget. | PARTIAL | SOURCE_TEXT_REQUIRED; NOT_SIGNABLE |

### 44.3 Cross-cutting findings

1. **Coverage:** §35 defines D27-01 through D27-14; §40 contains one separately addressable form for each. No missing or duplicate D27 form was found in the inspected §40.1 range.
2. **Severity:** the BLOCKER/HIGH/MEDIUM classifications in the forms agree with §35.2 at the item level.
3. **Authority:** the forms align with §36 at the broad A/T/A+T category level. D27-08 needs explicit wording that T owns the technical specification while A supplies the accountable approval; “A + T” alone can be misread as joint authorship or interchangeable authority. D27-12's “T + A approval” and “T with A approval” are substantively consistent.
4. **Acceptance criteria:** the §40 criteria are concise paraphrases of §36 proposals, not verbatim reproductions. No category-level acceptance-criterion contradiction was identified, but the forms do not preserve every source condition and limitation.
5. **Dependencies:** §36.3 specifies four ordered groups, not a complete per-finding directed acyclic graph. §40 decision-form dependency fields remain unpopulated. The group order is usable as a planning aid but is insufficient to certify every prerequisite edge or detect all cycles.
6. **Frozen source binding:** §40 asks for frozen worksheet/addendum revisions, but no completed package manifest or immutable package digest exists. The current worksheet/addendum Git blob SHAs are revision identifiers, not evidence-object digests or a package seal.
7. **Signature readiness:** §43 requires exact source text, dependency IDs/rationale, authority evidence, explicit disposition, rationale/conditions, revision binding, effective/expiry/revocation and attributable signature. Those records remain blank.

### 44.4 Required corrections before any signature collection

- Attach the verbatim D27 source statement from §35.2 to each A-02 record, together with the exact source revision and the applicable §36 disposition/acceptance text.
- Replace the generic dependency placeholder in every A-02 form with the actual predecessor IDs and a rationale. Where §36 only supplies group ordering, obtain an accountable decision on the missing edge rather than inventing one.
- Clarify D27-08 role semantics: T authors/owns the technical specification; A makes the accountable policy decision/approval. Do not imply that either role can substitute for the other.
- Freeze a complete package manifest after the source excerpts, dependency mapping and any corrections are attached; bind all decisions to the same exact package digest.
- Keep A-01 authority verification separate from A-02 decision acceptance. Do not treat a GitHub identity, comment, project-owner preference or assistant-generated recommendation as proof of delegated authority.

### 44.5 Round-thirty-six conclusion

- D27 source findings reviewed: 14/14.
- Individually addressable forms present: 14/14.
- Severity cross-check: category/item alignment found for 14/14.
- Authority cross-check: broad alignment found; D27-08 wording requires clarification.
- Acceptance criteria: category-level alignment; verbatim source/condition attachment still missing.
- Dependency graph: only grouped ordering is evidenced; complete per-item edges are not established.
- Material contradiction confirmed: none at the category level in this static pass.
- Audit disposition: **14/14 PARTIAL; all 14 SOURCE_TEXT_REQUIRED; all 14 NOT_SIGNABLE**.
- Normative schema readiness: **NOT READY**.
- Technical approval: **OPEN / PENDING EVIDENCE**.
- Independent reviewer: **NOT APPOINTED**; independent review **NOT PERFORMED**.
- Implementation authorization: **NOT GRANTED**.
- F17: **UNCHANGED**.

This audit is not a formal technical approval or an independent review. It does not close any D27 finding, authorize schema/validator implementation, dependency operations, tests, evidence acquisition, network access, status transitions or PR state changes.


## 45. Round-thirty-seven dependency graph and signing-package closure audit — 2026-12-13

> DOCUMENTATION-ONLY GRAPH AND PACKAGE AUDIT — NO DEPENDENCY IS FORMALLY APPROVED; NO SIGNATURE PACKAGE IS FROZEN

### 45.1 Source authority and graph method

The only normative source for this static crosswalk is the D27 defect register in §35.2 and the recommended four-group ordering in §36.3. §36.3 defines *ordered resolution groups*, not an item-level predecessor list. Accordingly, this audit does not turn plausible technical relationships into asserted dependencies. It records only group precedence as source-supported, and labels all finer edges **NOT ESTABLISHED** pending attributable A/T determination.

Group allocation, copied from the §36.3 sequence:
- G1: D27-01..D27-04 — foundational record semantics, time model, evidence-class closure and identifier namespace.
- G2: D27-05..D27-09 — presence semantics, timestamp semantics, event history, digest references and check aggregation.
- G3: D27-10..D27-11 — seal/trust and URI/acquisition boundary.
- G4: D27-12..D27-14 — path, registry and resource-limit policies.
- G5: formal schema proposal and conformance plan, permitted only after attributable decisions.

### 45.2 Source-verbatim finding and proposed-resolution index

The following source phrases and safe interim rules are transcribed from §35.2. The proposed resolutions are the corresponding §36.2 recommendations. They are indexed here to make the signature packet's source locator explicit; they are not approvals.

| Finding | Exact §35.2 ambiguity / failure mode | §35.2 required resolution / safe interim rule |
|---|---|---|
| D27-01 | outcome.state, check_result and bundle_state can all appear to express PASS/FAIL or completion | Give each a disjoint domain: check_result = one check execution result; outcome.state = evidence acquisition/subject outcome; bundle state = lifecycle projection from transition history. No field may be copied or inferred from another without a named aggregation rule. |
| D27-02 | A PASS check may coexist with a later integrity failure, revocation or policy rejection | Reports are immutable snapshots at evaluated_at; current status is a projection over ordered events and applicable later observations. Never overwrite historical PASS; current status may be FAIL/REVOKED/SUPERSEDED under a pinned policy. Define precedence and trusted-time semantics. |
| D27-03 | REAL/SYNTHETIC classification could be bypassed through references, derived objects, cross-bundle links or embedded source material | Define transitive evidence-class closure across every referenced object/event/report/manifest. Until approved, prohibit cross-class references and classify all generated fixtures SYNTHETIC. REAL records must not contain synthetic provenance. |
| D27-04 | Identifier uniqueness scopes differ (within array, bundle, issuer, repository or globally) | Define a namespace tuple and scope for each ID type; reject duplicate IDs within the declared scope. Never assume globally unique from a regex. |
| D27-05 | Missing, null, empty and unknown may be conflated | Missing required = invalid; null = invalid unless explicitly permitted; empty collection = known none; unknown/unobserved = explicit status with provenance; not evaluated = NOT_RUN. |
| D27-06 | Timestamp lexical values, offsets, clock skew and effective-vs-observed time are unclear | Separate occurred_at, observed_at, effective_at, evaluated_at, signed_at; require explicit offset; preserve lexical input; compare instants only under pinned time policy. An untrusted timestamp never proves trusted time. |
| D27-07 | Transition events lack a fully defined genesis/predecessor and concurrency model | Require genesis event, monotonically increasing sequence or predecessor digest, and compare-and-swap append semantics; reject forks, gaps, duplicate sequence and rollback. Exact mechanism remains a decision. |
| D27-08 | manifest_ref/schema_ref/policy_ref digest representation is not explicit | Use typed digest references carrying algorithm, digest and immutable subject identity; pin canonicalization profile for manifest digest. Bare string digest must not ambiguously identify different byte domains. |
| D27-09 | NOT_APPLICABLE, NOT_RUN, INCOMPLETE, warning and mandatory-check aggregation can conflict | Pin per-check applicability reason, mandatory semantics and aggregation truth table. A mandatory NOT_RUN cannot yield PASS; non-mandatory NOT_RUN must remain visible. |
| D27-10 | A seal can be valid for old bytes but misrepresented as current after manifest change or revocation | Seal binds exact immutable subject digest and canonicalization profile. Any new manifest means new bundle revision/identity; later revocation is an appended observation, not mutation of seal. Current trust requires a separate policy evaluation. |
| D27-11 | URI and source reference validation may accidentally trigger network access or allow unsafe schemes | JSON Schema format validation is syntax-only. External acquisition requires a separate explicit policy gate, HTTPS allowlist, DNS/IP/redirect controls and independent acquisition authorization. No dereference during validation. |
| D27-12 | Path strings may have platform-specific aliases, Unicode normalization, case-fold collisions, symlink/hardlink escape or encoded separators | Adopt a canonical path grammar and collision policy; reject ambiguous encodings; runtime uses descriptor-relative no-follow operations and verifies containment. JSON Schema pattern is not filesystem proof. |
| D27-13 | Outcome and observation enum vocabularies are open-ended but schema may freeze them accidentally | Version registries and unknown-code policy; unknown mandatory semantics fail closed, unknown descriptive observations may be preserved but cannot grant PASS. |
| D27-14 | maxLength counts characters, not UTF-8 bytes; nested objects can exceed resource limits | Enforce byte-size, depth, count and aggregate quotas in parser/runtime before expensive validation; schema limits are additional only. |

### 45.3 Source-supported group precedence graph

```mermaid
flowchart LR
  G1["G1: D27-01..04"] --> G2["G2: D27-05..09"]
  G2 --> G3["G3: D27-10..11"]
  G3 --> G4["G4: D27-12..14"]
  G4 --> G5["G5: formal schema proposal + conformance plan"]
```

Interpretation: arrows express the ordering of resolution groups in §36.3. They do **not** mean every member of one group is a direct technical prerequisite of every member of the next group. The source does not specify intra-group ordering, direct item-to-item edges, edge rationales for each pair, or whether any item may be resolved concurrently. Those details are **NOT ESTABLISHED**.

### 45.4 Fourteen-item dependency and signature index

| Finding | Severity | §36 authority class | Group | Source-supported predecessor statement | Item-level dependency status |
|---|---|---|---|---|---|
| D27-01 | BLOCKER | A + T | G1 | G1→G2 group precedence only; no item-level predecessor is stated. |
| D27-02 | BLOCKER | A | G1 | G1→G2 group precedence only; no item-level predecessor is stated. |
| D27-03 | BLOCKER | A | G1 | G1→G2 group precedence only; no item-level predecessor is stated. |
| D27-04 | BLOCKER | A + T | G1 | G1→G2 group precedence only; no item-level predecessor is stated. |
| D27-05 | HIGH | A + T | G2 | G1 before G2; exact item prerequisites not enumerated. |
| D27-06 | HIGH | A + T | G2 | G1 before G2; exact item prerequisites not enumerated. |
| D27-07 | HIGH | A + T | G2 | G1 before G2; exact item prerequisites not enumerated. |
| D27-08 | HIGH | T, with A approval | G2 | G1 before G2; exact item prerequisites not enumerated. T authors technical proposal; A approves normative policy. |
| D27-09 | HIGH | A + T | G2 | G1 before G2; exact item prerequisites not enumerated. |
| D27-10 | HIGH | A | G3 | G1–G2 before G3; exact D27 item edges not enumerated. |
| D27-11 | HIGH | A + T | G3 | G1–G2 before G3; exact D27 item edges not enumerated. |
| D27-12 | MEDIUM | T + A approval | G4 | G1–G3 before G4; exact D27 item edges not enumerated. |
| D27-13 | MEDIUM | A + T | G4 | G1–G3 before G4; exact D27 item edges not enumerated. |
| D27-14 | MEDIUM | A + T | G4 | G1–G3 before G4; exact D27 item edges not enumerated. |

No item-level predecessor IDs are entered into A-02 forms in this round. Doing so would exceed the granularity of the source. A/T must decide and document, for each proposed edge: predecessor ID, whether it is a hard prerequisite or advisory relationship, rationale, required evidence/output, acceptance condition, and whether parallel resolution is allowed.

### 45.5 Graph integrity findings

- **Group graph:** the four group transitions plus G4→G5 form a simple ordered chain; no cycle exists in that group-level representation.
- **Item graph:** cannot be certified acyclic because the source does not provide item-level edges. “No cycle found” would be an unsupported conclusion; result is **NOT ASSESSABLE — EDGE DATA INCOMPLETE**.
- **Missing edges:** not treated as zero dependencies. All intra-group and exact cross-group item edges remain unresolved unless explicitly stated by an attributable decision.
- **Role consistency:** D27-08 is T-owned technical drafting with A accountable approval; D27-12 is technical path specification with A approval of the platform/threat-model policy. Neither role substitutes for the other.
- **Concurrency:** §36.3 gives group sequence but does not define within-group concurrency or conflict resolution. Do not infer parallel sign-off.
- **Cycle prevention:** before adopting an item graph, require unique node IDs, explicit edge direction, edge type, rationale, source citation, owner and change history; validate DAG mechanically only after a complete, authoritative edge set exists. This round did not run a graph checker or tests.

### 45.6 Signing-package manifest readiness index

This is a *manifest checklist*, not a frozen package manifest, package digest, evidence seal or approval packet. The current Git blob SHAs identify repository document revisions only.

| Package component | Required content | Current repository evidence | Readiness |
|---|---|---|---|
| P-01 Source register | §35.2 verbatim finding, severity and exact worksheet revision | Source text indexed in §45.2; worksheet revision must be frozen in the eventual package | PARTIAL |
| P-02 Decision basis | §36.2 recommended disposition, authority class and proposed acceptance criterion per finding | §36.2 matrix exists; recommendations remain unapproved | PRESENT — PROPOSED ONLY |
| P-03 Dependency register | A/T-approved item-level predecessor IDs, edge types and rationale | §36.3 group order only; item edges absent | NOT PROVIDED |
| P-04 Individual decisions | Fourteen completed A-02 records with disposition, rationale, conditions and attributable signature | Fourteen blank forms in §40/§43 | BLANK |
| P-05 Decision-holder authority | Verified A-01 identity, authority instrument and delegation chain | Blank A-01; no evidence received | NOT PROVIDED |
| P-06 Technical owner | T-01 appointment, competence, scope and acceptance | Blank T-01; no appointment | NOT PROVIDED |
| P-07 Independent reviewer | R-01 appointment, qualifications, independence/conflicts and acceptance | Blank R-01; no appointment | NOT PROVIDED |
| P-08 Independent review | R-02 report bound to the exact package digest | No report; review not performed | NOT PERFORMED |
| P-09 Formal technical approval | TA-01 decision bound to the same frozen package and review | Blank TA-01; pending evidence | NOT PROVIDED |
| P-10 Evidence custody | C-01 receipts, byte digests, provenance, custody and verification | Blank C-01; no evidence objects received | NOT PROVIDED |
| P-11 Package freeze | Complete manifest, immutable package digest, signer and verifier binding | No package manifest or package digest exists | NOT CREATED |
| P-12 Implementation grant | Separate IA-01 with operator, exact paths/actions, dependencies, tests, time and revocation | Blank IA-01 | NOT GRANTED |

### 45.7 Freeze and signature-readiness gate

The package is **NOT READY TO FREEZE**. Before a real signing package can be assembled:
1. A/T must approve the item-level dependency register, including edge type, rationale, prerequisite output and concurrency rules.
2. The packet custodian must assemble verbatim §35 source excerpts, §36 recommendations, the approved dependency register, and one A-02 form per finding.
3. The source revisions and every attachment must be listed in a complete manifest; the package digest must be computed over a defined canonical byte representation by the authorized custodian.
4. A-01 identity/authority verification must be completed before accepting A-02 decisions; T-01 and R-01 appointment/acceptance remain separate.
5. Only after the same package digest is reviewed and all findings are dispositioned may TA-01 be considered. IA-01 remains a separate subsequent grant.

No package digest is calculated here. Git blob SHA-1 values are not substituted for package digests, evidence digests or signer authentication.

### 45.8 Round-thirty-seven conclusion

- Source-supported group order: G1→G2→G3→G4→G5.
- Complete item-level dependency graph: **NOT ESTABLISHED**.
- Group-level cycle: none in the ordered chain.
- Item-level DAG/cycle audit: **NOT ASSESSABLE — EDGE DATA INCOMPLETE**.
- Fourteen source phrases and §36 proposed-resolution references indexed: 14/14.
- A/T decision required to establish item-level edges and within-group concurrency.
- Signing package: **NOT READY TO FREEZE**; no package digest or evidence seal exists.
- Formal technical approval: **OPEN / PENDING EVIDENCE**.
- Independent reviewer: **NOT APPOINTED**; review **NOT PERFORMED**.
- Implementation authorization: **NOT GRANTED**.
- F17: **UNCHANGED**.

This round does not approve any D27 item, establish binding dependencies, close a finding, appoint a role, collect or verify evidence, freeze a signing package, authorize implementation/testing/dependency operations, or change PR/F17 status.
