# PR01-E AUTH-26 — Evidence Verification Profile and Status Transition Audit

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: design-only review; A26-01 through A26-08 approved (all B); per-type profile details remain open
- Date: 2026-12-11
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Scope: Evidence verification profile assignment, verification dimensions, manifest status semantics and status transitions
- Safety: no implementation; `execution_enabled=false`; all executors remain disabled

## 1. Purpose and result

AUTH-26 continues AUTH-24's approved direction A24-06 (per-EvidenceType profile/check assignment; no universal `evidence_v1`) by identifying the concrete owner decisions still needed. It does not assign a profile, define an unapproved check, create a ReasonCode, or authorize runtime behavior.

The current authority establishes four manifest status values:
- `verified`
- `unverified`
- `failed`
- `not_applicable`

It also establishes that:
- Host-computed digest/length must be based on actual bytes received, not caller-supplied claims.
- `evidence.digest_verified@1` is a SHA-256 byte/digest consistency fact.
- If bytes are unavailable, digest syntax may be checked, but no digest-verified event and no `verified` status may be produced.
- Digest consistency does not establish source trust, content safety, authorization, execution truth or task success.
- Source trust is independent; imported, Mock, user-interaction and ChatGPT DOM provenance must not be upgraded by digest/schema success.
- The current WP07 boundary is metadata-only: `evidence.storage_ref=NULL`; no binary Evidence store or writer is introduced.

The current authority does **not** define per-type profile assignments, exact Evidence checks, whether any type may use `not_applicable`, or permitted status transitions. These remain unresolved and fail-closed.

## 2. Normative authority reviewed

1. `docs/M2.7.3-AUDIT-STATE-EVIDENCE-DESIGN.md`:
   - §5.2.1 Evidence event catalog: registration, digest verification, source-untrusted and conflict events are separate facts.
   - §8.2 EvidenceManifest metadata includes `verification_status` with the four values above.
   - §10–11: privacy, integrity and evidence-handling constraints.
2. `docs/M2.10.12-WP07-RESULT-V2-EVIDENCE-PIPELINE-DESIGN.md`:
   - Result receipt, normalization and verification are distinct.
   - Result verification profiles/checks are Result-specific and cannot be copied to Evidence.
   - Digest and provenance are independent dimensions; Mock and imported provenance remain explicit.
   - Metadata-only storage boundary remains in force.
3. `docs/PR01-E-AUTH-24-EVIDENCE-CATALOG-V1-PER-TYPE-AUTHORITY-AUDIT.md`:
   - §7 / §9.4 and A24-06: no EvidenceType currently has an assigned profile; `evidence_v1` is not a universal default.
   - A24-09: only exact PR01-B ReasonCodes valid for the owning event may be reused.
   - A24-10/A24-11: metadata-only boundary and exact three-field `evidence.registered@1` payload.
   - A24-12: every subsequently approved combination requires positive, negative and boundary fixtures.
4. `docs/PR01-E-AUTH-25-EVIDENCE-ASSOCIATION-MATRIX-CLOSURE-AUDIT.md`:
   - Any unapproved association tuple is rejected; verification cannot imply or broaden association permission.

## 3. Verification dimensions must remain separate

| Dimension | What it can establish | What it cannot establish by itself |
|---|---|---|
| Byte integrity / digest | Actual bytes match an expected digest, when bytes are available and Host recomputes the digest | Source identity, content safety, authorization, execution or task success |
| Manifest/metadata syntax | Values conform to the approved manifest contract | That the represented source or bytes are genuine |
| Provenance / source trust | Only the source facts explicitly established by an owning contract | Byte integrity or correctness of the claimed content |
| Schema/content validation | Conformance to an explicitly assigned, versioned schema/profile | Provenance, execution truth or authorization |
| Association validation | Supplied references resolve and obey owning task/attempt/result rules | That the evidence content is true or trusted |
| Execution verification | A separately authorized Host/Executor observation contract | It is not implied by Evidence digest or Result profile success |

A profile may combine multiple dimensions only when an owner-approved, versioned contract specifies the checks, required inputs, ordering, failure behavior and fixtures. A profile name alone is not a check specification.

## 4. Current EvidenceType profile assignment baseline

The existing EvidenceType enum remains the eight values below. No profile assignment is established by the current sources.

| EvidenceType | Current profile assignment | Current verification disposition |
|---|---|---|
| `request` | Unassigned | No Evidence profile may be inferred from task protocol validation |
| `policy` | Unassigned | No Evidence profile may be inferred from policy evaluation |
| `authorization` | Unassigned | No Evidence profile may be inferred from authorization events or token validation |
| `launch` | Unassigned | The narrow launch/native_host association for `execution.start_failed@1` does not define a verification profile |
| `runtime` | Unassigned | No Evidence profile may be inferred from runtime event status |
| `result` | Unassigned | Result verification profiles govern Result verification, not EvidenceType verification |
| `mock` | Unassigned | Mock provenance must remain explicit; digest success cannot make it execution-verified |
| `import` | Unassigned | Imported provenance remains imported/unverified absent an approved source-verification contract |

The registered identifiers `result_v1`, `evidence_v1` and `rollback_v1` remain distinct profile identifiers. Their existence does not assign any of them to an EvidenceType.

## 5. Status semantics: source-backed floor and unresolved meaning

| Status | Source-backed floor | Still requires owner definition |
|---|---|---|
| `unverified` | No complete verification conclusion has been established; imported or otherwise untrusted provenance is not upgraded by digest/schema checks | Exact initial-state rule and whether partial checks may be recorded without changing status |
| `verified` | Must not be emitted when the underlying bytes needed for digest verification are unavailable; digest success alone is insufficient to establish broader trust | Exact per-type required checks, evidence inputs, authority and completion predicate |
| `failed` | A verification failure must not overwrite original Evidence or be disguised as a successful result | Which failed checks map here, whether a transient/unavailable input is failure or remains unverified, and event/ReasonCode mapping |
| `not_applicable` | A defined manifest value exists | Whether any EvidenceType/profile may use it, the exact predicate, and whether it is a terminal state |

Status labels must not collapse independent dimensions. In particular, `verified` must not be treated as synonymous with trusted, safe, authorized, executed, or successful.

## 6. Status transition questions

No source currently defines a complete transition graph. The following is a conservative candidate for owner review, **not an approved state machine**:

- A newly registered Evidence item begins `unverified` unless its owning contract explicitly defines another initial value.
- A transition to `verified` is permitted only after every required check in the explicitly assigned profile succeeds using authoritative inputs.
- A transition to `failed` is permitted only for a definitive failure under that profile; missing bytes, unavailable verifier, missing profile or unresolved provenance must not be silently treated as a definitive content failure.
- `not_applicable` is permitted only where an approved per-type contract explicitly defines it and its predicate is true.
- A verification result must not mutate or replace original Evidence bytes/metadata or erase prior verification facts. Re-evaluation, if allowed, must be append-only and attributable to a versioned profile/check set.
- No transition may upgrade provenance trust or execution truth as a side effect of digest/schema success.

Open design issue: the source defines a manifest status field but does not say whether it is a mutable current projection, an immutable registration-time fact, or a derived view over append-only verification events. This must be decided before implementation; this audit does not choose one.

## 7. Metadata-only boundary consequences

Under the currently approved WP07 boundary:
- `storage_ref` remains NULL and no Evidence binary bytes are persisted by WP07.
- If the verifier cannot access actual bytes, it cannot emit `evidence.digest_verified@1` or set `verification_status=verified` on the basis of a digest string alone.
- A syntactically valid digest is not a verified digest.
- Caller-supplied `byte_length` and `content_digest` are not authoritative Host observations.
- No hidden temporary-file, remote-fetch, Base64 payload, or caller-provided path workaround is authorized.
- Future byte-bearing verification requires a separate storage design and approval, including source of bytes, size/media limits, ACL, integrity, cleanup/recovery and boundary fixtures.

This does not prohibit an independently approved future verifier from operating on bytes already available in a controlled in-memory flow; it does prohibit claiming byte verification where those bytes were not actually available to the Host verifier.

## 8. Event and ReasonCode boundaries

The current event catalog distinguishes:
- `evidence.registered@1`: registration metadata;
- `evidence.digest_verified@1`: digest consistency fact;
- `evidence.source_untrusted@1`: provenance/trust fact;
- `evidence.conflict_detected@1`: irreconcilable conflict fact.

These events are not interchangeable and must not be collapsed into a generic “verification completed” event. `evidence.registered@1` remains exactly `evidence_type`, `source_type`, `evidence_digest`; manifest metadata is not implicitly added to the event payload or SQLite table.

AUTH-24 found that no currently registered PR01-B ReasonCode is allowed for `evidence.source_untrusted`. Therefore AUTH-26 does not invent or select a `trust_reason`; this event remains blocked until an explicit owner-approved ReasonCode scope change or new ReasonCode is separately approved and implemented.

A failed verification check must use only an exact ReasonCode admitted for its owning event. Do not borrow Result `failed_checks`, Result verification ReasonCodes, free text, `UNKNOWN`, source_type or `trust_notes` as a substitute.

## 9. Owner decisions requested

No option below is approved by this audit. Recommendations are deliberately conservative and preserve the existing fail-closed contract.

### A26-01 — Meaning and lifecycle of manifest verification_status

- **A:** Treat it as an immutable registration-time attribute; later verification facts live only in append-only events/projections.
- **B (recommended):** Treat it as a derived/current projection over append-only verification facts; retain the underlying facts and profile version, and never rewrite historical events.
- **C:** Allow direct mutable updates to the manifest status.

### A26-02 — Initial status

- **A:** Always initialize to `unverified`.
- **B (recommended):** Initialize to `unverified` unless a specific owner-approved EvidenceType contract explicitly states another initial value.
- **C:** Infer initial status from source_type or caller-provided metadata.

### A26-03 — Conditions for `verified`

- **A:** Digest consistency alone is sufficient.
- **B (recommended):** Require every check in the explicitly approved per-type profile to pass on authoritative inputs; digest-only success never implies provenance/content/execution verification.
- **C:** Treat any registered profile success as sufficient regardless of EvidenceType.

### A26-04 — Meaning of `failed`

- **A:** Any missing input, unavailable verifier or unresolved contract is `failed`.
- **B (recommended):** Use `failed` only for a definitive failed check; missing/unavailable/unspecified prerequisites remain `unverified` or registration-rejected according to the owning contract.
- **C:** Avoid `failed` and represent every non-success as `unverified`.

### A26-05 — Use of `not_applicable`

- **A:** Permit it for any EvidenceType when no profile is assigned.
- **B (recommended):** Permit it only when an owner-approved per-type contract explicitly names the status and its predicate; otherwise reject it.
- **C:** Prohibit it for all EvidenceTypes, including future contracts, unless a new version is approved.

### A26-06 — Re-verification and status transitions

- **A:** Allow in-place status replacement, including downgrade/upgrade, without retaining prior outcomes.
- **B (recommended):** Preserve append-only verification facts; any re-verification must name the profile/check version and inputs, and a projection may change only under an approved transition rule.
- **C:** Permit exactly one verification attempt; no re-verification.

### A26-07 — Behavior while actual bytes are unavailable

- **A:** A caller-supplied digest may be accepted as verified if syntactically valid.
- **B (recommended):** Keep status unverified; no digest-verified event; reject any request to claim byte-level verification.
- **C:** Mark not_applicable automatically.

### A26-08 — Per-type profile assignment process

- **A:** Assign `evidence_v1` to all eight EvidenceTypes.
- **B (recommended):** Do not assign any profile globally; decide each EvidenceType separately with named checks, inputs, status semantics and fixtures.
- **C:** Reuse Result verification profiles for matching EvidenceType names.

## 10. Recommended decision posture

The recommended choices are B for A26-01 through A26-08. They preserve the approved A24-06 direction, maintain separation between digest integrity and provenance, and avoid pretending that the metadata-only pipeline has bytes it does not possess.

Even after these decisions, the eight per-type profile rows remain incomplete until the owner separately approves concrete per-type check definitions and required inputs. No profile assignment should be inferred from the recommended general rules.

## 11. Closure and implementation gate

- [x] Preserve the eight existing EvidenceType values and four existing status values.
- [x] Separate digest integrity, schema/content validation, provenance, association and execution truth.
- [x] Preserve the metadata-only boundary and the prohibition on digest-only verification.
- [x] Preserve exact event payload and PR01-B ReasonCode authority.
- [x] Owner decisions A26-01 through A26-08 — all approved B on 2026-12-11 (see §12).
- [ ] Per-EvidenceType profile assignment and exact checks.
- [ ] Status transition graph and projection/append-only ownership.
- [ ] Positive, negative and boundary fixtures for every subsequently approved profile/check/status transition.
- [ ] Resolve `evidence.source_untrusted` ReasonCode scope through separate approval.
- [ ] WP00 E1 Windows 11 + Python 3.12 local acceptance remains prerequisite to PR01-E implementation.

Documentation-only. No code, tests, enums, ReasonCodes, event payloads, Schema JSON, Manifest, Registry, SQLite DDL, migrations, storage, verifier, export behavior or runtime behavior are changed. No historical asset search is performed. No process is launched, no Executor is activated, and no production credential is issued or consumed. PR #102 must remain Draft, Open and unmerged.


## 12. Owner approval — A26-01 through A26-08

On 2026-12-11, the owner approved **B for all eight decisions**, without modification:

| Decision | Approved | Binding disposition |
|---|---|---|
| A26-01 | **B** | `verification_status` is a derived/current projection over append-only verification facts; retain underlying facts and profile version; never rewrite historical events. |
| A26-02 | **B** | Initial status is `unverified` unless a specific owner-approved EvidenceType contract explicitly defines another initial value. |
| A26-03 | **B** | `verified` requires every check in the explicitly approved per-type profile to pass using authoritative inputs; digest-only success never implies provenance, content or execution verification. |
| A26-04 | **B** | `failed` is reserved for a definitive failed check; missing/unavailable/unspecified prerequisites remain `unverified` or registration-rejected under the owning contract. |
| A26-05 | **B** | `not_applicable` is allowed only where an owner-approved per-type contract explicitly names the status and its predicate; otherwise reject it. |
| A26-06 | **B** | Preserve append-only verification facts; re-verification names the profile/check version and inputs; a projection changes only under an approved transition rule. |
| A26-07 | **B** | When actual bytes are unavailable, retain `unverified`; emit no digest-verified event and reject claims of byte-level verification. |
| A26-08 | **B** | No global profile assignment; decide each EvidenceType separately with named checks, inputs, status semantics and fixtures. |

These approvals settle the general decision direction only. They do **not** assign a profile to any of the eight EvidenceTypes, define concrete per-type checks or inputs, approve a complete transition graph, authorize a ReasonCode change, or lift the metadata-only storage boundary. Those items remain open and fail-closed pending separate source-backed proposals and owner approval.

The recommendation in §10 is now the approved decision record. No code, tests, enums, ReasonCodes, event payloads, Schema JSON, Manifest, Registry, SQLite DDL, migrations, storage, verifier, export behavior or runtime behavior is changed. PR #102 remains Draft, Open and unmerged.
