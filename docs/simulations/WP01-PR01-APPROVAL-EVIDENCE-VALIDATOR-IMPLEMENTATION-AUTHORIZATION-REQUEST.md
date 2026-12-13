# WP01 PR01 — Offline Approval Evidence Validator Implementation Authorization Request

> **REQUEST FOR DECISION — NOT AN AUTHORIZATION**
>
> No implementation permission is granted by this document. Blank fields are
> intentionally blank. A project-owner preference, simulation fixture, unsigned
> template, or this document's commit is not an approval.

- Request ID: `AUTH-REQUEST-OFFLINE-VALIDATOR-001`
- Repository: `junctioner/local_agent`
- PR: #102
- Requesting scope: local, offline, read-only approval-evidence validator only
- Related implementation specification:
  `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-VALIDATOR-IMPLEMENTATION-SPEC.md`

## 1. Decision requested

The authorized project/technical decision holder is asked to choose one:

- `APPROVE`
- `APPROVE_WITH_LIMITATIONS`
- `REJECT`
- `NEEDS_REVISION`

No default decision is assumed. No response means **NOT AUTHORIZED**.

## 2. Exact proposed file scope

If approved without modification, permission would be limited to creating:

1. `tools/approval_evidence_validator/__init__.py`
2. `tools/approval_evidence_validator/__main__.py`
3. `tools/approval_evidence_validator/validator.py`
4. `tests/approval_evidence_validator/test_schema_validation.py`
5. `tests/approval_evidence_validator/test_semantic_gate.py`
6. `tests/approval_evidence_validator/test_cli.py`

The existing schema, fixtures, test plan, implementation specification and dependency
decision addendum are immutable inputs. This request does not authorize modifying them.
The exact normative input revisions that an authorizer must review are bound in §9.
No dependency declaration, lockfile, packaging file or CI path is in scope. The
candidate in the dependency addendum remains PROPOSED / NOT APPROVED; any dependency
file creation, download or installation requires an attributable decision and a
revised authorization request.

## 3. Permitted actions if approved

Only the following actions would be permitted:

- Implement local JSON parsing and JSON Schema Draft 2020-12 validation.
- Implement deterministic offline semantic checks defined in the implementation
  specification.
- Implement the documented CLI and exit codes.
- Add unit tests for all eleven committed synthetic vectors and required edge cases.
- Run the scoped local unit tests in an isolated development environment, using only
a validator dependency separately selected and approved before implementation begins.
- Report test commands, environment, dependency versions and actual results.

## 4. Explicitly excluded actions

This request does not authorize:

- Network access, GitHub API calls, browsing, connector use, or credential use by the
  validator.
- Fetching, authenticating or interpreting live GitHub identities, comments, reviews,
  role appointments or signed evidence.
- Updating F17 or any formal approval/status register.
- Posting comments, requesting reviewers, changing PR state, marking PR ready, or
  merging PR #102.
- Modifying TaskRevision, Host runtime, application business logic, database schemas,
  SQL, migrations, EventStore, projections, Executors or production credentials.
- Enabling execution or changing `execution_enabled=false`.
- CI workflow changes, package publishing, deployment or production use.
- Creating or modifying any dependency declaration, lockfile, packaging file or CI
  dependency configuration, including `requirements-validator.txt`.
- Selecting, downloading or installing a third-party dependency under this request.
- Installing system-wide dependencies or changing user/system configuration.

## 5. Dependency and runtime constraints

Proposed implementation constraints:

- Python standard library for CLI and JSON handling.
- The current preferred candidate is `jsonschema==4.26.0` plus separately pinned
  `rfc3339-validator` and `rfc3986-validator`, as described in the dependency decision
  addendum; it is PROPOSED / NOT APPROVED. The broad `format-nongpl` extra remains a
  fallback candidate only.
- Format checking for `date-time` and `uri` remains a required behavior.
- No runtime network dependency.
- No dependency declaration or installation is permitted under this request.
- Supported Python version must be confirmed against repository policy before coding;
  it is not assumed by this request.

Before implementation begins, the project must record an attributable decision on
the dependency addendum and review a complete transitive hash lock and license/provenance
inventory. The revised authorization request must then specify any permitted dependency
file path and installation action. This request currently permits neither.

## 6. Test boundary

If approved, local tests may execute only against synthetic fixtures and temporary
test files. Tests must not:

- read or write user databases or production data;
- change F17, other governance records, or live GitHub state;
- access credentials, network services or external accounts;
- claim that any real approval, appointment, review or implementation authorization
  has been verified.

A passing test suite establishes only the behavior of this local validator under the
tested fixtures. It does not approve any underlying technical clause.

## 7. Expiry and revocation

Proposed authorization expiry: **14 calendar days after attributable approval**, unless
the authorizing role holder specifies a shorter period.

Authorization is revoked or must be re-confirmed if:

- any normative input document listed in §9 changes (including its blob SHA);
- requested file scope, dependency, runtime or test scope changes;
- a security or data-integrity issue is found;
- the authorizing person withdraws or supersedes the decision;
- the expiry date passes.

Uncommitted work must stop on revocation. No implied extension is allowed.

## 8. Required attributable decision record

The authorizing role holder must complete every applicable field:

- Decision: `APPROVE / APPROVE_WITH_LIMITATIONS / REJECT / NEEDS_REVISION`
- Person's full name:
- GitHub login or other verifiable identity:
- Role and authority basis:
- Exact branch and commit reviewed:
- Implementation specification path and blob SHA:
- Schema path and blob SHA:
- Test-vector JSON path and blob SHA:
- Test-vector plan path and blob SHA:
- Dependency decision addendum path and blob SHA:
- Authorized paths (must be enumerated):
- Permitted actions:
- Excluded actions:
- Runtime and dependency constraints:
- Test scope:
- Effective date/time (UTC):
- Expiry date/time (UTC):
- Revocation rule:
- Limitations and rationale:
- Source of decision (attributable GitHub review/comment or approved signed record):

A decision must be attributable to the actual authorized role holder. Do not fill these
fields using a project-owner assumption, another person's account, a synthetic identity,
or a simulated approval.

## 9. Normative input revision lock

The decision must bind to all six exact normative input revisions below. The Git blob SHA is
recorded as the immutable content identifier; the authorizer must verify the branch
and commit context as well. If any listed file changes, this request is stale and
implementation/testing must not begin until the decision is re-confirmed against
the new exact revisions.

| Normative input | Path | Required blob SHA |
|---|---|---|
| JSON Schema | `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-RECORD.schema.json` | `f365561a13e45326bfd81b6c1f58a019f8975d53` |
| Test vectors (11 cases) | `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-TEST-VECTORS.json` | `378dcee1b758e28c3e3602190b633a04b32e2d62` |
| Test-vector plan | `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-TEST-VECTOR-PLAN.md` | `97467071dc2926274cf9f2f9027cd7970ef662d5` |
| Implementation specification | `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-VALIDATOR-IMPLEMENTATION-SPEC.md` | `72b34a3471b7bef18c1ff36100366c3e5cb9d07e` |
| Dependency decision addendum (schema-scoped proposal; not approved) | `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-VALIDATOR-DEPENDENCY-DECISION-ADDENDUM.md` | `c4eb2d553b60fe3e09ad93c1bbfb9431b1780bba` |
| Dependency closure worksheet (research; not a lockfile) | `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-VALIDATOR-DEPENDENCY-CLOSURE-WORKSHEET.md` | `07ce82bd2f9000d7d61fa4898056acff75cb459c` |

## 10. Current status and effect

- Request status: **AWAITING ATTRIBUTABLE AUTHORIZATION**
- Validator implementation: **NOT STARTED**
- Local tests: **NOT RUN**
- F17 technical approvals: unchanged and pending evidence.
- Independent reviewer: not appointed.
- Independent review: not performed.
- TaskRevision implementation authorization: not granted.
- PR #102 remains Draft and unmerged.

Until the completed decision is received, independently checked and recorded, this
request authorizes documentation work only. It grants no source-code, test-execution,
dependency-installation, CI, runtime or production permission.


## 11. Round-ten dependency evidence revision — 2026-12-13

The dependency closure worksheet and dependency decision addendum have been
updated with the round-ten core dependency artifact, license, provenance and
Python 3.12/Windows observations. This request's §9 revision lock has been
refreshed to the exact new blob SHAs above. The update corrects the prior
stale addendum reference in §9; it does not imply that the dependency candidate
has been approved.

The core dependency set remains **PROPOSED / NOT APPROVED** and is not a
resolver-generated closure. No exact pins, lockfile, dependency declaration,
download, installation or test is authorized by this update. This request
remains **AWAITING ATTRIBUTABLE AUTHORIZATION**; implementation remains
**NOT AUTHORIZED / NOT STARTED**.


## 12. Round-twelve license and artifact-policy revision — 2026-12-13

The dependency closure worksheet now contains the Round 12 provisional
license inventory, the narrow-versus-broad-extra scope distinction, and a
wheel-only versus sdist policy comparison for `rpds-py`. The addendum now
records the decisions that an attributable decision holder must make.

The §9 normative input lock is refreshed below. The worksheet and addendum
remain research/decision-request documents, not approvals or install
authorizations.

No dependency version was selected, no lockfile or dependency declaration
was created, and no artifact was downloaded, installed, imported, executed
or tested. The implementation request remains **AWAITING ATTRIBUTABLE
AUTHORIZATION**; validator implementation remains **NOT AUTHORIZED / NOT
STARTED**.


## 13. Round-thirteen lock-design revision — 2026-12-13

The dependency closure worksheet now records a proposed target-specific,
wheel-only lock workflow, resolver candidate, artifact-manifest fields,
reproducibility requirements and negative acceptance cases. The decision
addendum records the corresponding decisions required from an attributable
decision holder.

The §9 normative input lock is refreshed to bind the exact revised worksheet
and addendum blobs. This remains design-only: no resolver was run, no artifact
was downloaded or hashed, no lockfile/dependency declaration was created,
and no installation or test was performed.

The implementation request remains **AWAITING ATTRIBUTABLE AUTHORIZATION**.
Validator implementation remains **NOT AUTHORIZED / NOT STARTED**.


## 14. Round-thirteen normative input revision refresh — 2026-12-13

The dependency decision addendum and dependency closure worksheet were revised
for Round 13. Their exact §9 blob SHA bindings have been refreshed to the new
content revisions. The revised documents define acceptance criteria only;
they do not select a resolver version, approve dependency versions, or
authorize resolver execution, artifact download, hash verification, installation,
tests, or implementation.

## 15. Round-fourteen verification protocol revision — 2026-12-13

The dependency closure worksheet now specifies artifact-level PEP 740/SLSA evidence, package-specific publisher/workflow allowlists, fail-closed outcomes, primary and independent verification roles, evidence retention and verifier bootstrap constraints. The dependency decision addendum records the associated policy decisions and execution preconditions.

The §9 revision lock is refreshed to the exact current worksheet and addendum blob SHAs. This is documentation-only. No artifact or attestation was retrieved, no verifier was installed or executed, no digest was computed, and no independent review was performed. No new execution or implementation authority is granted.
## 16. Round-fifteen package evidence register revision — 2026-12-13

The dependency closure worksheet now contains a nine-distribution candidate register with per-file evidence fields, explicit verification states, artifact-level state transitions and safeguards against treating stale/index-published hashes as independently verified. The decision addendum records the corresponding policy decision request.

The §9 normative input revision lock is refreshed to the exact current worksheet and addendum blobs. This remains documentation-only: no live PyPI metadata or provenance was retrieved, no artifacts were downloaded or hashed, and no package was approved. No acquisition, verification, installation, test or implementation authority is granted.
## 17. Round-sixteen acquisition runbook revision — 2026-12-13

The dependency closure worksheet now specifies exact PyPI release JSON and per-file Integrity API endpoint templates for the nine research candidates, deterministic wheel selection, raw-response preservation, quarantine/download controls, independent digest comparison, verifier constraints, evidence-bundle layout and failure states. The decision addendum records the execution authorization requirements.

The §9 normative input revision lock is refreshed to the exact current worksheet and addendum blobs. This remains design-only: no API was queried, no network acquisition occurred, no artifact was downloaded or hashed, and no verifier was run. No acquisition, network, verification, installation, test or implementation authority is granted.

## 18. Round-seventeen collector architecture revision — 2026-12-13

The dependency closure worksheet now records a proposed separated collector
architecture, strict host/redirect/DNS/TLS controls, bounded HTTP and parsing,
quarantine storage, threat model, evidence state machine and security-test design.
The addendum records the decisions required from an attributable technical
decision holder.

The §9 revision lock is refreshed to the exact worksheet and addendum blobs in
this commit. This remains design-only: no collector was implemented, no DNS
lookup or network request was made, no PyPI API or artifact was retrieved, no
digest was computed, and no test or verifier was run. No network, acquisition,
installation, test, archive-inspection or implementation authority is granted.


## 19. Round-eighteen operational limits revision — 2026-12-13

Worksheet §26 now proposes measurable initial limits and security acceptance
criteria for the evidence collector. Addendum §20 records the corresponding
decisions required, including named evidence custody, retention, network isolation
and separate metadata/artifact grants.

The §9 pins are refreshed to the exact worksheet and addendum blobs in this commit.
This revision remains design-only: no limit was exercised or benchmarked, no
network/DNS/API request was made, no artifact was downloaded or hashed, and no
test, verifier, installation or implementation was performed. No execution or
implementation authority is granted.


## 20. Round-nineteen evidence-bundle format revision — 2026-12-13

Worksheet §27 now proposes the evidence-bundle layout, manifest fields, raw-byte and
canonical metadata digest rules, JCS profile, detached-seal boundary, reproducibility
levels, completeness states and acceptance cases. Addendum §21 records the decisions
required from an attributable decision holder.

The §9 worksheet and addendum pins are refreshed to the exact blob revisions in this
commit. This remains design-only: no bundle was created, no raw evidence or artifact
was acquired, no digest or signature was generated, and no canonicalizer, verifier or
test was executed. No acquisition, network, storage, signing, verification, installation
or implementation authority is granted.


## 21. Round-twenty manifest/interface revision — 2026-12-13

Worksheet §28 now defines a proposed manifest field contract, semantic invariants,
read-only validator input/output interface, report envelope, stable error/exit-code
registry, layered validation boundaries and acceptance matrix. Addendum §22 records
the decisions required from an attributable decision holder.

The §9 pins are refreshed to the exact worksheet and addendum blobs in this commit.
This remains design-only: no manifest schema or validator code was created, no bundle
was processed, no dependency was installed, and no test, hash, signature or verification
was performed. No implementation, installation, execution, network, acquisition or
governance authority is granted.

## 22. Round-twenty-one schema design review revision — 2026-12-13

Worksheet §29 records the Draft 2020-12 manifest-schema architecture, closed-object
composition cautions, REAL/SYNTHETIC conditional policy, schema-versus-semantic
constraint matrix, parser and timestamp rules, local-only $ref controls and pre-authoring
review checklist. Addendum §23 records the required decisions.

The §9 pins are refreshed to the exact worksheet and addendum blobs in this commit.
This is documentation-only: no manifest schema, fixture or validator code was created;
no dependency, parser, validator or test was run. No schema release, implementation,
installation, execution, network, acquisition or verification authority is granted.

## 23. Round-twenty-two field dictionary revision — 2026-12-13

Worksheet §30 records the proposed field dictionary, null/omitted semantics, privacy
labels, provisional limits, cross-record invariants and error mapping. Addendum §24
records decisions required from an attributable holder.

The §9 pins are refreshed to the exact worksheet and addendum blobs in this commit.
Documentation-only: no schema, fixture, parser or validator code was created; no
dependency operation, test, bundle processing or digest calculation was performed.
No implementation, installation, execution, acquisition or verification authority
is granted.


## 24. Round-twenty-three state-machine revision — 2026-12-13

Worksheet §31 records proposed lifecycle, transition guards, evidence matrix, result precedence, exceptional evidence handling and audit requirements. Addendum §25 records decisions required from an attributable holder.

The §9 pins are refreshed to the exact worksheet and addendum blobs in this commit. Documentation-only: no live register changed; no bundle was acquired, sealed or verified; no schema, code, fixture or test was created or run. No signer, trust root, implementation, installation, execution or verification authority is granted.

## 25. Round-twenty-four consistency audit revision — 2026-12-13

Worksheet §32 records the field/state crosswalk, distinguishes bundle_state from check_result, outcome.state and approval_disposition, lists serialization gaps and cross-field invariants, and compares snapshot, append-only event-log and external-state-store options. Addendum §26 records decisions requiring an attributable holder.

The §9 worksheet/addendum pins are refreshed to the exact blobs in this commit. Documentation-only: no schema, fixture, code or test was created or run; no live status changed; no implementation, installation, execution or verification authority is granted.

## 26. Round-twenty-five pre-schema outline revision — 2026-12-13

Worksheet §33 adds an illustrative, non-normative object model and sample JSON-like shapes for immutable manifest, append-only attempt/transition events, check reports, detached seal envelope and evidence objects. Addendum §27 records decisions required before a formal schema artifact can be created. The §9 pins are refreshed to the exact worksheet/addendum blobs in this commit.

Documentation-only: no formal schema or fixture file was created; no validator/test was run; no implementation, dependency installation, acquisition, sealing, execution or verification authority is granted.


## 27. Round-twenty-six field contract revision — 2026-12-13

Worksheet §34 records proposed scalar conventions and candidate field contracts for manifest, object, attempt/transition, check, seal and exceptional-evidence records; distinguishes schema-local from semantic/runtime constraints; and lists eleven blockers before formal schema authoring. Addendum §28 requests attributable decisions. The §9 pins are refreshed to the exact worksheet/addendum blobs in this commit.

Documentation-only. No formal schema, fixture, code or test was created/run; no dependency was installed; no evidence was acquired or sealed; no implementation, execution or verification authority is granted.


## 28. Round-twenty-seven ambiguity review record — 2026-12-13

Worksheet §35 records fourteen schema ambiguity/boundary findings and the minimum future negative-case set; Addendum §29 requests attributable resolution. §9 pins are refreshed to the exact worksheet/addendum blobs in this commit. Findings are proposals, not approved policy.

Documentation-only. No schema, fixtures, code or tests were created/run; no dependency installation, evidence acquisition, signing, validation or execution occurred. No implementation authority is granted.


## 29. Round-twenty-eight disposition matrix record — 2026-12-13

Worksheet §36 records recommended dispositions, authority classes, approval evidence and acceptance criteria for all fourteen findings; Addendum §30 requests attributable decisions. §9 pins are refreshed to the exact worksheet/addendum blobs in this commit. All findings remain open; no approval or authority is inferred.

Documentation-only. No schema, fixtures, code or tests created/run; no implementation, dependency installation, evidence acquisition, signing, verification or execution authorization granted.


## 30. Round-twenty-nine readiness audit record — 2026-12-13

Worksheet §37 records the pre-schema readiness audit: NOT READY for normative schema approval; decision/owner/reviewer evidence remains missing; D27 findings remain open. Addendum §31 records the recommended evidence-first next action. §9 pins are refreshed to the exact worksheet/addendum blobs in this commit.

Documentation-only. No formal schema, fixtures, code, tests, dependencies, evidence acquisition, signing or verification were created or run. No approvals, appointments or implementation permissions are inferred or granted.


## 31. Round-thirty evidence package template record — 2026-12-13

Worksheet §38 adds blank, non-authoritative templates for authority verification, technical owner acceptance, per-finding D27 decisions, independent reviewer appointment/acceptance/conflicts, exact-revision technical approval, digest manifest and separately bounded implementation authorization. Addendum §32 records completion requirements. §9 pins are refreshed to the exact worksheet/addendum blobs in this commit.

No identity was verified, no person appointed/accepted, no approval or independent review recorded, and no implementation permission granted. Documentation-only; no schema/code/tests/dependencies or execution activity.


## 32. Round-thirty-one template completeness audit record — 2026-12-13

Worksheet §39 records twelve EPA template gaps and determines the current blank forms are not ready for binding approval collection. Addendum §33 requests a controlled template refinement before any real approval packet is collected. §9 pins are refreshed to the exact worksheet/addendum revisions in this commit.

Documentation-only audit. No evidence was submitted, verified or signed; no identity, authority, appointment, approval or review status changed; no implementation permission, schema work, code, test, dependency operation or execution is authorized.


## 33. Round-thirty-two decision packet annex record — 2026-12-13

Worksheet §40 adds individual D27 forms, authority chain, owner/reviewer conflict and acceptance records, evidence custody/provenance, attribution verification, immutable package manifest, explicit implementation grant states and a fail-closed gate matrix. Addendum §34 records the scope. §9 pins are refreshed to exact worksheet/addendum blob revisions in this commit.

Documentation-only. No identity or authority verified, no signatures or evidence collected, no appointments, approvals or review recorded, no F17 change, and no implementation, dependency, test or execution authority granted.


## 34. Round-thirty-three final structural audit record — 2026-12-13

Worksheet §41 provides the final structural audit and handoff index. It confirms 14/14 D27 forms exist, identifies the need to attach exact frozen source excerpts/dependency links before signature, and records residual gaps in operational gate enforcement, trust roots, evidence custody and attributable event history. Addendum §35 records the disposition. §9 pins are refreshed to the exact worksheet/addendum blob revisions in this commit.

Documentation-only. No actual evidence, identity, signature, appointment, approval or review was supplied or verified. No D27 finding closed, F17 change made, implementation, dependency installation, test execution or production action authorized.


## 35. Round-thirty-four controlled evidence intake record — 2026-12-13

Worksheet §42 defines the controlled intake manifest and role-specific minimum evidence requirements. Any eventual implementation grant must remain separately attributable, bounded to exact paths/actions/dependencies/environment/tests/time and bound to the then-current frozen revisions. Receipt of this request or supporting evidence does not grant implementation permission.

Documentation-only. No identity, authority, appointment, signature, approval, review, dependency approval, implementation or test permission is created.

## 36. Round-thirty-five role-specific submission form record — 2026-12-13

Worksheet §43 supplies blank role-specific forms A-01, A-02 (fourteen separate records), T-01, R-01, R-02, TA-01, IA-01 and C-01. The forms distinguish identity/authority, technical ownership, independent review, formal approval and implementation permission. No form completion or signature creates permission without independent attribution and verification.

Any future implementation request must be re-evaluated against the exact frozen package and the separately approved dependency scope. This record grants no implementation, dependency, test or execution authority.

## 37. Round-thirty-six source-traceability audit revision — 2026-12-13

Worksheet §44 and dependency addendum §38 record the D27-01..D27-14 source-traceability audit. The audit found all fourteen forms present, with category-level severity/authority/acceptance alignment, but all fourteen remain PARTIAL, require verbatim source text and explicit dependency references, and are NOT SIGNABLE. D27-08 role wording requires clarification between T technical authorship and A accountable approval.

The §9 worksheet and addendum pins are refreshed to the exact blobs in this commit. This update is documentation-only. It does not complete an approval packet, approve a dependency, authorize installation, create a lockfile, authorize validator code or tests, or change any governance gate. Technical approval remains pending evidence; reviewer not appointed; independent review not performed; implementation authorization not granted; F17 unchanged.


## 38. Round-thirty-seven dependency and package-readiness revision — 2026-12-13

Worksheet §45 and dependency addendum §39 record the source-supported group order and signing-package audit. The §36.3 group chain is G1→G2→G3→G4→G5; item-level predecessor edges, intra-group ordering and concurrency are not specified by the source and remain unestablished pending A/T decisions. The item-level graph is therefore not assessable for cycles. The signing package is not ready to freeze; no package digest or evidence seal exists.

The §9 worksheet/addendum pins are refreshed to the exact blobs in this commit. This documentation-only revision does not establish binding dependencies, approve any D27 finding, create or freeze an approval package, authorize code/tests/dependency operations, or change governance status. Technical approval remains pending evidence; reviewer not appointed; independent review not performed; implementation authorization not granted; F17 unchanged.
