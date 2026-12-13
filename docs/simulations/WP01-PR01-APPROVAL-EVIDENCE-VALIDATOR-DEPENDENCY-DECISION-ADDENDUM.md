# WP01 PR01 — Approval Evidence Validator Dependency Decision Addendum

> **DECISION REQUEST — NOT APPROVED / NOT AN INSTALL AUTHORIZATION**
>
> This addendum proposes a concrete dependency candidate for review. It does not
> select a dependency on behalf of the project, authorize a dependency file, or
> permit downloading, installing, executing, or testing any package.

## 1. Decision requested

Approve or reject the following candidate as the validator's JSON Schema Draft 2020-12
implementation dependency:

- Distribution: `jsonschema`
- Exact candidate version: `4.26.0`
- Requested extra: `format-nongpl`
- Candidate requirement: `jsonschema[format-nongpl]==4.26.0`
- Upstream declared Python requirement: `>=3.10`
- Repository Python baseline: `.python-version` = `3.12`
- Proposed implementation interpreter: Python `3.12` only for the first implementation
- Package license expression on PyPI: `MIT`

This is a candidate for the project decision holder to approve, not a decision already
made. The project must confirm that its policy permits the package and the complete
transitive dependency set before implementation.

## 2. Technical fit

- The package documents full support for JSON Schema Draft 2020-12.
- The validator API exposes `Draft202012Validator` and a format-checking interface.
- Format checks are not enabled merely by declaring a `format` keyword; the
  implementation must explicitly pass the relevant format checker.
- The schema/test plan requires `date-time` and `uri` format assertions.
- Upstream documentation identifies `rfc3339-validator` for `date-time`, and
  `rfc3986-validator` or `rfc3987` / `rfc3987-syntax` for `uri`.
- The `format-nongpl` extra is proposed to avoid the upstream `format` extra where
  GPL-associated dependencies may be introduced. This name is not a substitute for
  auditing every transitive package's actual license.

## 3. Runtime compatibility

The repository pins Python `3.12` in `.python-version`, and its CI workflow reads that
file for Python setup. PyPI metadata for `jsonschema 4.26.0` declares Python `>=3.10`
and lists Python 3.12 among its classifiers. The candidate therefore includes the
repository's current Python 3.12 baseline.

This compatibility statement is based on published metadata, not a local install or
runtime test. Any future change to `.python-version` requires re-evaluation.

## 4. Supply-chain and reproducibility requirements

The repository's existing `requirements-canonicalization.txt` demonstrates a
hash-pinned dependency declaration. If this candidate is approved, the implementation
plan must not use an unpinned extras-only requirement as the final dependency lock.
Before any installation is authorized, prepare and review a complete transitive
dependency lock that:

1. Pins exact versions for `jsonschema` and every resolved transitive dependency.
2. Includes SHA-256 hashes for every permitted distribution artifact.
3. Uses binary-only installation where compatible with the repository's existing
   dependency policy, or documents and approves any source-build exception.
4. Records each transitive package's license and provenance/maintainer source.
5. Confirms the selected artifacts support the approved Python 3.12 environment.
6. Includes no runtime network-dependent behavior in the validator.
7. Is installed only in an isolated project environment after explicit approval.

PyPI provides provenance attestations for the 4.26.0 wheel and source distribution.
An attestation supports artifact-origin verification; it is not a security audit and
does not guarantee that the package or its dependencies are safe. The project must
perform its own dependency and license review.

## 5. Artifact reference

PyPI lists the universal wheel `jsonschema-4.26.0-py3-none-any.whl` with SHA-256:

`d489f15263b8d200f8387e64b4c3a75f06629559fb73deb8fdfb525f2dab50ce`

This hash is an upstream reference for the package wheel only. It is not a complete
lock: it does not cover the `format-nongpl` transitive dependencies or all possible
distribution artifacts.

## 6. Decision record required

The attributable decision holder must record one of:

- `APPROVED`: approve `jsonschema[format-nongpl]==4.26.0` as the candidate, subject
  to completion and review of the exact transitive hash lock and license inventory.
- `REJECTED`: reject this candidate and state the required alternative or rationale.
- `DEFERRED`: request further analysis without authorizing dependency work.

The decision must identify the decision holder, authority basis, timestamp, exact
addendum revision, and any conditions. A PR comment by an unrelated account, a
synthetic fixture, or this assistant-authored proposal is not attributable approval.

## 7. Explicit non-authorization

This addendum does not authorize:

- Creating or modifying `requirements-validator.txt` or any dependency/lock file.
- Resolving, downloading, installing, importing, executing, or testing packages.
- Changing `.python-version`, CI workflows, or existing dependency files.
- Starting validator code or unit-test implementation.
- Changing F17, technical approval status, reviewer appointment, or implementation
  authorization status.

Until a real decision is recorded and the implementation authorization request is
revised and separately approved, the dependency remains **PROPOSED / NOT APPROVED**.

## 8. Sources reviewed

- PyPI project/release metadata: https://pypi.org/project/jsonschema/4.26.0/
- Upstream format validation documentation:
  https://python-jsonschema.readthedocs.io/en/stable/validate/
- Upstream project and Draft 2020-12 support:
  https://github.com/python-jsonschema/jsonschema
- Repository `.python-version` blob:
  `e4fba2183587225f216eeada4c78dfab6b2e65f5`
- Repository `requirements-canonicalization.txt` blob:
  `0824c9bef9aec1bca31d53e52427b5652589f8a9`


## 9. Dependency closure worksheet — 2026-12-13

A proposal-only inventory has been added at:

`docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-VALIDATOR-DEPENDENCY-CLOSURE-WORKSHEET.md`

The worksheet records the surfaced four core dependency inputs and nine
`format-nongpl` dependency inputs, while explicitly leaving exact versions, hashes,
licenses and provenance unresolved. It is **not** a complete dependency closure or
a lockfile. Dependencies-of-dependencies remain to be enumerated, and the exact
4.26.0 release-tag metadata must be verified rather than assuming current upstream
main-branch metadata is release-identical.

This worksheet is documentation-only. It does not change the candidate decision:
`jsonschema[format-nongpl]==4.26.0` remains **PROPOSED / NOT APPROVED**. It does not
authorize dependency file changes, resolution, downloads, installation, imports,
execution, tests, or validator implementation.

The implementation authorization request must bind the exact worksheet revision
alongside this addendum before any future authorization decision. If either document
changes, the authorization request is stale and must be refreshed and re-reviewed.


### 9.1 Release-tag metadata verification — 2026-12-13

The exact upstream `v4.26.0` tag's `pyproject.toml` was retrieved and checked
(blob SHA `acc2431214d6521f8bdac88bf9aca9af6684ae71`). This confirms the direct
dependency constraints recorded in the closure worksheet for the candidate release,
including that `idna` has no lower bound in that tag's `format-nongpl` list.

This closes only the release-tag metadata lookup item. It does not resolve the
transitive dependency graph, select exact versions for the full closure, verify
artifact hashes, audit package licenses/provenance, or authorize a lockfile or
installation. The worksheet remains **INCOMPLETE / NOT A LOCKFILE** and the
dependency candidate remains **PROPOSED / NOT APPROVED**.
