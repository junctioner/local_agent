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


## 10. Round-eight schema-scoped alternative — 2026-12-13

The actual schema was inspected at blob
`f365561a13e45326bfd81b6c1f58a019f8975d53`. It uses only `uri` and
`date-time` (two occurrences each). The exact v4.26.0
`jsonschema/_format.py` source (blob
`5efda86e6fda76fb7a9c226299eb6b843f40d4c0`) shows that:

- `date-time` registration depends on `rfc3339-validator`;
- `uri` uses `rfc3987` if importable, otherwise `rfc3986-validator`;
- `rfc3987-syntax` registers `iri` and `iri-reference`, not `uri`;
- an absent checker is silently treated as valid by `FormatChecker`.

Accordingly, the preferred narrower candidate for a future attributable decision is:

- `jsonschema==4.26.0` (core only, no broad extra);
- separately pinned `rfc3339-validator`;
- separately pinned `rfc3986-validator`;
- complete transitive hash/license/provenance closure for all three roots.

This is **PROPOSED / NOT APPROVED**. No exact checker versions have been selected.
The `rfc3339-validator` transitive edge(s), including `six` if retained by the
selected release, and all platform-compatible artifacts must be resolved and reviewed.
The broad `jsonschema[format-nongpl]==4.26.0` remains a fallback candidate but
is not preferred for the current schema's narrower format set.

The future implementation must explicitly require both `date-time` and `uri`
checkers to be registered and fail closed if either is absent. It must not assume
that constructing a `FormatChecker` proves the optional checkers loaded.

This revision changes the candidate proposal only. It does not approve any package,
dependency declaration, lockfile, download, installation, test, or implementation.
The dependency closure worksheet records the detailed source findings and remains
incomplete. Any eventual approval must bind the exact revised addendum and worksheet
blobs and be followed by a separately revised implementation authorization request.


## 11. Round-nine checker artifact and transitive closure findings — 2026-12-13

The PyPI-observed checker candidates are:

- rfc3339-validator==0.1.4 (MIT; universal wheel; released 2021-05-12;
  no provenance) with runtime dependency six.
- rfc3986-validator==0.1.1 (MIT; universal wheel; released 2019-10-28;
  no provenance) with no runtime dependency declared in upstream setup.py.
- The observed six==1.17.0 (MIT; universal wheel; released 2024-12-04;
  no provenance) satisfies the currently surfaced transitive edge.

These versions are OBSERVED CANDIDATES ONLY — NOT SELECTED / NOT APPROVED.
PyPI-published hashes are recorded in worksheet §17 but have not been independently
recomputed. Old release dates, pre-alpha classifiers, lack of Trusted Publishing,
and stale Python classifiers through 3.8 require explicit risk acceptance or an
alternative strategy; universal wheel tags alone do not establish tested Python 3.12
compatibility.

A downstream Yocto patch accepted in 2026 removes the six dependency from its
packaging of rfc3339-validator 0.1.4, but this is not an upstream release. The
published unmodified 0.1.4 artifact still declares six; no dependency edge is
removed from this proposal.

The narrow candidate remains jsonschema==4.26.0 plus the two checker packages,
with six included transitively. The jsonschema core graph and all checker artifacts
still require a complete exact-version resolution, hashes for every permitted
artifact, license/source review and provenance assessment. No package versions
are approved by this addendum. No download, installation, lockfile or tests are
authorized.


## 12. Round-ten core dependency findings — 2026-12-13

The dependency closure worksheet now records PyPI artifact, license, provenance
and Python 3.12/Windows observations for the four core dependency candidates and
the conditional `typing-extensions` edge. The observed releases are not a
resolved version set and are not approved pins.

The most material platform finding is that the observed `rpds-py 0.30.0`
release publishes a CPython 3.12 Windows x86-64 wheel with PyPI provenance and
a published SHA-256. This may avoid a Rust source build on that specific
platform if a future policy permits only verified binary wheels. The package is
still Alpha-classified, and other Windows architectures/ABIs need separate
review. If source distributions are allowed, the maturin/Rust build chain
remains an additional supply-chain review scope.

For Python 3.12, the observed `referencing 0.37.0` release's
`typing-extensions>=4.4.0; python_version<'3.13'` marker is active.
The observed `typing-extensions 4.16.0` release is PSF-2.0 licensed and
publishes a universal wheel with provenance.

All PyPI checksums are publisher-displayed references, not independently
recomputed hashes. The full dependency graph, exact compatible resolution,
all artifact hashes, license-policy acceptance, source-build policy and
reproducible lock remain incomplete. Candidate remains **PROPOSED / NOT
APPROVED**. No package was downloaded, installed, imported, executed or tested.

This round does not authorize dependency-file changes, lockfile creation,
installation, validator implementation, or changes to F17. Any future decision
must identify the exact revised addendum and worksheet revisions.


## 13. Round-eleven merged candidate closure and build policy boundary — 2026-12-13

The worksheet §19 joins the observed jsonschema core graph with the narrow
`date-time` and `uri` checker graph. The observed candidates are mutually
consistent with the surfaced lower-bound requirements, including the
Python 3.12 conditional `typing-extensions` edge and
`rfc3339-validator -> six`.

This is a manually reconciled graph, not a resolver result. Exact package
selection, marker evaluation by a pinned resolver, all permitted artifact hashes,
independent hash verification, license-policy acceptance, provenance verification
and reproducible locking remain open.

PyPI lists CPython 3.12 Windows wheels for `rpds-py 0.30.0` on x86-64,
ARM64 and win32. A wheel-only policy could keep maturin/Rust build tooling out
of the deployed runtime closure, but it is not adopted. If sdists remain allowed,
the separate build dependency and toolchain closure must be reviewed and pinned.

Candidate remains **PROPOSED / NOT APPROVED**. No package versions are selected.
No dependency file, lockfile, download, installation, import, execution or test
is authorized or performed. This addendum does not grant implementation
authorization or change F17.


## 14. Round-twelve license and artifact-policy decision request — 2026-12-13

> **DECISION REQUEST — NOT APPROVED / NOT AN INSTALL AUTHORIZATION**

The current schema-scoped candidate remains:
- `jsonschema==4.26.0`;
- separately pinned `rfc3339-validator`;
- separately pinned `rfc3986-validator`;
- all resolved transitive dependencies, including `six` if retained by
  the selected checker release.

### 14.1 Decisions requested from the attributable decision holder

| Decision item | Recommended disposition | Status |
|---|---|---|
| Dependency scope | Keep the narrow schema-scoped candidate; do not select the broad `format-nongpl` extra by default. | RECOMMENDED / NOT APPROVED |
| Optional MPL-2.0 `fqdn` branch | Exclude unless a required format is added and separately justified. | RECOMMENDED / NOT APPROVED |
| `rfc3987-syntax` | Exclude from the current `uri` checker path; revisit only if an IRI requirement is added. | RECOMMENDED / NOT APPROVED |
| License policy | Require exact-release SPDX/license-file inventory, notice preservation plan, and written project compatibility disposition before lock approval. | OPEN |
| Distribution facts | Record intended internal/external distribution forms and whether packages are bundled or redistributed. | OPEN |
| `rpds-py` artifacts | Prefer verified wheels only for the declared Windows CPython 3.12 architecture/ABI matrix; no silent sdist fallback. | RECOMMENDED / NOT ADOPTED |
| No matching wheel | Stop and seek a new decision; do not compile from source automatically. | RECOMMENDED / NOT ADOPTED |
| Source-build path | If later needed, require a separate maturin/Rust/Cargo/compiler/build-isolation closure, hashes and review. | REQUIRED BEFORE ANY SOURCE BUILD |

### 14.2 License treatment

The known candidate set includes permissive MIT, BSD-3-Clause and ISC licenses,
plus PSF-2.0 for the conditional `typing-extensions` candidate. These still
require preservation of the applicable notices and exact license texts.
BSD-3-Clause includes a non-endorsement condition. MPL-2.0 is present in an
optional broad-extra branch (`fqdn`) and is not needed for the current narrow
candidate; if ever included, its file-level source and notice obligations
must be reviewed against the actual distribution and modification facts.

The upstream source/license evidence and official license texts are research
inputs only. No legal or project-policy compatibility determination is made
here. The authorized decision holder must supply the product distribution
model and applicable written license policy, or route the question to qualified
counsel where appropriate.

### 14.3 Required preconditions before any dependency lock/install request

1. Attributable decision on this exact addendum revision and explicit license
   policy disposition.
2. Exact resolver and environment/platform matrix; complete resolved runtime graph.
3. Exact artifact filenames and SHA-256 values for every permitted artifact,
   independently verified against downloaded bytes in a controlled environment.
4. Verified provenance/attestation status, source index, publisher and
   release/license files for every package.
5. Explicit wheel-only policy and fail-closed behavior for `rpds-py`, or a
   separately audited source-build closure.
6. Complete third-party notice/license bundle and reproducibility procedure.
7. Revised implementation authorization request listing dependency/lock paths
   and any permitted download/install actions.

Until all applicable items are satisfied, no dependency file, lockfile,
download, install, import, execution, test or implementation is authorized.


## 15. Round-thirteen resolver and lock-acceptance decision request — 2026-12-13

> **DECISION REQUEST — NOT APPROVED / NOT AN EXECUTION AUTHORIZATION**

### 15.1 Recommended design for decision

| Item | Recommendation | Status |
|---|---|---|
| Resolver | Evaluate uv as the candidate resolver; pin an exact version and binary checksum before use. | RECOMMENDED / NOT APPROVED |
| Lock scope | Target-specific lock for Windows 11 + CPython 3.12 x86-64 baseline. | RECOMMENDED / NOT APPROVED |
| Architecture expansion | ARM64 only by separate explicit target-matrix decision; 32-bit excluded from baseline. | RECOMMENDED / NOT APPROVED |
| Artifact policy | Wheel-only; reject sdist, VCS, editable, local-directory and unreviewed direct-URL inputs. | RECOMMENDED / NOT ADOPTED |
| Integrity | Exact pins and SHA-256 for every direct/transitive dependency and every permitted wheel. | REQUIRED ACCEPTANCE CRITERION |
| Reproducibility | Independent second run must yield the same normalized graph and artifact allowlist. | REQUIRED ACCEPTANCE CRITERION |
| Runtime | Offline; no resolver/index access at runtime. | REQUIRED DESIGN CONSTRAINT |

### 15.2 Decision holder inputs still required

The authorized decision holder must confirm:
- actual supported Windows architecture(s);
- whether the lock is for the current local development target only or future deployment targets too;
- whether uv is acceptable as a separately pinned development/build tool;
- approved package index and whether any mirror is required;
- written license policy and distribution/notice facts already requested in §14.

### 15.3 Gate separation

Approval of this resolution design would not approve the candidate package versions,
create a lockfile, authorize downloading artifacts, or authorize installation.
A later execution request must separately enumerate resolver acquisition, network
access, artifact downloads, independent hash calculation, lockfile paths, review
environment and permitted commands. Installation and validator implementation
remain separate decisions and require their own attributable authorization.

The full acceptance criteria are in worksheet §21. Until the target matrix,
resolver and index policy, and license disposition are approved, the candidate
remains **PROPOSED / NOT APPROVED**.

## 16. Round-fourteen provenance and independent verification decision request — 2026-12-13

> **DECISION REQUEST — NOT APPROVED / NOT A VERIFICATION RESULT**

### 16.1 Recommended policy decisions

| Item | Recommendation | Status |
|---|---|---|
| PEP 740 verification | Verify every permitted wheel's attestation against exact subject digest and package-specific publisher identity. | RECOMMENDED / NOT APPROVED |
| Publisher policy | Allow-list exact repository, OIDC issuer, workflow path and permitted source ref/commit per package. | RECOMMENDED / NOT APPROVED |
| SLSA provenance | Verify when present; review source/build workflow separately. | RECOMMENDED / NOT APPROVED |
| Missing attestation | Default reject for proposed high-assurance baseline; exceptions require attributable risk acceptance. | RECOMMENDED / NOT APPROVED |
| Independent review | Require a second real, appointed reviewer to re-hash and re-verify exact evidence bundle. | REQUIRED CONTROL; NOT PERFORMED |
| Verification tool | Evaluate pypi-attestations; separately audit its own bootstrap and dependency chain. | CANDIDATE / NOT APPROVED |
| Evidence retention | Preserve artifact, digest, raw attestation, verification report, policy digest, license evidence and reviewer result. | RECOMMENDED / NOT APPROVED |

### 16.2 Important trust boundary

A valid PyPI attestation is evidence of origin and publisher identity for a specific file digest. It is not proof that the publisher, repository, workflow, source code or resulting package is trustworthy. A separate project policy must decide which identities and workflows are acceptable, and source review remains necessary.

### 16.3 Preconditions before any verification execution

Before any artifact/provenance retrieval or verifier execution, obtain:
1. attributable approval of the exact package list and package-specific identity allowlist;
2. approved evidence acquisition hosts, network scope, time source and retention rules;
3. separately reviewed and pinned verification-tool environment;
4. explicit artifact quarantine and deletion/retention procedure;
5. named primary verifier and separately appointed independent reviewer;
6. precise permitted paths, commands, network access and outputs in a separate execution authorization.

This round only defines the control design. It does not authorize downloading artifacts, retrieving attestations, installing or executing verification tools, or changing project dependency/runtime files.
## 17. Round-fifteen package-level evidence register decision request — 2026-12-13

> **DECISION REQUEST — NOT A PACKAGE APPROVAL OR ACQUISITION AUTHORIZATION**

### 17.1 Recommended register policy

- Maintain evidence at exact distribution-file granularity; do not treat package/version as a single artifact.
- Distinguish index-published SHA-256 from independently recomputed SHA-256 over retained bytes.
- Record file-specific attestation state as NOT CHECKED, VERIFIED, NO ATTESTATION or FAILED; never infer absence from stale observations.
- Treat PyPI project JSON metadata as discovery metadata, not as proof of artifact contents; compare its digest with the bytes.
- Do not promote a candidate to package approval until source, license, publisher identity and independent review gates pass.
- Default to reject or quarantine any artifact with missing required evidence; exceptions require an attributable risk decision.

### 17.2 Current nine-package register

The worksheet §23.1 lists the nine candidate distributions from the prior manually researched closure. Each is still a candidate. No live file-specific provenance status, publisher allowlist match, independently recomputed digest or independent review is asserted.

### 17.3 Authorization boundary

This register does not authorize PyPI API retrieval, artifact download, hash computation, attestation verification, package installation, lock generation, tests or implementation. Those actions require a separate attributable execution authorization specifying packages, endpoints, tools, output paths and reviewer responsibilities.
## 18. Round-sixteen evidence acquisition runbook decision request — 2026-12-13

> **DECISION REQUEST — NOT AN ACQUISITION OR NETWORK AUTHORIZATION**

### 18.1 Proposed execution design

- Use the exact release JSON endpoint for each approved project/version to capture file metadata, then the Integrity API endpoint for each exact selected filename to capture provenance.
- Preserve raw responses and retrieval metadata before interpretation.
- Select wheels only by parsed compatibility tags against an approved target matrix; never infer compatibility from a filename substring.
- Download only after separate approval, into quarantine, and hash retained bytes independently before archive inspection.
- Compare independent artifact digest, index digest and attestation subject digest; all must agree.
- Verify the attestation against an explicit package-specific repository/workflow/identity policy. The CLI example is not an endorsement of an unstable CLI for production use.
- Keep the evidence bundle outside public Git and bind independent review to its manifest digest.

### 18.2 API semantics to preserve

The PyPI JSON API is useful for release-file discovery, but its documentation warns that upload-time metadata may not match the uploaded file contents. The Integrity API serves provenance objects for an individual distribution file. A missing response is time-bounded evidence of no returned provenance, not proof that no attestation can ever exist.

### 18.3 Authorization still required

Before execution, obtain an attributable authorization specifying exact projects/versions/files, target matrix, approved HTTPS hosts and redirect policy, download permission, evidence destination/retention, verifier version and bootstrap method, allowed commands, primary verifier and independent reviewer. This runbook itself authorizes none of these actions.

## 19. Round-seventeen collector security architecture decision request — 2026-12-13

> **DECISION REQUEST — NOT APPROVED, NOT IMPLEMENTATION AUTHORIZATION, NOT NETWORK AUTHORIZATION**

### 19.1 Decisions requested

An attributable technical decision holder is asked to decide, against the exact
worksheet revision pinned in the implementation request:

1. Whether to adopt the four-stage separation (offline planner, bounded network
   metadata fetcher, separately authorized artifact fetcher, offline verifier)
   and an independent reviewer outside the collector trust boundary.
2. Whether to adopt the exact HTTPS host allowlist, GET-only/no-credentials policy,
   redirect-deny default, and per-hop validation if redirects are later allowed.
3. Whether the acquisition environment must enforce DNS-to-connection pinning,
   public-address checks and network-layer egress denial for private/internal/
   metadata destinations.
4. Whether to require verified TLS chain and hostname, bounded time/bytes/retries,
   strict response parsing, no extraction in the collector and quarantine-only writes.
5. Which concrete operational values to approve: connect/read/total deadlines,
   metadata/provenance/artifact byte caps, redirect hop cap, retry budget,
   concurrency/rate limit, disk quota, retention period and evidence-root location.
6. Whether to require deterministic local-fixture security tests before any
   acquisition authorization is considered.

### 19.2 Recommended default disposition

Adopt the restrictive controls in worksheet §25 as the design baseline, with
redirects denied by default and no ambient credentials/proxies. Do not approve
production use until the exact numeric resource limits, network isolation mechanism,
collector implementation digest and independent verification process are specified.

### 19.3 Explicit exclusions

This decision request does not authorize implementation, dependency resolution,
network access, DNS queries, PyPI API requests, artifact downloads, hashing,
archive inspection, verifier execution, installation, tests, CI changes, changes
to F17, or any runtime/production operation. A future execution request must bind
the exact collector build, policy digest, approved hosts, target packages/files,
limits, output directory, permitted commands, primary operator and independent
reviewer.

No response or informal preference is treated as approval. Any approval must be
attributable to the authorized role holder and identify this exact addendum revision.


## 20. Round-eighteen operational profile decision request — 2026-12-13

> **DECISION REQUEST — NOT APPROVED / NOT AN EXECUTION AUTHORIZATION**

The worksheet §26 proposes concrete initial limits for request deadlines, response
and artifact sizes, retries, concurrency, request pacing, manifest count, JSON
parser limits, evidence quota and retention. These are conservative review starting
points only; they have not been benchmarked or tested against actual PyPI responses
or package artifacts.

The authorized technical decision holder is asked to approve, reject or amend each
numeric value and to identify:
1. the exact package/file inventory to which the limits apply;
2. the named evidence custodian and retention disposition;
3. the approved network isolation and DNS-to-socket enforcement mechanism;
4. the filesystem access, backup and quota mechanism;
5. whether metadata-only capture and artifact download require separate grants;
6. the test operator and appointed independent reviewer.

**Recommendation:** retain zero redirects, GET-only/no-credentials, 5s connect,
15s read-idle, 60s metadata deadline, 300s artifact deadline, 2 MiB JSON,
5 MiB provenance, 100 MiB per artifact, at most three attempts, one request per
host at a time, 1 GiB run quota and 30-day review-based retention as proposed
defaults, subject to validation against the exact approved scope. Do not loosen
limits through runtime flags or environment variables.

No approval is inferred from this recommendation. A valid decision must identify
this exact addendum revision, disposition for each decision item, authority,
timestamp and attributable identity. No network request, download, installation,
test, implementation or F17 status change is authorized by this request.


## 21. Round-nineteen evidence-bundle decision request — 2026-12-13

Worksheet §27 proposes a versioned evidence-bundle layout, manifest envelope,
content-addressed raw objects, SHA-256 digest domains, RFC 8785 JCS canonicalization,
detached optional sealing, reproducibility levels, completeness states and acceptance
cases. An attributable decision holder must explicitly decide:

1. Whether the proposed bundle layout and manifest schema are accepted, and which
   format version/schema digest becomes normative.
2. Whether RFC 8785 JCS is the approved canonicalization profile, including the exact
   implementation/version, duplicate-key rejection and numeric/I-JSON constraints.
3. Which fields are mandatory, which source URLs/headers may be retained, and the
   approved redaction/privacy policy and custody boundary.
4. Whether SHA-256 object digests and the stated manifest/inventory digest construction
   are accepted; confirm Git SHA-1 identifiers are not evidence digests.
5. Whether detached signatures are required, optional or prohibited, and if enabled,
   the authorized signer, key custody, algorithm, certificate/identity validation,
   rotation, revocation and timestamp policy.
6. Which completeness state and verification authority are permitted to label a bundle
   complete, verified or sealed; specify independent verifier appointment and evidence.
7. Whether REAL and SYNTHETIC bundles must be physically separated and how synthetic
   fixtures are prevented from entering authoritative evidence sets.
8. Retention, immutable storage, access control, transfer/export, deletion approval and
   incident response requirements for raw evidence and manifests.

Recommended default: preserve raw bytes, use SHA-256 for content integrity, use JCS
only after approving a pinned implementation, keep seals detached and absent by default,
separate REAL and SYNTHETIC bundles, and never equate integrity with authenticity or
independent verification. These are recommendations, not decisions.

A valid disposition must identify this exact addendum revision, decision authority,
attributable identity, timestamp and each item disposition. No approval is inferred.
No bundle creation, canonicalization execution, digesting, signature operation, storage
provisioning, network acquisition, verifier implementation or test is authorized.


## 22. Round-twenty manifest and validator interface decision request — 2026-12-13

Worksheet §28 proposes the evidence manifest envelope, object and observation records,
cross-record invariants, a read-only validator interface, report format, error/exit
codes, layered validation claims and acceptance matrix. The decision holder is asked
to disposition the following independently:

1. Manifest schema version, required fields, closed-object policy, nullable/omitted
   semantics and exact schema digest once drafted.
2. Object/observation/outcome field definitions, ID uniqueness, path normalization,
   symlink/hardlink handling and treatment of undeclared files.
3. Semantic invariants and the authority permitted to assert completeness, PASS and
   SEALED states.
4. Validator input boundary, read-only behavior, output destination and deterministic
   report requirements.
5. Error-code registry, exit-code values, severity mapping and warning/failure policy.
6. Validation layer boundaries, especially which cryptographic and provenance checks
   are out of scope absent separately approved trust roots and authority.
7. Acceptance matrix and the person authorized to implement/run tests against synthetic
   fixtures after a separate authorization.

Recommended default: keep the existing approval-event schema separate; reject unknown
manifest fields; fail closed on unsafe paths, integrity mismatches and REAL/SYNTHETIC
mixing; make validator strictly offline and read-only; and distinguish structural
validity from byte integrity, authenticity, provenance and formal approval.
These are recommendations only.

No schema release, implementation, dependency installation, test, bundle acquisition,
cryptographic verification or governance state change is approved by this request.
A valid decision must be attributable and bind to this exact addendum revision.

## 23. Round-twenty-one JSON Schema design decision request — 2026-12-13

Worksheet §29 maps the proposed manifest contract to Draft 2020-12 and identifies
structural, semantic, filesystem and cryptographic boundaries. An attributable
decision holder must decide:

1. Manifest schema namespace, $id, versioning and meta-schema policy.
2. Object closure strategy (additionalProperties versus outer unevaluatedProperties)
   and permitted composition patterns.
3. Discriminator/oneOf architecture and REAL/SYNTHETIC branch restrictions.
4. Exact field nullability, size limits, timestamp policy and numeric constraints.
5. Whether format must be asserted for date-time and uri, and the accepted
   checker/dependency implementation.
6. Local-only $ref registry, schema pinning and remote-reference rejection behavior.
7. Which checks belong to schema, semantic, filesystem, digest and cryptographic layers.
8. The test cases and authorized person/environment for any later schema authoring
   and validation.

Recommended default: use closed reusable definitions, explicit discriminators,
mutually exclusive oneOf branches, strict parser rejection of duplicate keys and
non-finite numbers, local-only references, and fail-closed required format checks.
Keep identity, authenticity, file-system safety, digest recomputation and graph
invariants outside claims of schema validity. These are recommendations only.

No schema file, validator code, fixture, dependency or test is approved by this request.
No formal approval or implementation authority is inferred.

## 24. Round-twenty-two field dictionary decision request — 2026-12-13

Worksheet §30 proposes top-level, object, observation, outcome and limitation field
definitions; required/null/omission semantics; privacy labels; provisional limits;
cross-record invariants and error mapping. An attributable decision holder must decide:

1. Exact field names, types, requiredness and enum catalogs.
2. Null-versus-omission rules and legitimate UNKNOWN states.
3. Identifier syntax, media-type/source-reference policy and path representation.
4. Per-field, parser, per-object and aggregate limits.
5. Privacy classifications, redaction responsibility and diagnostic disclosure limits.
6. Cross-record uniqueness, reference, lineage and terminal-outcome rules.
7. Timestamp offset and clock-skew policy.
8. Whether E_RESOURCE_LIMIT is added and deterministic exit-code precedence.
9. Which dictionary revision becomes normative and who may author its schema.

Recommended default: no implicit nulls, no mutation/default insertion, strict bounded
inputs, stable ASCII identifiers, separate parser/filesystem/semantic/integrity checks,
and privacy-safe diagnostics. Recommendations only.

No schema, code, fixture, dependency or test is authorized by this request.


## 25. Round-twenty-three state-machine decision request — 2026-12-13

Worksheet §31 proposes lifecycle states, allowed transitions, evidence gates, result precedence and handling of missing, conflicting, expired, revoked and superseded evidence. An attributable decision holder must decide:

1. Whether the seven states and definitions are accepted.
2. Whether INCOMPLETE retries may reuse bundle_id or require a new identity.
3. Whether SEALED, INTEGRITY_FAILED and POLICY_REJECTED are terminal and immutable.
4. Evidence required for COMPLETE_UNSEALED and SEALED, including canonical seal subject.
5. PASS / PASS_WITH_WARNINGS / INCOMPLETE / FAIL / NOT_RUN precedence.
6. Expiry clock source, validity interval and behavior without trusted time.
7. Revocation issuer trust, effective-time rules and dependent-outcome reevaluation.
8. Conflict adjudication authority and supersession semantics.
9. Append-only transition record and actor identity requirements.

Recommended default: fail closed; preserve attempts and conflicting evidence; never rewrite terminal bundles; require detached verified seal for SEALED; treat missing/untrusted-time evidence as INCOMPLETE; keep approval/review/implementation governance outside bundle lifecycle. Recommendations only.

No state transition, signer appointment, trust policy, code, schema, fixture or test is approved by this request.

## 26. Round-twenty-four field/state consistency decision request — 2026-12-13

Worksheet §32 crosswalks the Round 22 manifest dictionary with the Round 23 bundle lifecycle and identifies fields needed to serialize state transitions, attempts, checks, manifest freeze, seals, revocation and supersession.

An attributable decision holder must decide:
1. Whether bundle_state is stored in a manifest snapshot or derived from an append-only lifecycle event stream.
2. Whether Option B (immutable manifest plus append-only lifecycle log) is adopted.
3. Exact distinct semantics/enums for bundle_state, outcome.state, check_result and approval_disposition.
4. Required event, attempt, check, seal, revocation and supersession fields and identifier uniqueness scopes.
5. Manifest freeze/canonicalization/digest and exact signed seal subject.
6. Concurrency/CAS, append-only protection and rollback/recovery rules.
7. REAL/SYNTHETIC propagation across referenced objects and bundles.
8. Expiry/revocation mapping to INCOMPLETE, POLICY_REJECTED or other defined outcomes.

Recommended default: immutable manifest plus separately referenced append-only lifecycle/check records; never conflate bundle lifecycle with individual outcome or governance approval; fail closed when required references or trusted time are absent. Recommendations only.

No schema drafting, code, fixture, test, installation, execution or implementation authority is approved.

## 27. Round-twenty-five pre-schema architecture decision request — 2026-12-13

Worksheet §33 proposes an illustrative object model separating immutable manifest, append-only attempt/transition events, immutable check reports, detached seal envelope and immutable evidence objects. It recommends Round 24 Option B but does not adopt it.

An attributable decision holder must decide:
1. Whether Option B is the authoritative storage model and transition log the source of current bundle state.
2. Whether the proposed object boundaries and separate manifest/event/check/seal schemas are accepted.
3. Exact manifest and event field dictionaries, requiredness, enum domains and identifier scopes.
4. Event ordering, concurrency/CAS, append-only and anti-rollback semantics.
5. Manifest freeze point, canonicalization/digest profile and seal subject.
6. Whether and how seal, trust-root and revocation policy will be defined and governed.
7. Schema ownership, stable `$id`, versioning, compatibility and local-reference policy.

Recommended direction: immutable manifest plus append-only lifecycle events and immutable check reports; derive bundle state from validated event history; keep cryptographic, filesystem and external trust checks outside JSON Schema. Recommendations only.

No formal schema, implementation, test, dependency or execution is authorized by this request.


## 28. Round-twenty-six field contract decision request — 2026-12-13

Worksheet §34 proposes scalar conventions and field contracts for the immutable manifest, object descriptors, attempt/transition events, check reports, seal envelopes and revocation/supersession observations. It distinguishes JSON Schema-local constraints from semantic/runtime checks.

An attributable decision holder must decide the eleven blockers in §34.9, and specifically approve/revise: identifier syntax and uniqueness scopes; exact subject/outcome/observation/limitation/role enums; event envelope design; requiredness/nullability; URI/media-type policy; digest/canonicalization; time and revocation rules; seal/trust profile; evidence-class closure; quotas; schema identity/versioning/format assertions.

Recommended default: reject unknown fields; disallow null unless explicitly specified; preserve empty-array semantics; use explicit unknown states; never coerce or mutate input; keep filesystem, digest, state-machine, time, trust and signature checks outside JSON Schema. Recommendations only.

No formal schema artifact or implementation is approved by this request.


## 29. Round-twenty-seven defect review decision request — 2026-12-13

Worksheet §35 identifies fourteen design ambiguities: four BLOCKER, seven HIGH and three MEDIUM. The critical decisions are disjoint semantics for check_result/outcome.state/bundle_state/current_assessment; immutable historical PASS versus later adverse observations; transitive REAL/SYNTHETIC closure; and identifier namespace/uniqueness scopes.

Recommended interim rules: fail closed; no network dereferencing; immutable reports; append-only adverse observations; no cross-class evidence references; typed digest references; and no PASS when a mandatory check is NOT_RUN or unresolved. These are recommendations only and do not constitute formal approval.

An attributable decision holder must resolve the blockers before a formal schema is authored. This addendum does not approve a schema, implementation, test run or dependency installation.


## 30. Round-twenty-eight disposition matrix and decision packet request — 2026-12-13

Worksheet §36 maps D27-01..D27-14 to recommended dispositions, authority classes (A/T/I/R), required attributable evidence, acceptance criteria and dependency order. Recommended sequence is to resolve semantic domains, evidence-class closure, identifier scope and temporal model before formal schema authoring.

All fourteen findings remain OPEN / PROPOSED. No recommendation is deemed accepted. For A-class decisions, a decision packet must bind the accountable person's identity/authority, exact document revision, explicit disposition, rationale/conditions, effective time and attributable evidence. A repository account/comment alone does not prove real-world identity or delegated authority. Technical specification, implementation authorization and independent review are separate gates.


## 31. Round-twenty-nine readiness audit result and evidence request — 2026-12-13

Worksheet §37 concludes formal Schema readiness is NOT READY. Design preparation is sufficient to assemble a decision packet, but D27-01..D27-14 remain OPEN / PROPOSED and no attributable decision packets, technical-owner acceptance, reviewer appointment/acceptance, independent review report or implementation authorization are evidenced in the reviewed records.

The recommended next action is not further speculative schema drafting: assemble the decision packet for the accountable decision holder and obtain attributable decisions on the policy blockers. The acyclic dependency order and permitted documentation-only work are recorded in §37. This is an audit conclusion, not a formal approval or closure of any finding.


## 32. Round-thirty decision evidence package — completion and authority requirements

Worksheet §38 supplies blank templates for: (1) decision-holder identity/authority attestation; (2) technical owner appointment and acceptance; (3) fourteen individually attributable D27 decisions; (4) independent reviewer appointment, acceptance and conflict declaration; (5) exact-revision technical approval; (6) revision/digest manifest; and (7) separately bounded implementation authorization.

These are blank templates, not records of actual persons or decisions. Sensitive identity evidence must remain in an approved restricted system; repository copies should contain only permitted redacted references and verifiable evidence digests. A repository handle/comment is not proof of legal identity, delegated authority or signature. No appointment, approval, review or implementation authorization is inferred.

The recommended next action is for the real accountable authority to complete and sign the relevant records, then have evidence independently verified before any status transition.


## 33. Round-thirty-one template completeness audit and correction request — 2026-12-13

Worksheet §39 audits the seven template groups and identifies twelve gaps (EPA-01..EPA-12): fourteen individually instantiated D27 records; explicit authority/delegation chain; technical-owner competence and conflict fields; reviewer conflict matrix; approval scope/conditions/supersession; evidence-object provenance and chain of custody; attributable-signature verification; explicit implementation grant state and command-level scope; package-level immutable digest binding; append-only status events; privacy/custody controls; and a consolidated fail-closed acceptance gate.

The current templates are suitable only for preliminary discussion and are NOT READY for binding approval collection without refinement. D27-01..14 remain OPEN / PROPOSED. No identity or authority is verified, no owner/reviewer is appointed or accepted, no independent review is performed, no technical approval is granted and no implementation authorization is granted. EPA findings are audit observations, not formal decisions or policy.


## 34. Round-thirty-two operational decision packet annex and gate matrix

Worksheet §40 adds fourteen separately instantiated D27 decision forms; authority/delegation chain fields; technical-owner competence and acceptance; an independent-reviewer relationship/conflict matrix; evidence-object provenance and chain-of-custody records; organization-approved attribution/signature verification fields; immutable package-manifest rules; explicit implementation authorization states and command-level scope; and a consolidated nine-gate fail-closed matrix.

This is a blank template annex, not a decision, evidence packet or policy adoption. D27-01..14 remain OPEN / PROPOSED. No identity, authority or signature was verified; no owner or reviewer appointed/accepted; no independent review or formal technical approval performed; no implementation grant issued. Missing or unverifiable evidence remains NOT PASS. F17 remains unchanged.


## 35. Round-thirty-three final structural audit and handoff index

Worksheet §41 confirms fourteen individual D27 form entries and reviews A/T/I/R separation, the nine-gate fail-closed matrix, evidence/package revision structure, signature and revocation prerequisites, and the real-participant handoff sequence. The forms still require exact source excerpts and dependency links from frozen §§35–36 before signature. Gate enforcement is documented but not implemented or tested. No approved signature/trust policy or actual evidence package exists.

Outcome: D27-01..14 remain OPEN / PROPOSED; formal schema approval NOT READY; technical owner and reviewer not appointed/accepted; independent review NOT PERFORMED; implementation authorization NOT GRANTED; F17 unchanged. This is a documentation audit, not an approval or independent review.


## 36. Round-thirty-four controlled evidence intake and handoff manifest

Worksheet §42 defines a redacted public index, role-specific evidence intake contracts for authority, D27 decisions, technical owner, reviewer appointment, independent review, formal approval, implementation grant and custody verification. It distinguishes Git blob SHA-1 revision references from evidence-object digests and package seals. Mandatory missing, conflicting, expired or unverifiable fields result in quarantine or rejection; no downstream gate advances.

This is an intake procedure template only. No evidence, identity, authority, signature, appointment, approval or review was received or verified. D27-01..14 remain OPEN / PROPOSED; formal technical approval pending evidence; independent reviewer not appointed; independent review not performed; implementation authorization not granted; F17 unchanged.

## 37. Round-thirty-five role-specific submission forms

Worksheet §43 provides blank, separately attributable forms for: A identity/authority (A-01); fourteen individual D27 dispositions (A-02); technical owner appointment and acceptance (T-01); independent reviewer appointment and acceptance (R-01); independent review report (R-02); formal technical approval (TA-01); separate implementation authorization (IA-01); and evidence custody receipt (C-01). It defines a strict submission sequence and restricted handling for sensitive originals.

All forms remain blank. No real identity, authority, appointment, decision, signature, evidence, review or grant is asserted. D27-01..14 remain OPEN / PROPOSED; formal technical approval pending evidence; reviewer not appointed; independent review not performed; implementation authorization not granted; F17 unchanged.

## 38. Round-thirty-six D27 source-traceability audit disposition — 2026-12-13

Worksheet §44 cross-checks the actual §35 defect register and §36 disposition matrix against the fourteen §40 decision forms and the §41/§43 handoff requirements. All fourteen forms exist and their severity and broad authority/acceptance categories align at the category level. The forms still abbreviate source language and leave per-item dependency fields unpopulated; §36 supplies grouped ordering rather than a complete per-finding dependency graph.

Audit result: D27-01..D27-14 are each **PARTIAL**, each requires **SOURCE_TEXT_REQUIRED**, and each is **NOT_SIGNABLE** on the present packet. No category-level material contradiction was confirmed. D27-08 needs clarification that T owns/authors the technical specification while A supplies accountable approval; “A + T” must not blur those distinct functions. Before signatures, attach verbatim source text, exact revision, explicit dependency IDs/rationale, and a common frozen package manifest/digest.

This is a documentation-only consistency audit, not a decision or approval. All D27 findings remain OPEN / PROPOSED; technical approval remains OPEN / PENDING EVIDENCE; reviewer NOT APPOINTED; independent review NOT PERFORMED; implementation authorization NOT GRANTED; F17 unchanged.


## 39. Round-thirty-seven dependency-graph and signing-package audit — 2026-12-13

Worksheet §45 indexes the §35.2 source wording and §36.2 proposed resolutions for all fourteen D27 findings, and preserves the only source-supported dependency structure: the ordered resolution groups G1 (D27-01..04) → G2 (D27-05..09) → G3 (D27-10..11) → G4 (D27-12..14) → G5 (formal schema/conformance proposal).

The source does not define item-level predecessor edges, intra-group order or concurrency. Therefore the item-level graph is **NOT ASSESSABLE — EDGE DATA INCOMPLETE**; no technical dependencies have been invented. The group chain itself contains no cycle. The signing-package checklist is **NOT READY TO FREEZE**: approved item edges, completed A-02 decisions, verified A-01 authority, T/R appointments, independent review, custody evidence, common manifest/digest and TA-01 are absent.

No package digest was calculated. Git blob SHAs remain document revision identifiers only. D27 remains OPEN / PROPOSED; technical approval OPEN / PENDING EVIDENCE; reviewer NOT APPOINTED; independent review NOT PERFORMED; implementation authorization NOT GRANTED; F17 unchanged. Documentation-only audit; no implementation, tests, dependency operations or status transition.
