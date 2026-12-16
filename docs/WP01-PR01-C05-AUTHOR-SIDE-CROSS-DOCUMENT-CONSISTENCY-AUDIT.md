# WP01 PR01 — C-05 Author-Side Cross-Document Consistency Audit

- Status: **AUTHOR-SIDE PRE-REVIEW AUDIT COMPLETE — TECHNICAL APPROVAL AND INDEPENDENT REVIEW OPEN**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Audited PR head: `c8095d227d5114e4b5d9496c79cd758d79ffcdca`
- Audit class: documentation/source consistency review by the project-preparation author
- Independent reviewer: **NOT APPOINTED; THIS IS NOT AN INDEPENDENT REVIEW**
- Implementation authorization: **NOT GRANTED**

## 1. Purpose and limits

This audit checks the internal consistency of the C-01 TR-DIGEST candidate, C-02 TR-READ candidate, and C-03 M2.9.2 schema-alignment candidate against the controlling M2.9.2, M2.9.3, AUTH-31.2.5, and AUTH-31.2.7 design documents.

It is an author-side pre-review check intended to make unresolved decisions explicit before an independent reviewer is appointed. It does not constitute technical-owner approval, independent review, implementation-readiness approval, or implementation authorization. No source code, schema, migration, API, Port, Repository, UoW, or runtime behavior was changed.

## 2. Exact audited revisions

| Item | Path | Blob SHA |
|---|---|---|
| C-01 | `docs/WP01-PR01-TR-DIGEST-BYTE-EXACT-CANDIDATE-V1.md` | `88a176f81fe3d5a308ca980030c919a84b3da715` |
| C-02 | `docs/WP01-PR01-TR-READ-EXACT-REVISION-PORT-CANDIDATE-V1.md` | `03a79e773bd3e79b834eca1602d3391b71e966a9` |
| C-03 | `docs/WP01-PR01-M2-9-2-TASKREVISION-SCHEMA-ALIGNMENT-CANDIDATE-V1.md` | `1b3128824546ad79b3fd9d2280403f5fef03527a` |
| M2.9.2 | `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md` | `31440375e405d1468b1ae852e7fb210ad26b4f09` |
| M2.9.3 | `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md` | `609df3545d13d8a7520f126a952f880d0e1c11e8` |
| AUTH-31.2.5 | `docs/PR01-E-AUTH-31-2-5-M2-9-3-M2-9-6-READ-SIDE-GAP-REGISTER-AND-OWNERSHIP.md` | `00ecd7b722f4bdf6cd09a2b8a32faabb1e44df01` |
| AUTH-31.2.7 | `docs/PR01-E-AUTH-31-2-7-M2-9-3-READONLY-UOW-READ-SIDE-INTEGRATION-CONTRACT-CLOSURE.md` | `06430276611bdb9fa37254ca327e13c335419631` |

The audited PR metadata at the stated head was Open / Draft / Unmerged. No individual or team reviewer was requested in the PR metadata at audit time.

## 3. Findings

### C05-F01 — Persisted version metadata does not yet unambiguously select the digest profile

- **Severity:** BLOCKER
- **Documents:** C-01 §§2, 5, 7; C-02 §§3–4, 7; C-03 §§4, 9
- **Observation:** C-01 places `task_schema_version`, `canonicalization_version`, and `digest_profile` in the digest envelope. C-03 retains the existing M2.9.2 fields and notes that the current schema does not separately persist `digest_profile`; it explicitly leaves open whether the composite `schema_version` is a sufficient authoritative selector or whether another persisted field is required. C-02 returns `schema_version` and `task_digest`, but no separate digest-profile identifier.
- **Impact:** A reader cannot safely select the exact digest-verification rule from persisted data unless an approved, deterministic mapping from the stored version value to all envelope/profile values exists. The candidates currently do not close that mapping.
- **Required disposition:** The authorized TR-DIGEST and M2.9.2 decision holders must explicitly approve either (a) a normative one-to-one mapping from persisted `schema_version` to Task Protocol schema, canonicalization profile, and digest profile, or (b) additional persisted metadata with migration/compatibility consequences. Unknown and ambiguous mappings must fail closed.
- **State:** OPEN; no resolution inferred.

### C05-F02 — Content-based digest uniqueness constrains revision history

- **Severity:** MAJOR
- **Documents:** C-01 §§3, 9; C-03 §§3, 7, 9; M2.9.2 §4.3
- **Observation:** C-01 excludes `task_id` and `request_revision` from the digest, making it a content-and-contract digest. C-03 retains `UNIQUE(task_id, task_digest)` and correctly identifies that identical content under the same contract cannot be stored as two different revision ordinals for one task.
- **Impact:** This is coherent only if the authoritative TaskRevision/idempotency semantics intend repeated identical content to collapse to duplicate content rather than represent a distinct revision event. The current candidate records this as requiring owner confirmation.
- **Required disposition:** M2.9.2 and M2.9.3 decision holders must confirm the intended duplicate/revision semantics and whether the unique constraint remains correct. Do not change the constraint based on this audit.
- **State:** OPEN; no schema change recommended or authorized.


**Subsequent project-owner disposition (recorded after this audit):** The project owner adopted the recommendation to retain `UNIQUE(task_id, task_digest)` and treat identical payload under the same complete ContractVersion as an idempotent duplicate of the existing immutable revision. A matching digest with differing payload/version facts is an integrity contradiction and fails closed. See `docs/WP01-PR01-C05-F02-DIGEST-UNIQUENESS-AND-REVISION-SEMANTICS-DECISION.md`. M2.9.2/M2.9.3 technical-owner approval and independent review remain pending; this does not close the finding at the technical gate.
### C05-F06 — Historical TaskStore import has an unresolved digest provenance conflict

**Finding:** M2.9.2 §6.4 proposes that v2 import each legacy task as revision 1. The legacy Host TaskStore records `payload_json` and `payload_sha256`, but does not persist authoritative Task Protocol schema, canonicalization profile, TaskRevision digest profile, or historical request revision metadata. C-03 §8 prohibits relabeling legacy `payload_sha256` as the new TaskRevision envelope digest and prohibits assigning a digest profile by inference. The target TaskRevision schema requires non-NULL `task_digest` and `schema_version`.

**Impact:** The reviewed contracts do not yet provide a source-to-target mapping that can populate those required fields without changing historical meaning or inventing provenance. This is a migration design conflict / blocking owner decision, not an implementation detail. The existing M2.9.2 rollback rule protects the database if rows fail, but does not itself define a valid historical digest mapping.

**Project-owner disposition:** preserve exact legacy facts and snapshots; no digest relabeling, inferred version metadata, silent re-canonicalization, placeholder digest, skipped row, or result promotion. Recommended safe interim path is to defer TaskRevision import (Path C) until TR-DIGEST and M2.9.2 owners approve a proven historical mapping, explicit legacy-import contract, or revised migration sequence. See `docs/WP01-PR01-C05-F06-HISTORICAL-TASK-DATA-AND-LEGACY-DIGEST-MIGRATION-BOUNDARY-DECISION.md`.

Technical owner approval, independent review, and migration implementation authorization remain open. No migration was executed.


### C05-F05 — SQLite TEXT declaration is not byte-round-trip evidence

**Finding:** M2.9.2 declares `canonical_payload_json TEXT NOT NULL` and C-03 requires exact UTF-8 byte round-trip. However, the reviewed Host tree contains only the legacy single-row TaskStore (`payload_json` / `payload_sha256`) and no TaskRevision adapter or exact-revision repository. No TaskRevision storage test evidence exists.

**Subsequent project-owner disposition:** Application-level acceptance criteria are adopted in `docs/WP01-PR01-C05-F05-SQLITE-TEXT-BYTE-ROUNDTRIP-EVIDENCE-DECISION.md`: compare canonical UTF-8 input bytes with strict UTF-8 encoding of the exact text returned by the supported adapter; require SQLite TEXT storage class; prohibit transformations; cover same-connection, close/reopen, read-only, and isolated backup/restore paths after authorization.

SQLite may store TEXT using UTF-8 or UTF-16 database encoding, so raw `CAST(TEXT AS BLOB)` bytes are not a universal UTF-8 assertion. `PRAGMA encoding` is diagnostic only. The M2.9.2 owner must define supported encoding/runtime policy and adapter behavior. TR-DIGEST must confirm the canonical byte source. No test has been executed, and this does not close the evidence obligation or authorize implementation.


### C05-F04 — Read outcome taxonomy is semantically constrained but application mapping remains open

**Finding:** Existing contracts define the semantic dispositions and FAIL/UNVERIFIABLE distinction, but no complete stable Application-layer identifier/type mapping for TaskRevision and RO-UoW read failures was found. The closed ReasonCode registry is event-scoped; generic DomainError and JCS_INPUT_INVALID do not constitute a read-side taxonomy.

**Subsequent project-owner disposition:** The project owner adopted the semantic mapping in `docs/WP01-PR01-C05-F04-READ-OUTCOME-AND-ERROR-TAXONOMY-MAPPING-DECISION.md`. Valid absence requires a complete successful lookup in a valid stable snapshot. Persisted contradictions are FAIL only when positively established; inability to complete proof is UNVERIFIABLE/UNAVAILABLE/INCOMPLETE. Do not reuse event ReasonCodes or mint identifiers in this decision.

The owner-authored Application error mapping, M2.9.6 ledger alignment, Predicate/Evidence mapping, and retry eligibility remain open. This does not close the technical finding or authorize implementation.


### C05-F03 — Exact revision read is specified, but binding-read composition remains partly abstract

- **Severity:** MAJOR
- **Documents:** C-02 §§5–8; AUTH-31.2.5; AUTH-31.2.7
- **Observation:** C-02 requires exact composite-key lookup and requires binding facts to be read through authoritative readers in the same RO-UoW snapshot. It deliberately does not invent binding fields or relationships. AUTH-31.2.7 requires complete enlistment of every reader required by the approved predicate, with one connection and one stable logical snapshot.
- **Impact:** The candidate establishes the no-substitution principle but does not enumerate the concrete authoritative binding relationships/readers needed by the applicable predicate. This is correctly left to the owner-authored contract, but it prevents treating C-02 as a complete executable read contract.
- **Required disposition:** M2.9.3 owner must identify the authoritative binding references and reader composition for the applicable predicate, or cite the exact existing contract that already defines them. All required reads must remain within the same active RO-UoW snapshot.
- **State:** OPEN; no new binding schema or relationship inferred.


**Subsequent project-owner disposition:** The project owner adopted a no-invention boundary: no generic BindingRepository, new TaskRevision binding field/digest, or inferred relationship is to be introduced. Exact TaskRevision identity remains `(task_id, request_revision)`. Additional binding facts must be explicitly required by the approved predicate and defined by an authoritative owning contract, then read through its owner-defined reader in the same RO-UoW snapshot. The complete predicate-to-reference/read-capability map remains open for M2.9.3 owner disposition. See `docs/WP01-PR01-C05-F03-TASKREVISION-BINDING-READSET-DECISION.md`. This does not close the technical finding.
### C05-F04 — Outcome taxonomy remains a semantic mapping, not a closed interface contract

- **Severity:** MAJOR
- **Documents:** C-02 §7; AUTH-31.2.7; existing authoritative error catalogue
- **Observation:** C-02 correctly distinguishes valid complete-snapshot absence from identity contradiction, unsupported version, corrupt payload, incomplete read, snapshot invalidation, and lifecycle misuse. It intentionally does not mint new error identifiers and leaves exact mapping to the authoritative taxonomy.
- **Impact:** The semantic distinctions are useful and consistent with fail-closed requirements, but the candidate is not yet a fully specified Application-boundary contract until each condition is mapped to an existing stable outcome/error identifier and retry disposition.
- **Required disposition:** M2.9.3 owner must provide the exact taxonomy identifiers and retry/terminal classification, or cite the controlling definitions. A failed or incomplete read must never map to absence.
- **State:** OPEN; no identifiers invented.

### C05-F05 — Byte-exact SQLite text preservation is a required proof obligation, not established evidence

- **Severity:** MAJOR
- **Documents:** C-01 §4; C-03 §§5, 8; M2.9.2 §4.3
- **Observation:** C-01 requires the stored canonical payload text, re-encoded as UTF-8, to equal the canonical JCS bytes exactly. C-03 correctly states that SQLite TEXT declaration alone does not prove this round trip and requires adapter-level evidence.
- **Impact:** The logical contract is clear, but storage and adapter behavior have not been implemented or tested. The design cannot claim byte-preservation evidence.
- **Required disposition:** Keep the invariant normative in the eventual approved contract and require exact round-trip integration evidence after separate implementation authorization. Do not claim that the current legacy TaskStore proves it.
- **State:** OPEN; evidence not produced.

### C05-F06 — Candidate boundaries and legacy digest separation are consistent

- **Severity:** OBSERVATION
- **Documents:** C-01 §§1, 5–6, 10; C-02 §§2–3; C-03 §§3–4, 8
- **Observation:** The candidates consistently retain `rfc8785/1` as the existing PR01-D canonicalization identifier, do not presume `canonical-json/1` is an alias, keep Audit Event framing out of the TaskRevision proposal, and prohibit silent reinterpretation of historical PR01-D payload digests. C-02 returns stored digest/version facts without defining the digest algorithm.
- **Impact:** No contradiction was found in these boundary statements. The actual profile/version mapping and historical verification procedure remain open as described above.
- **Required disposition:** Preserve these boundaries in all subsequent owner decisions and independent review.
- **State:** CONSISTENT AT CANDIDATE LEVEL; NOT TECHNICALLY APPROVED.

## 4. Cross-document consistency matrix

| Area | Audit result | Gate effect |
|---|---|---|
| Composite revision identity `(task_id, request_revision)` | C-01/C-02/C-03 align with M2.9.2 identity | No finding |
| Exact-read/no newer revision fallback | C-02 aligns with AUTH-31.2.5/.7 semantic requirement | Interface details remain owner-open |
| One RO-UoW / one stable snapshot | C-02 aligns with AUTH-31.2.7; concrete adapter evidence absent | Implementation evidence remains open |
| Digest binds schema and canonicalization version | C-01 proposal and prior project-owner principle align | Persisted selector/profile mapping is BLOCKER |
| Digest profile persistence | C-03 explicitly flags ambiguity; C-02 lacks separate field | BLOCKER |
| `UNIQUE(task_id, task_digest)` | Internally coherent with content digest only if duplicate semantics are confirmed | MAJOR owner decision |
| Canonical payload byte round-trip | Consistent requirement across C-01/C-03 | MAJOR evidence obligation |
| Historical digest preservation | C-01/C-03 preserve legacy meaning | Procedure and evidence remain open |
| Binding fact resolution | Principle aligns; concrete reader set not closed | MAJOR owner contract detail |
| Error/outcome taxonomy | Fail-closed semantics align; identifiers not mapped | MAJOR owner contract detail |
| Runtime/schema/migration implementation | All candidates prohibit implementation absent authorization | No authorization created |

## 5. Required correction/closure order

1. Resolve C05-F01 first: define the persisted version-to-digest-profile selector. This is a prerequisite to unambiguous read-side verification.
2. Resolve C05-F02: confirm the relationship between content-based digest uniqueness and revision ordinal semantics.
3. Resolve C05-F03 and C05-F04 in the owner-authored TR-READ contract: authoritative binding reader composition and exact outcome taxonomy mapping.
4. Retain C05-F05 as an explicit adapter acceptance requirement; implementation evidence is deferred until separately authorized.
5. Carry C05-F06 as a consistency constraint into the independent review.

This audit does not edit or approve C-01, C-02, or C-03. Any candidate revision must be re-audited against its new exact blob SHA.

## 6. Gate disposition

| Gate | Disposition |
|---|---|
| Author-side cross-document consistency pass | COMPLETE WITH OPEN FINDINGS |
| C-01 technical-owner approval | OPEN |
| C-02 technical-owner approval | OPEN |
| C-03 technical-owner approval | OPEN |
| Independent reviewer appointment | NOT APPOINTED |
| Independent joint review | NOT PERFORMED |
| Implementation readiness | NOT ESTABLISHED |
| TaskRevision implementation authorization | NOT GRANTED |

**Conclusion:** No direct contradiction was found in the core identity, exact-read, snapshot, and legacy-digest boundary principles. However, the persisted digest-profile selector is a blocking ambiguity, and duplicate-revision semantics, binding-reader composition, outcome taxonomy, and byte-preservation evidence remain open. The candidates are suitable for focused owner decisions and independent review preparation, not implementation.

## 7. Non-authorization and safety

This audit authorizes documentation-only recording. It does not:
- approve any C-01/C-02/C-03 technical clause on behalf of `bjw`;
- appoint or contact an independent reviewer;
- generate normative golden vectors;
- modify code, schema, DDL, migration, API, Port, Repository, UoW, storage, or runtime;
- run tests or CI as an acceptance gate;
- authorize TaskRevision implementation;
- activate Executors, issue production credentials, or enable process execution;
- merge or close PR #102, change its Draft state, or delete branches.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


### C05-F07 — Path C migration design has coupled FK, projection, event and operational consequences

**Finding:** M2.9.2 currently requires `tasks.current_revision` NOT NULL with a deferred composite FK to `task_revisions`; target `task_conflicts` references active tasks; v5 creates task.received events and task-state projections for imported legacy tasks. Therefore Path C cannot be implemented as “skip revision rows but keep task anchors”. A snapshot-only deferral must also define target conflict handling, no-event/no-projection behavior, durable deferred-import state distinct from a fresh empty import, and Host startup/read/write policy.

**Impact analysis:** Recorded in `docs/WP01-PR01-C05-F07-M2-9-2-HISTORICAL-MIGRATION-PATH-C-IMPACT-ANALYSIS.md`, including C1 snapshot-only deferral, C2 explicit versioned legacy-import contract, C3 proven historical profile mapping, required M2.9.2 revision checklist and future acceptance-test design.

**Disposition:** Author-side analysis complete. No Path C variant is selected as a technical-owner decision; M2.9.2 is not amended. M2.9.2/TR-DIGEST owner disposition, independent review and separate implementation authorization remain open. No tests or migrations were executed.


### C05-F08 — Owner decision package prepared; no technical disposition inferred

**Status:** DECISION PACKAGE COMPLETE (author-side); M2.9.2/TR-DIGEST OWNER DECISIONS OPEN.

Decision package: `docs/WP01-PR01-C05-F08-PATH-C-TECHNICAL-DECISION-CLOSURE-PACKAGE.md`.

The package recommends Path C/C1 snapshot-only deferral as the safest interim direction, subject to joint technical-owner approval. It preserves active task/revision invariants and requires no active task/conflict/event/projection graph for deferred history, a durable state distinct from verified empty import, a fail-closed Host maintenance/write gate, and a separately approved later import. Alternatives A, B and C/C1 are compared; F08-01..F08-10 owner decisions and future acceptance criteria are enumerated.

This recommendation does not constitute technical-owner approval or amendment of M2.9.2. No response from `bjw` is inferred. Independent review, tests, migration and implementation remain open/not authorized.


### C05-F09 — Deferred legacy history must not be mistaken for exact TaskRevision absence

**Severity:** BLOCKER (conditional on Path C/C1 selection)

**Documents:** C-02 exact-read candidate; TR-READ reconciliation; C05-F03; C05-F04; C05-F07; C05-F08.

**Observation:** C1 keeps deferred legacy tasks outside the active TaskRevision graph. The exact reader is defined over the immutable composite key `(task_id, request_revision)`; legacy Host rows lack authoritative revision/digest-profile provenance. If the Host is in `LEGACY_IMPORT_DEFERRED`, an active exact-read query returning no row cannot be treated as a valid `MISSING` outcome, because the source history is deliberately not represented in the active graph and normal operations should be gated.

**Required boundary:** Never query legacy tables as exact-reader fallback; never synthesize TaskRevisionReadRecord; gate TaskRevision-dependent operations while deferred. A forced reader invocation under deferred or indeterminate state must fail closed as unavailable/incomplete/unverifiable under the existing owner taxonomy, not `MISSING` and not FAIL. A valid absence is available only in a normal fully migrated state after complete authoritative lookup in a valid stable snapshot.

**Open owner work:** M2.9.2 durable deferred state and startup gate; M2.9.3 exact-read admission and same-snapshot semantics; authoritative outcome taxonomy mapping; TR-DIGEST verification boundary; Host read/write and compatibility policy. No new API, field, status or error identifier is introduced.

**State:** AUTHOR-SIDE AUDIT COMPLETE; TECHNICAL OWNER DISPOSITIONS OPEN; IMPLEMENTATION NOT AUTHORIZED.


### C05-F10 — Host startup admission and RO-UoW lifecycle race boundary

**Severity:** BLOCKER (conditional on Path C/C1 selection and before implementation readiness)

**Observation:** M2.9.2 migration preflight and M2.9.3/AUTH-31.2.7 RO-UoW lifecycle are defined in separate contracts. The current cross-document set does not yet prove that no application service/UoW can be admitted before source inventory and durable migration state are reconciled, nor that a separate-connection mode check cannot race with a migration transition.

**Required recommended boundary:** startup remains non-serving until full preflight and source/state reconciliation pass; migration/import/restore transitions require Host quiescence and all active UoWs closed; no new UoW is admitted during transition; restart/restore repeats preflight; post-commit validation precedes service admission. Under deferred C1, TaskRevision-dependent verification is unavailable and safest default blocks all business writes. Cross-process exclusivity must be defined if multiple Host processes can share the database.

**Open owner work:** M2.9.2 durable state/source reconciliation; M2.9.3 Host admission/drain lifecycle; concrete SQLite snapshot and invalidation semantics; migration/restore serialization and crash recovery; deployment process topology; existing outcome taxonomy mapping. No new state field, token, API, lock primitive or SQLite mechanism is selected.

**State:** AUTHOR-SIDE AUDIT COMPLETE; TECHNICAL OWNER DISPOSITIONS / ADAPTER EVIDENCE OPEN; IMPLEMENTATION NOT AUTHORIZED.


### C05-F11 — Schema migration ledger is not legacy import disposition

**Severity:** BLOCKER (conditional on Path C/C1)

**Observation:** M2.9.2 defines `schema_migrations` as the authority for committed schema migration versions and `PRAGMA user_version` as a consistency mirror. Neither currently records whether a legacy source was absent, preserved/deferred, or imported. Generic `installation_metadata` exists but no authoritative legacy-disposition contract is defined.

**Critical migration conflict:** M2.9.2 v1 renames legacy tables and creates baseline schema; v2 imports tasks/conflicts; v5 creates task.received events/projections. C1 requires snapshots only and no active task/revision/conflict/event/projection graph for deferred rows. C1 therefore needs an explicit owner-approved v1/v2/v5 migration-plan revision or a compatible forward/remediation plan. v2 cannot be recorded as completed import when it was deferred, and immutable applied migration artifacts/checksums cannot be silently redefined.

**Required boundary:** keep schema migration progress, source import disposition, Host admission mode and recovery condition distinct. Define exact durable disposition, source inventory reconciliation, v1-commit/v2-deferred interval, fresh no-source empty-import semantics, atomic later import/retry, and backup/restore behavior. Establish migration artifact publication/application inventory before selecting a revision path.

**State:** AUTHOR-SIDE AUDIT COMPLETE; M2.9.2/TR-DIGEST/HOST OWNER DISPOSITIONS OPEN; DDL/MIGRATION/IMPLEMENTATION NOT AUTHORIZED.


### C05-F12 — Repository artifact inventory and deployment population remain distinct

**Observation:** The inspected PR branch has M2.9.2 and M2.10.7 migration design documents, but no visible WP02 SQLite Migration Runner, migration registry/manifest, v1–v6 scripts or migration tests. The GitHub Releases endpoint returned an empty list and the Actions artifact listing returned zero current artifacts.

**Evidence limitation:** These repository observations do not prove that no migration package was distributed through another channel or that no database was migrated. Supported Host/package distribution history and deployed SQLite database population are UNKNOWN. No database was accessed.

**Disposition:** Use F11 Option 3 / unknown-population planning until every supported database is inventoried and classified. Do not assume Option 1 is eligible from repository absence. Require exact migration artifact identity/checksum, ledger/user_version, schema/source inventory, active task/revision/conflict/event/projection graph, digest provenance and backup evidence per database. Unknown/partial populations fail closed.

**Owner work:** Host release/deployment inventory; database operations evidence; TR-DIGEST review of any imported TaskRevision; M2.9.2/M2.9.3 compatibility plan; independent review. No migration or implementation authorization.


### C05-F13 — P0–P7 Host admission and capability matrix

**Finding:** Database population classification must control Host capabilities, not merely a startup status. Every process restart begins in non-serving `STARTING`; full preflight, source-state reconciliation, provenance checks and postchecks must precede any business service, Repository, TaskRevision RO-UoW or write admission.

**Recommended matrix:** P0 may enter NORMAL_ACTIVE only after approved fresh baseline initialization and postchecks. P1/P2 remain maintenance/deferred and deny exact reads, predicate verification, business writes and fresh task intake under C1. P3/P4 require authoritative TaskRevision digest/profile/schema provenance and full active graph/event/projection reconciliation before admission. P5 requires explicit HostVersion/schema compatibility. P6/P7 remain blocked. Legacy snapshots never satisfy exact TaskRevision reads.

Migration/import/restore requires Host quiescence, all UoWs closed, verified backup, explicit authorization and postchecks. No ordinary request path may run migrations. This audit adds no runtime states, schema fields, APIs, locks or ReasonCodes.

**Status:** AUTHOR-SIDE AUDIT COMPLETE; M2.9.2/M2.9.3/TR-DIGEST/Host release/recovery/taxonomy owner decisions and independent review OPEN.


### C05-F14 — Historical TaskRevision trust audit

F14 audit: `docs/WP01-PR01-C05-F14-HISTORICAL-TASKREVISION-DIGEST-EVENT-AND-PROJECTION-TRUST-AUDIT.md`.

The audit distinguishes legacy Host `payload_sha256`, PR01-D payload digest, candidate TaskRevision envelope `task_digest`, and Audit Event `event_hash`; equal SHA-256 format does not make their semantics interchangeable. It records that v5 migration-origin `task.received` event time/request ID describe migration provenance, not original receipt history. P4 requires complete same-snapshot event-ledger validation. Projections remain derived and cannot substitute for authoritative facts; Launch Event uniqueness excludes all five projections under AUTH-31.2.8.

P3/P4 trust is not established. Historical row provenance, digest profile, source-target reconciliation, event and adapter evidence, owner approvals and independent review remain open.


### C05-F15 — C1 deferred-import migration design delta

Audit: `docs/WP01-PR01-C05-F15-C1-DEFERRED-IMPORT-M2-9-2-MIGRATION-DESIGN-DELTA-CANDIDATE.md`.

F15 specifies a candidate M2.9.2 design delta for C1. It identifies the FK/NOT NULL coupling that prevents a partial skip of v2 TaskRevision import and prohibits creating active Task anchors, conflicts, task.received events or projections for deferred legacy rows. It separates schema migration history from source disposition, requires fresh-no-source vs legacy-present-deferred positive classification, and retains non-serving Host admission until approved import mapping and postchecks.

No physical schema, DDL, SQL or migration ID is proposed. This is not an owner-approved M2.9.2 amendment; implementation remains unauthorized.


### C05-F16 — Technical approval and independent-review intake

F16 package: `docs/WP01-PR01-C05-F16-TECHNICAL-APPROVAL-AND-INDEPENDENT-REVIEW-EVIDENCE-INTAKE.md`.

F16 provides a traceable intake schema for clause-specific role-holder decisions, cross-domain co-approvals, reviewer appointment/acceptance/conflict disclosure, exact-revision review and separate implementation authorization. It records no new role-holder response, no technical approval, no reviewer appointment or review. Existing role acceptance remains recorded only under the project owner's accepted workflow evidence rule with its author/source limitation.

## 8. Current-head addendum — C05 closure-set reconciliation and governance conflict

Date: 2026-12-16
Audited branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
Prior audit baseline: `c8095d227d5114e4b5d9496c79cd758d79ffcdca` (historical; this addendum is a later source reconciliation)

### 8.1 Scope and method

This addendum rechecks the C05 closure set against the current design branch, including C05-F01 through F21, the M2.9.2 and M2.9.3 contracts, M2.10.6 shared-version design, AUTH-16, the project-owner adoption record, the technical clause approval package, the governance decision, F17 status register and the remaining technical closure queue. The PR #102 changed-file inventory was also enumerated to confirm the relevant records are part of the same Draft design package.

This is a project-preparation author-side consistency audit, not an independent review, technical-owner approval, implementation-readiness determination or implementation authorization. It does not claim that every unrelated PR #102 document has received a line-by-line review.

### 8.2 Reconciled C05 findings

| Finding | Current project-level position | Cross-document / technical gate |
|---|---|---|
| C05-F01 persisted ContractVersion selector | Three-part exact opaque selector adopted as project design baseline in F01/C-03 | Runtime validator/registry compatibility not demonstrated; AUTH-16/M2.10.6 do not yet supply the same TaskRevision three-part registry contract; OPEN |
| C05-F02 digest uniqueness/revision semantics | Retain `UNIQUE(task_id, task_digest)`; same payload+same complete ContractVersion is an idempotent duplicate; mismatched facts fail closed | M2.9.2/M2.9.3 clause disposition remains open in F17; no implementation |
| C05-F03 binding read-set | No invented BindingRepository/field/relationship; only predicate-required authoritative reads in same RO-UoW | Complete owner-defined predicate-to-reader map remains open; current Launch predicate does not require TaskRevision/binding under AUTH-31.2.10 |
| C05-F04 read outcomes | Semantic distinction between valid absence, established persisted contradiction, and inability to complete proof is adopted | Stable Application read-error identifiers and retry crosswalk remain open; do not reuse event ReasonCodes or invent IDs |
| C05-F05 SQLite TEXT | Application UTF-8 byte equality and strict TEXT requirements adopted | UTF-8-only database encoding is a recommendation only; M2.9.2 owner policy approval and TaskRevision adapter evidence remain open |
| C05-F06 historical digest boundary | Preserve legacy digests and source facts; no inferred ContractVersion or digest relabeling | Historical import mapping and owner-approved migration path remain open |
| C05-F07/F08 Path C1 | Snapshot-only deferral is the project-owner recommended direction | F08 technical-owner decisions remain outstanding; no M2.9.2 amendment |
| C05-F09/F10 exact read and Host admission | Deferred history cannot satisfy exact TaskRevision reads; maintenance admission must fail closed | Exact owner taxonomy, Host lifecycle, deployment exclusivity and adapter evidence remain open |
| C05-F11 through F14 | Source disposition, migration progress, Host admission, provenance and actual deployment population are distinct | Physical lineage/bootstrap, source inventory and deployed population evidence remain open |
| C05-F15 through F20 | C1 design delta and separate lineage/bootstrap proposal are available as project-owner design proposals | Original migration-chain compatibility, immutable lineage contract, old-runner exclusion and recovery remain not implementation-ready |
| C05-F21 | Expanded source audit confirms C-02 error mapping and F01 registry compatibility are not demonstrated in checked-in Application/Domain surfaces | Both remain open; no identifiers or validator behavior invented |

### 8.3 Governance inconsistency — blocking cross-document conflict

The current branch contains two incompatible project workflow rules:

1. `docs/WP01-PR01-GOVERNANCE-MODULE-OWNER-CLAUSE-APPROVAL-INDEPENDENT-REVIEW-DECISION.md` §1 and §4 selects module-owner appointment + clause-scoped approval + independent review. §4 states that every affected contract decision must be independently reviewed by a person other than `bjw`, the author and anyone whose work is reviewed; it explicitly says independent review is mandatory because the designated module-owner roles are concentrated in one incumbent.
2. `docs/WP01-PR01-C05-F17-TECHNICAL-APPROVAL-AND-INDEPENDENT-REVIEW-STATUS-REGISTER.md` §2 and its later status addenda retain clause approvals and independent review as open gates before implementation authorization.
3. In contrast, `docs/WP01-PR01-REMAINING-TECHNICAL-CLOSURE-QUEUE.md` §1 says separate role approvals and reviewer appointment are not prerequisites; §2/§3 says C-04 was removed as a project gate and independent review is optional engineering assurance.

The project-owner adoption record says the adopted decisions are subject to independent review and implementation remains unauthorized, but it does not explicitly amend the governance decision or reconcile the queue's contrary rule.

**Disposition: OPEN — GOVERNANCE AUTHORITY CONFLICT.** This audit does not silently select one rule, infer that a tracking queue supersedes the explicit governance decision, or treat the governance decision as revoked. The project owner must explicitly reconcile the workflow: either reaffirm mandatory clause-scoped approvals and independent review for implementation, or issue an authoritative superseding governance decision and update F17/related records consistently. Until then, the implementation gate remains NOT GRANTED. This conflict does not prevent documentation-only design analysis from continuing.

### 8.4 Cross-document invariants that remain consistent

The following boundaries were consistent across the inspected current documents:
- project-owner adoption is not attributed as personal technical approval by `bjw`;
- F02 duplicate-content semantics do not mutate immutable TaskRevision rows or advance the revision for an idempotent duplicate;
- F04 does not permit read failures or incomplete snapshots to become valid absence;
- F05 application UTF-8 bytes are distinct from SQLite internal database encoding;
- legacy `payload_sha256`, TaskRevision `task_digest`, and Audit Event `event_hash` remain separate digest domains;
- C1 deferred legacy rows do not create active TaskRevision/conflict/event/projection records and never satisfy exact TaskRevision reads;
- schema migration progress, source disposition, lineage and Host admission remain separate state dimensions;
- a new lineage ledger alone cannot prove exclusion of an older/unaware migration runner;
- no source-code, DDL, migration, adapter or test change is authorized by any of these design records.

### 8.5 Current closure determination

| Gate | Determination |
|---|---|
| C05 author-side review of the C05 closure set | COMPLETE WITH OPEN FINDINGS |
| C-01/C-02/C-03 project-level design baselines | RECORDED; residual technical compatibility/mapping gates remain |
| F02 project-level semantics | ADOPTED; technical clause gate remains open under F17 |
| F05 acceptance contract | ADOPTED; encoding policy approval and adapter evidence open |
| F08 Path C1 | PROJECT-OWNER RECOMMENDATION; technical-owner dispositions open |
| F20 lineage/bootstrap | DESIGN PROPOSAL; critical compatibility and recovery gates open |
| F21 error/version compatibility audit | COMPLETE AS EVIDENCE AUDIT; both residuals open |
| Governance rule conflict | OPEN / REQUIRES PROJECT-OWNER RECONCILIATION |
| Implementation authorization | NOT GRANTED |

### 8.6 Explicit non-authorization

This addendum authorizes documentation-only audit recording. It does not approve technical clauses, appoint a reviewer, change governance authority, amend M2.9.2/M2.9.3, alter immutable migration artifacts, add schema/DDL/API/error identifiers, modify runtime code/adapters/tests, execute migrations or database operations, activate Executors, issue production credentials, enable process execution, merge PR #102 or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.

## 9. Governance conflict disposition — queue wording reconciled

Date: 2026-12-16

### 9.1 Resolution basis

The governance conflict identified in §8.3 is resolved at the document-authority level. The project-owner adoption record expressly makes adopted design positions subject to independent review, and the project-owner governance decision explicitly requires clause-scoped approvals and independent review. F17 operationalizes those same gates. The Remaining Technical Closure Queue is a tracking artifact and cannot override these controlling project-owner decisions.

The queue's earlier statements that separate role approvals were not prerequisites and independent review was optional are therefore superseded by its §14 addendum, committed as `afd7608dcb7aa238b88886ca94fbb5f22f83979c`.

### 9.2 Corrected determination

**Governance authority conflict: CLOSED — controlling project-owner decisions identified and the subordinate tracking queue reconciled.**

This closure is limited to the document hierarchy and workflow rule. It does not close any technical clause, create a reviewer appointment, or establish that review has occurred.

Current implementation gates remain:
- designated module-owner clause approvals: OPEN;
- independent reviewer appointment and acceptance: NOT APPOINTED;
- independent review against exact frozen revisions: NOT PERFORMED;
- separate implementation authorization: NOT GRANTED.

Documentation-only design analysis may continue. Implementation remains prohibited until the above gates and all technical closure requirements are satisfied.

### 9.3 Evidence and non-authorization

The queue addendum was fetched again after commit to verify the superseding rule. No other governance document was rewritten because the existing project-owner adoption and governance decision already state the controlling rule.

No runtime code, DDL, migration, adapter, test, credential or Executor state was changed. `execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.

## 10. Updated governance baseline — single-developer direction
Date: 2026-12-16

The project owner has now explicitly directed a single-developer workflow and authorized the assistant to determine recommended technical solutions. This supersedes the earlier governance baseline requiring separate module-owner clause approvals, independent review and a separate implementation authorization.

Accordingly:
- the multi-role approval gate is CLOSED / NOT REQUIRED under the superseding project-owner direction;
- independent reviewer appointment and independent review are NOT REQUIRED;
- a separate implementation authorization is NOT REQUIRED after design closure;
- the assistant is responsible for selecting and documenting recommended technical decisions;
- engineering assurance remains required and must be evidenced through tests, compatibility checks, migration/rollback/recovery validation, data-integrity verification and cross-document consistency review.

This change resolves governance-process blockers only. It does not close the technical design findings or claim that tests/evidence already exist. Implementation remains deferred until the design closure checklist is satisfied. The previous governance conflict resolution in §9 is superseded only to the extent it retained mandatory independent review and separate authorization.

## 11. C-02 / C05-F04 read-error design closure
Date: 2026-12-16

The C-02/C05-F04 read-error identifier gap is now closed at project-design level by `docs/WP01-PR01-C05-F04-APPLICATION-READ-ERROR-CATALOGUE-AND-CONSUMER-SEMANTICS.md`. The design selects seven stable Application codes, defines their semantic precedence, safe messages, retryability, consumer handling and acceptance criteria.

The exact-key absence case remains `None` only after a complete successful read in a valid active snapshot. The current admitted Launch Evidence predicate remains unchanged and does not require TaskRevision/binding reads. The earlier F21 OPEN/BLOCKED determination for the stable read-error identifier crosswalk is superseded by the F21 §8 addendum.

**Updated C-02 disposition:** CLOSED — DESIGN. Runtime mapping, internal exception classes, adapter integration and tests remain implementation acceptance work. F01 ContractVersion registry compatibility remains OPEN / NOT DEMONSTRATED; this C-02 closure does not resolve F01.

No runtime code, DDL, migration, adapter, test, credential or Executor state was changed. `execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


## 12. C-03 / F01 ContractVersion registry consistency closure — 2026-12-16

**Design status: CLOSED.** The controlling decision is `docs/WP01-PR01-C05-F01-C03-CONTRACTVERSION-REGISTRY-AND-COMPATIBILITY-CLOSURE.md`.

Cross-document invariant: M2.9.2 retains seven TaskRevision fields; `schema_version` stores the one exact v1 opaque selector; the Application registry descriptor maps it to the three C-01 envelope identifiers; M2.10.6's shared ContractVersion remains a lexical-only controlled string; M2.9.3's earlier two-part example is illustrative and unsupported as a TaskRevision registry entry. No loose split parsing, alias, fallback, inferred historical mapping or additional digest-profile column is allowed.

C-02 error mapping remains `TASK_REVISION_READ_CONTRACT_UNSUPPORTED` for unsupported persisted selectors. Runtime compatibility remains NOT DEMONSTRATED until implementation tests and exact-version evidence exist. F02, F05 and F08/F20 remain separate open design/evidence items.


## 13. C05-F02 duplicate and atomic-write consistency closure — 2026-12-16

**F02 DESIGN: CLOSED.** The authoritative decision is `docs/WP01-PR01-C05-F02-TASKREVISION-DUPLICATE-AND-ATOMIC-REVISION-WRITE-CLOSURE.md`. M2.9.2's composite primary key, task-scoped digest UNIQUE constraint and append-only rule are retained. M2.9.3's duplicate branch is refined to a no-op return of the existing revision. Exact duplicate matching compares payload bytes and complete contract descriptor, not digest alone. Classification occurs within `BEGIN IMMEDIATE` before any writes; new revision, aggregate pointer, event and projection commit atomically. Integrity mismatch is not treated as a normal duplicate or fabricated TaskConflict reason code.

Implementation concurrency/rollback tests remain pending; no runtime evidence is claimed. C05-F05 and F08/F20 remain separate.


## 14. C05-F05 encoding-policy consistency closure — 2026-12-16

**F05 POLICY/DESIGN: CLOSED; RUNTIME EVIDENCE: OPEN.** The controlling decision is `docs/WP01-PR01-C05-F05-UTF8-DATABASE-ENCODING-AND-TEXT-ROUNDTRIP-CLOSURE.md`. M2.9.2 admission requires UTF-8 database encoding; new DB creation sets it before schema creation; existing non-UTF-8 DBs are blocked and never converted in place. The application-level strict UTF-8 byte-roundtrip assertion remains independently mandatory. BLOB casts are diagnostic only.

The remaining gap is concrete implementation evidence: exact TaskRevision adapter tests, close/reopen, read-only, rollback, backup/restore and exact SQLite 3.37.0 execution. No such evidence is asserted by this audit.


## 15. F08/F20 Path C1 lineage consistency closure — 2026-12-16

**Design decision status: CLOSED; implementation/deployment evidence: OPEN.** Normative source: `docs/WP01-PR01-C05-F08-F20-C1-LINEAGE-AND-OLD-RUNNER-FENCE-DECISION.md`.

Cross-document invariants:
- C1 deferred legacy rows remain snapshot-only and create no active task/revision/conflict/event/projection graph.
- Deferred disposition blocks all business writes, ordinary business UoWs and TaskRevision exact reads.
- Original v1–v6 artifacts/checksums remain immutable; a separate C1 lineage is used.
- Manifest and source/baseline descriptors use versioned JCS UTF-8 with domain-separated SHA-256.
- Active lineage ledger and original historical ledger remain distinct; user_version mirrors active-lineage ordinal but does not identify lineage.
- WP11's single Registry pointer and immutable release directories define the supported old-runner fence; upgrade requires Firefox/Host quiescence, process-path verification, verified backup and atomic Registry switch.
- Unknown external release/deployment history and unclassified databases remain P7/BLOCKED.

No actual old-runner exclusion, external deployment inventory, physical fingerprint, DDL, migration, installer or runtime evidence is claimed. No M2.9.2 migration artifact is modified.


## 16. Superseding consolidated consistency disposition — 2026-12-16

This addendum supersedes earlier audit status tables and conclusions that still report F01/F02/F04/F05/F08/F20 or governance as open solely because designated-owner signatures, independent review, or separate implementation authorization were not collected. The authoritative workflow is the single-developer model previously adopted in the governance decision and F17 status register.

### 16.1 Current design status

| Area | Current disposition |
|---|---|
| C-02 / F04 stable Application read-error catalogue | CLOSED — DESIGN; runtime mapping/tests pending |
| C-03 / F01 exact ContractVersion registry | CLOSED — DESIGN; runtime registry/golden vectors pending |
| F02 duplicate and atomic revision write | CLOSED — DESIGN; concurrency/rollback tests pending |
| F05 UTF-8 encoding and byte-roundtrip policy | POLICY/CONTRACT CLOSED — DESIGN; adapter evidence pending |
| F08 Path C1 snapshot-only deferral | CLOSED — DESIGN; physical implementation and per-DB admission evidence pending |
| F20 separate lineage and old-runner fence contract | CLOSED — DESIGN; installer/runner/fence implementation evidence pending |
| F03 predicate-to-authoritative-reader map | OPEN — DESIGN |
| F06 future historical import | DEFERRED under C1; requires separate Path A proof or Path B contract |
| F12 external artifact/deployment history | UNKNOWN; unclassified existing databases remain P7/BLOCKED |
| F14 source inventory format | DESIGN CONTRACT CLOSED; implementation vectors pending |

### 16.2 Corrected interpretation of F08/F20 and F12

The F08/F20 design decisions are closed by `docs/WP01-PR01-C05-F08-F20-C1-LINEAGE-AND-OLD-RUNNER-FENCE-DECISION.md`. This does not claim that external publication history is known or that a particular database is safe to migrate. F12's repository-visible evidence remains limited to the inspected branch/release/artifact surfaces. External distribution and deployed populations remain unknown and must be treated as P7/BLOCKED until individually inventoried.

The WP11 installer/Registry/process-quiescence fence is a selected design contract, not a demonstrated implementation. The same-user manual execution limitation is explicit; the supported deployment path must pass the specified process, Registry, backup, restart and rollback acceptance tests before bootstrap is enabled.

### 16.3 Governance correction

The historical audit's governance-conflict finding is superseded. The user has explicitly selected a single-developer workflow and authorized the assistant to choose technical recommendations. No independent reviewer or separate implementation authorization is required. Engineering acceptance tests, exact-runtime compatibility, data-integrity checks, migration/rollback/recovery evidence and fail-closed admission remain mandatory.

### 16.4 No false implementation claims

No runtime code, DDL, migration artifact, installer, Registry/ACL/process state, database, backup or restore operation was changed or executed in these design updates. No test or CI pass is claimed. Design closure is not implementation completion.


## 17. C05-F03 current Launch read-set closure — 2026-12-16

**C05-F03 DESIGN: CLOSED for the current admitted Launch predicate.** The controlling decision is `docs/WP01-PR01-C05-F03-LAUNCH-PREDICATE-READSET-EXCLUSION-AND-CLOSURE.md`, based on AUTH-31.2.10 XCR-01/XCR-02.

TaskRevision, revision-specific binding, Policy/Authorization binding and Projection cursor reads are explicitly excluded. The required Launch read set is Evidence, Attempt, Task, authoritative event ledger, ledger head/hash metadata, transaction-group metadata/membership and one same-snapshot RO-UoW. The exact TaskRevision reader remains available for unrelated use cases. This closure does not change AUTH-31.2 Launch verification readiness: LA-01, LV-01/LV-02, VS-01 and concrete adapter evidence remain blocked.
## 18. LA-01 durable observation contract consistency — 2026-12-16

The new authoritative LA-01 contract selects a separate append-only ProcessCreationObservation, captured at the process-creation API boundary and committed before the existing business event transaction. The current Launch predicate reads that observation in the same stable RO-UoW snapshot as Task, Attempt, Evidence and authoritative event/transaction metadata. F03 and AUTH-31.2.9/.10 have been amended to reflect this additional reader.

Consistency boundaries:
- execution.start_failed remains a business assertion and is not accepted as its own independent corroboration.
- Evidence remains metadata-only; storage_ref remains NULL; no Evidence manifest or event payload fields and no ReasonCode were added.
- Existing M2.7.3 event eligibility restrictions remain; ambiguous and permission-denied-only outcomes do not emit execution.start_failed.
- M2.9.7 ProcessObservation remains distinct from the new call-boundary ProcessCreationObservation.
- F03 exclusions for TaskRevision/revision binding, Policy/Authorization binding and Projection cursors remain unchanged.
- The logical contract does not yet choose physical DDL or migration. C1 lineage compatibility and immutable historical migration artifacts remain controlling.

LA-01 logical design is closed; physical schema, migration, adapter, read-side implementation and engineering evidence remain open. No code, DDL, database, process operation or test was executed by these documentation changes.
## 19. LA-01 CreateProcessW error matrix consistency — 2026-12-16

M2.7.3 §5.2.5 now defines the exact v1 error eligibility matrix, and LA-01 §11 incorporates it. The decision preserves §5.2.4's event type, payload, ReasonCode, Evidence tuple, state transition and transaction grouping. It narrows eligibility to an exact native error allowlist and explicitly excludes access/privilege/elevation/policy/signature/malware blocks; unknown codes fail closed.

Consistency checks:
- Capture must be direct CreateProcessW BOOL plus immediate same-thread GetLastError after FALSE.
- The independent ProcessCreationObservation must commit before the business event UoW.
- Only exact allowlist values can qualify; a localized message or wrapper exception cannot.
- Existing Launch predicate same-snapshot read set and F03 exclusions remain unchanged.
- No DDL, migration, runtime adapter, tests or process execution is introduced by this policy update.

Policy design is closed; implementation and engineering evidence remain open.

## 20. LA-01 physical schema cross-document consistency — 2026-12-16

LA-01 §12 is the normative physical contract; M2.9.3 §16 binds its repository/UoW interfaces; F17 §20 and Queue §26 record status and remaining evidence. The design is consistent with M2.9.2's SQLite 3.37.0 STRICT tables, explicit foreign keys, BEGIN IMMEDIATE write transactions, append-only triggers, UTC timestamp convention, and immutable migration artifacts under the C1 lineage.

Key invariants checked:
- Observation row and sequence allocation commit together in an independent transaction before any business event transaction.
- The business `audit_transactions` row references the committed observation sequence; the FK makes a not-yet-committed observation unavailable to the event transaction.
- The event verifier still checks task/attempt/session equality; the sequence FK alone does not prove those semantic associations.
- Event payload, Evidence schema/manifest, ReasonCode, existing event grouping and F03 exclusion set are unchanged.
- An indeterminate or missing capture cannot produce `execution.start_failed`; no crash-recovery synthesis is permitted.
- C1 migration must materialize exact artifacts and accepted fingerprints before admission; no original v1–v6 migration is modified.

This is a design consistency pass, not implementation verification. No DDL, migration, runtime code or tests were executed; concrete C1 migration, adapter, tests and acceptance evidence remain open.

## 21. LA-01 Repository/UoW and failure-consumption consistency — 2026-12-16

LA-01 §14 is the normative port, transaction, error and recovery contract; M2.9.3 §17 binds Host layer ownership; F17 §21 and Queue §27 record closure and evidence still open.

Consistency invariants:
- CreateProcessW is called once per Attempt; API invocation precedes the independent observation write transaction.
- The observation writer owns BEGIN IMMEDIATE, sequence allocation, insert and COMMIT; no hidden retry/upsert.
- A committed result is returned only after exact durable-row confirmation.
- The Launch reader reuses the caller-owned RO-UoW connection/snapshot; no second snapshot or connection.
- Commit uncertainty never becomes valid absence and never permits event emission, API retry or observation-write retry.
- Recovery classifies confirmed committed/absent/unresolved only; it does not synthesize observations/events or replay an attempt.
- LA-01 failure categories remain separate from F04 TaskRevision codes and event ReasonCodes; infrastructure details do not cross the Application boundary.
- Event payload, Evidence manifest, ReasonCode and F03 read-set exclusions remain unchanged.

This is a design consistency pass, not implementation verification. No DDL, migration, runtime code or tests were executed.


## 22. LA-01 Adapter Registry and canonicalization consistency — 2026-12-16

LA-01 §16–17 is normative; M2.9.3 §18 binds the Host port and implementation boundary; F17 §22 and Queue §28 record closure and remaining evidence.

Consistency invariants:
- Registry identity is the exact four-part tuple `api_family + adapter_id + adapter_version + record_format_version`; the initial CreateProcessW tuple is immutable and no fallback/alias is allowed.
- The envelope has exactly 18 required keys; nullable fields remain explicit nulls; identifiers, booleans, integers, DWORD bounds, timestamps and Unicode are validated before JCS.
- Canonical bytes are RFC 8785 JCS UTF-8, no BOM/trailing newline; digest uses the exact domain prefix and lowercase SHA-256 hex.
- `observation_sequence` is excluded from canonical bytes because it is allocated inside the independent write transaction; it remains separately validated relational commit-order metadata.
- The golden vectors are design artifacts only; they do not claim runtime implementation or test execution.
- Persisted INDETERMINATE requires a known FALSE return and call-return timestamp; when API return itself is unknown, no row is written. This aligns the SQL CHECK constraint, typed-result contract, no-synthesis recovery and no-replay rule.
- Existing event payload, Evidence manifest, ReasonCode, event grouping and F03 read-set exclusions remain unchanged.

This is a documentation consistency pass, not implementation verification. No adapter, canonicalizer, DDL, migration, database or tests were executed. C1 migration materialization, implementation and engineering acceptance remain open.


### 22.1 SQL nullability hardening correction

The LA-01 table specification now declares `call_returned_at_utc` and `api_returned_success` as SQL `NOT NULL`, rather than relying on a nullable paired CHECK expression. This is necessary because SQLite CHECK expressions that evaluate to NULL do not fail; the explicit column constraints make it impossible to persist a row when the API return itself was not captured. The INDETERMINATE branch remains limited to captured BOOL FALSE with missing immediate error capture. The LA-01 §16.5 prose and §12.3 semantics match this physical constraint.


## 23. C1 LA-01 migration materialization consistency — 2026-12-16

Normative materialization source: `docs/WP01-PR01-C05-C1-LA-01-MIGRATION-MATERIALIZATION-DESIGN.md`. It binds F08/F20 C1 lineage, LA-01 §§12–18, M2.9.2 and Host/runner/installer contracts.

Consistency invariants:
- C1 ordinal 1 establishes metadata-only lineage/baseline/source disposition; ordinal 2 is the separate C1 core application-schema baseline; LA-01 is ordinal 3, stable ID `c1_0003_process_creation_observation_v1`.
- Ordinal 3 is eligible only after ordinal 2 and for exact `NO_LEGACY_SOURCE`; `LEGACY_IMPORT_DEFERRED` remains maintenance-only and cannot acquire the active LA-01 business schema.
- The ordinal-3 object inventory is exactly the LA-01 STRICT observation table, sequence singleton, nullable audit transaction sequence FK, and required append-only indexes/triggers. No event payload, Evidence, ReasonCode, TaskRevision or projection schema changes.
- Manifest freezes raw artifact bytes/checksum, predecessor, runtime compatibility, pre/post fingerprints and postflight predicate set. No placeholder digest or inferred fingerprint is allowed.
- DDL, singleton, postconditions, C1 ledger and `user_version=2` share one controlled transaction; fresh read-only connection postflight is required.
- WP11 old-runner fence and verified Online Backup precede migration. No down-migration, blind retry, old Host fallback or automatic DB downgrade.
- Artifact/checksum/fingerprints and runtime acceptance remain open; design closure does not imply executable SQL or successful tests.

No migration artifact, DDL, database, installer or test was created or executed.


## 24. C1 ordinal-1 physical design and sequence reconciliation — 2026-12-16

The authoritative C1 ordinal-1 design is `docs/WP01-PR01-C05-C1-ORDINAL-1-BOOTSTRAP-PHYSICAL-DESIGN.md`. It defines metadata-only bootstrap and does not create the parent application schema required by LA-01. Therefore the prior assignment of LA-01 to ordinal 2 is superseded. The reconciled order is ordinal 1 `c1_0001_lineage_bootstrap_v1`, ordinal 2 `c1_0002_core_schema_baseline_v1`, ordinal 3 `c1_0003_process_creation_observation_v1`. The LA-01 contract and materialization docs have been updated to ordinal 3; M2.9.2 and M2.10.7 bindings reflect the same order. Remaining open item is ordinal-2 core-schema design/materialization; actual checksums/fingerprints/runtime evidence remain open. No execution is claimed.



## 25. C1 ordinal-2 Core Schema Baseline cross-document binding — 2026-12-16

The authoritative C1 ordinal-2 physical design is `docs/WP01-PR01-C05-C1-ORDINAL-2-CORE-SCHEMA-BASELINE-DESIGN.md`. All 21 active application tables, exact index/trigger inventory, TaskRevision ContractVersion key, F02 duplicate semantics, F03 Launch read-set exclusion, EventStore genesis metadata and empty-active-graph invariant are bound to M2.9.2/M2.9.3/M2.9.6/M2.10.8.

The only eligible source disposition is `NO_LEGACY_SOURCE`. `LEGACY_IMPORT_DEFERRED` remains metadata-only and cannot advance to ordinal 2 or ordinal 3. The reconciled sequence is ordinal 1 bootstrap, ordinal 2 `c1_0002_core_schema_baseline_v1`, ordinal 3 `c1_0003_process_creation_observation_v1` (LA-01). Ordinal 3 requires the exact ordinal-2 manifest/checksum/fingerprint and `user_version=2`.

No original v1-v6 ledger is modified; C1 has its own ledger. No legacy row import, DDL execution, test run or SQLite acceptance is claimed. Remaining open evidence is exact SQL/checksum/fingerprints, runtime, fault injection, backup/restore and Windows runner acceptance.



## 26. C1 ordinal-2 core-schema consistency audit — 2026-12-16

**Result: DESIGN CONSISTENT; MATERIALIZATION EVIDENCE OPEN.**

The C1 ordinal sequence was reconciled across the authoritative bootstrap, core-schema, LA-01, F08/F20, M2.9.2, M2.9.3, M2.10.7, M2.10.8, F17 and technical queue documents:

1. Ordinal 1 `c1_0001_lineage_bootstrap_v1`: metadata-only lineage, source inventory/disposition and initial ledger.
2. Ordinal 2 `c1_0002_core_schema_baseline_v1`: 21 STRICT active application tables, exact indexes/triggers and EventStore genesis/profile metadata; eligible only for `NO_LEGACY_SOURCE`; all business tables empty.
3. Ordinal 3 `c1_0003_process_creation_observation_v1`: LA-01 ProcessCreationObservation schema and audit transaction observation-sequence binding; requires ordinal 1+2 and `user_version=2`; after commit `user_version=3`.

Cross-document invariants verified:
- C1 uses its independent `c1_migration_ledger`; no original `schema_migrations` or original v1-v6 artifact is created, appended, rewritten or executed.
- `LEGACY_IMPORT_DEFERRED` remains on ordinal-1 metadata-only maintenance admission and cannot advance to ordinal 2 or 3.
- Ordinal 2 has no legacy import, no legacy table rename and no synthesized active business rows.
- TaskRevision stores the exact opaque C-03/F01 ContractVersion; F02 duplicate identity and atomic write semantics remain intact.
- F03 Launch predicate read set is unchanged; no TaskRevision, revision-binding or projection-cursor read was added.
- EventStore genesis/profile metadata is seeded without a genesis event or fabricated transaction; first real event sequence is 1.
- `audit_transactions.process_creation_observation_sequence` is absent at ordinal 2 and introduced only by LA-01 ordinal 3.
- MigrationRunner, Host admission, UoW ownership, recovery, rollback and old-runner fence references agree on the same predecessor and ordinal mapping.

The audit also reconciled stale ordinal-2 LA-01 wording in the materialization and Host-layering documents and corrected the LA-01 post-commit `user_version` to 3. Readback verification confirms no remaining `c1_0002_process_creation_observation_v1` identity or LA-01-as-ordinal-2 statement in the audited document set.

No SQL, DDL, migration, runtime code or tests were generated or executed. Remaining work is exact SQL artifact materialization, raw-byte checksum/manifest digest, fixture fingerprints, SQLite 3.37.0 acceptance, failure-injection and Windows runner/backup evidence.



## 27. C1 ordinal-2 statement-level materialization audit — 2026-12-16

The statement-level catalog `docs/WP01-PR01-C05-C1-ORDINAL-2-SQL-STATEMENT-MATERIALIZATION-SPEC.md` is now bound to the C1 core schema, M2.9.2, M2.9.3, M2.10.7 and M2.10.8. It fixes 21 STRICT tables, 13 explicit indexes, 34 triggers, nine installation/genesis metadata seed rows, FK dependency order and atomic ledger/user_version finalization. It contains no executable SQL. The C1 ordinal order, no-legacy admission, empty active graph, TaskRevision/F02, Launch/F03, EventStore genesis and LA-01 ordinal-3 boundary remain consistent. Exact artifact bytes and engineering evidence remain open.


The statement specification fixes exactly 79 mutating statements (S001–S079) and uses the M2.10.8 profile key prefix `audit_hash_profile_range:`; read-only postcondition queries are not part of the SQL artifact.


## 28. C1 ordinal-1 lineage foreign-key parent-key correction — 2026-12-16

A final SQLite schema-dependency review identified that `c1_migration_ledger.lineage_id` references `c1_lineage_state.lineage_id`; SQLite requires the referenced parent key to be PRIMARY KEY or UNIQUE. The ordinal-1 physical design now explicitly declares `c1_lineage_state.lineage_id UNIQUE`. This preserves the one-lineage singleton model and makes the declared foreign key structurally valid. The document was read back after correction. No DDL or SQLite test was run.


## 29. C1 ordinal-2 materialization acceptance contract — 2026-12-16

The normative acceptance contract is `docs/WP01-PR01-C05-C1-ORDINAL-2-MATERIALIZATION-ACCEPTANCE-CONTRACT.md`. It binds the 79-statement S001–S079 specification to exact admission, pre-transaction settings, a single `BEGIN IMMEDIATE` transaction, in-transaction schema/data/fingerprint postconditions, positive COMMIT acknowledgement, fresh read-only postflight, exhaustive statement-boundary fault injection, uncertain-COMMIT reconciliation, isolated backup/restore and immutable evidence requirements. The contract distinguishes `ACCEPTED_COMMITTED`, `ROLLED_BACK_CONFIRMED`, `COMMIT_UNRESOLVED`, `COMMITTED_POSTFLIGHT_FAILED` and blocked outcomes. It does not generate or execute SQL; SQLite 3.37.0 and Windows acceptance remain open.


## 30. C1 ordinal-2 baseline fingerprint and fixture contract — 2026-12-16

The normative document is `docs/WP01-PR01-C05-C1-ORDINAL-2-BASELINE-FINGERPRINT-AND-FIXTURE-CONTRACT.md`. It distinguishes raw file SHA-256 from semantic database fingerprints; defines accepted ordinal-1 fixture provenance, pre/post inventory scope, schema and source row encoding by SQLite storage class, explicit exclusions, and isolated backup/restore comparison. The actual fixture, artifact checksums, pre/post fingerprint values, canonical byte grammar, executable implementation and exact-runtime evidence remain open; no values are guessed.


## 31. C1 ordinal-2 S078 and fingerprint self-reference audit — 2026-12-16

The statement specification and fingerprint contract now explicitly eliminate circular dependencies: S078 uses eleven fixed positional bind parameters and never interpolates its own SQL checksum or Manifest digest. The ordinal-2 post-fingerprint includes the ledger's stable identity/predecessor fields and excludes only the four self-referential/volatile ledger fields (pre-fingerprint, post-fingerprint, Manifest digest and applied timestamp), which remain independently checked. The acceptance contract records the same rule. No SQL or runtime test has been generated or executed.


## 32. C1 ordinal-2 semantic fingerprint v1 cross-document binding — 2026-12-16

The exact canonical byte grammar and envelope are authoritative in `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-BYTE-GRAMMAR.md`; the parent baseline fingerprint/fixture contract now binds it. The queue records the design closure boundary. The new profile freezes the exact 15-key envelope, storage-class byte encoding, record/row framing, inventory ordering, digest domains and ledger projection without introducing a self-reference. Executable SQLite 3.37.0 mapping, code, golden-vector reproduction, fixture and runtime evidence remain open. No SQL, migration or runtime test was generated or executed.


## 33. Semantic fingerprint SQLite schema inventory precision — 2026-12-16

The fingerprint profile and parent contract agree on the SQLite 3.37.0 PRAGMA result-column mappings and schema inventory boundary. The `sqlite_schema.rootpage` physical locator alone is excluded; autoindexes remain part of the application schema inventory, while unexpected SQLite internal objects are rejected. This avoids treating physical page allocation as semantic schema while preventing broad internal-object exclusions from hiding drift. Implementation and runtime evidence remain open.


## 34. Semantic fingerprint descriptor and row-node consistency — 2026-12-16

The fingerprint profile now defines exact table, source-object and active-table descriptor RECORD fields and connects the Row digest node to table-data hashing: sort by canonical ROW bytes, hash each row with the row domain, then COUNTED-frame the ordered raw row digests. Duplicate multiplicity remains significant. This is consistent with the parent fixture contract's multiset semantics; runtime reproduction remains open.


## 35. STRICT metadata fingerprint source cross-document binding — 2026-12-16

The fingerprint profile now includes `PRAGMA table_list` and binds each table descriptor's STRICT flag and column count to the matching row, cross-checked against `table_xinfo`. The parent baseline/fixture contract records the same rule. The inventory therefore fingerprints the actual SQLite 3.37.0 STRICT property rather than inferring it from SQL text. Runtime evidence remains open.


## 36. C1 control-state fingerprint and table-list scope audit — 2026-12-16

The semantic fingerprint profile and parent contract now agree that the metadata digest covers all rows in five C1 control tables in ordinal-1 pre-state and those five plus `installation_metadata` in ordinal-2 post-state, applying the bounded projection only to the ordinal-2 ledger row. The profile also pairs main-schema application objects with `table_list` records and rejects unexpected temp/internal objects, while excluding only SQLite pseudo-schema rows. This prevents control-state drift from escaping the semantic fingerprint. Executable reproduction remains open.


## 37. Source/active inventory pair framing consistency — 2026-12-16

The semantic fingerprint profile now explicitly defines the source and active inventory digest payloads as ordered COUNTED descriptor/data-digest pairs. The parent contract's requirement to retain empty source objects and all 20 active business table identities in ordinal-2 post-state is preserved; ordinal-1 pre-state has no ordinal-2 active tables and therefore an explicit zero-pair active inventory. Descriptor and data digest cannot be detached or reordered. Golden-vector reproduction remains open.


## 38. Semantic Fingerprint v1 conformance and inventory consistency audit — 2026-12-16

The new implementation conformance contract enumerates required positive, negative, boundary, metamorphic and scope tests with expected behavior and evidence requirements. Cross-checking the physical designs surfaced and corrected the ordinal table-count ambiguity: ordinal 1 contributes five STRICT C1 tables and ordinal 2 creates 21 additional STRICT active tables; the combined C1 application set is 26. Ordinal-2 index/trigger counts are additions, while the complete schema fingerprint includes the ordinal-1 inventory. The fingerprint profile now binds PRAGMA result groups to exact parent table/index identities and represents source table/index/trigger/view objects without conflating source-inventory codec digests with the new semantic row digest. Runtime reproduction remains open.


## 39. Fingerprint conformance matrix final synchronization — 2026-12-16

The conformance acceptance gate now matches its expanded test catalogue exactly (S-001–S-025, D-001–D-022, I-001–I-010). The fingerprint byte grammar also specifies projected ROW ordinals 0–6 for the ordinal-2 seven-field ledger projection, while full ledger rows retain actual table_xinfo cids. This closes a potential encoder interpretation gap. Implementation/golden-vector evidence remains open.


## 40. Semantic Fingerprint v1 primitive golden-vector audit — 2026-12-16

The new primitive vector document binds P-001–P-022 to the frozen v1 codec: U64BE, FRAME, COUNTED, storage-class VALUE, RECORD, ROW, and one complete Row digest preimage/output. The catalogue is fixture-independent and does not invent schema, data, ledger, Envelope or final fingerprint values. The printed vectors are a deterministic reference baseline; independent oracle reproduction and target implementation execution remain mandatory and have not been claimed. No SQLite runtime, fixture, SQL, migration or tests were executed.


## 41. Semantic Fingerprint v1 component-vector consistency audit — 2026-12-16

The synthetic component-vector document is bound to the normative descriptor field order and digest graph. It explicitly feeds raw 32-byte Row digests (not ROW encodings) into the table-data COUNTED stream, then binds the resulting raw table-data digest to the table node and inventory pair codecs. One-pair source/active/metadata examples are identified as pair-codec vectors only; they do not waive the exact full-inventory cardinalities. Synthetic digest-looking descriptor fields are not represented as live C1 fixture facts. No independent oracle, application test, SQLite 3.37.0 runtime or database fixture execution is claimed.


## 42. Semantic Fingerprint v1 schema-inventory vector consistency — 2026-12-16

The new synthetic schema-inventory vector catalogue is consistent with the normative byte grammar: schema-object RECORDs use the exact four fields `type, name, tbl_name, sql`; the only excluded sqlite_schema field remains `rootpage`; the schema payload is the outer COUNTED pair of the complete schema-object and introspection-group streams. Every introspection group frames its kind, schema and exact parent name before its COUNTED RECORD sequence. The synthetic vector binds `index_xinfo` to the index name and preserves the empty `foreign_key_list` group as a present zero-record group.

The printed preimage and digest are deterministic synthetic codec results only. They do not establish actual SQLite 3.37.0 PRAGMA output, the full 26-table C1 application schema, complete index/trigger/autoindex inventory, or ordinal fingerprints. SI-001–SI-025 add targeted negative/metamorphic cases; the conformance acceptance contract now explicitly requires these vectors alongside S-001–S-025. No runtime, database, SQL, migration or tests were executed.


## 43. Semantic Fingerprint v1 canonical-envelope vector consistency — 2026-12-16

The canonical-envelope vector catalogue binds to the frozen exact 15-key envelope schema, the nested two-key integrity_results object, RFC 8785 JCS UTF-8 without BOM/newline, and the semantic-fingerprint SHA-256 framing. ENV-001 and ENV-002 provide synthetic pre/post-scope byte strings, byte lengths, domain-prefix construction and final digest outputs. ENV-003–ENV-025 cover invalid and metamorphic envelope inputs, including duplicate keys, wrong types, noncanonical decimal strings, extra properties, wrong scope predicates and syntactically valid but unbound child digests.

The sample lineage ID and repeated digest values are marked synthetic; their hashes are not claims about a real fixture or admitted C1 lineage. The acceptance contract now requires the two concrete canonical vectors in addition to E-001–E-018 behavioral cases. No independent oracle, implementation, SQLite 3.37.0 runtime, database fixture, SQL, migration or test was executed.


## 44. Data/inventory vector and ordinal-scope consistency audit — 2026-12-16

The physical ordinal-2 schema design creates the 20 active business tables and `installation_metadata`; neither exists in ordinal-1 pre-state. The byte grammar and conformance contract have been corrected accordingly: active inventory is zero pairs pre-state and exactly 20 pairs post-state; metadata inventory is five C1 control-table pairs pre-state and six pairs post-state. This also aligns `active_business_table_count_decimal` with the actual migration boundary.

The envelope's `ledger_projection_sha256` is now explicitly the same Table Data digest as the `c1_migration_ledger` metadata-inventory child, using full 11-column ordinal-1 row encoding and seven-field ordinal-2 projection. The new synthetic data/inventory vector catalogue exercises all five SQLite storage classes, duplicate row multiplicity, empty table digest, 20 active-name pairs, four source object types, five/six metadata cardinalities and ledger row projection. These are deterministic codec references only; no canonical fixture, independent oracle, SQLite 3.37.0 runtime, SQL, migration or tests were executed.


## 45. Composite envelope component-binding audit — 2026-12-16

The new composite envelope catalogue connects the active inventory, metadata inventory, ledger Table Data, schema inventory and source inventory digest fields to the exact 15-key JCS envelope. It publishes deterministic pre/post canonical byte strings, lengths, final semantic-fingerprint digests and CENV-001–CENV-014 cases. The five/six metadata pair streams were reconstructed; their 392/469-byte payload lengths and aggregate digests reproduce the Data & Inventory vectors. In both scopes, the envelope ledger digest equals the exact ledger Table Data digest used as the metadata pair child.

The schema child is still only the illustrative `main.demo` schema-introspection vector; the source child is only the synthetic four-object source inventory. These values are intentionally fixture-unbound and cannot pass canonical C1 admission. The composite vectors prove deterministic serialization/component wiring, not real C1 pre/post fingerprint acceptance. The canonical envelope and conformance contract now reference the composite catalogue. No SQL, migration, SQLite runtime, test or independent production oracle was run.


## 46. Independent reproduction and canonical fixture contract audit — 2026-12-16

The new independent reproduction specification is consistent with the byte grammar, ordinal-1 bootstrap design, ordinal-2 core-schema design, S001–S079 statement catalog, baseline fixture contract and conformance acceptance contract. It distinguishes the five ordinal-1 control tables from the 21 ordinal-2-created tables (26 combined), and distinguishes the 20 active business-table pairs from the separately inventoried `installation_metadata` table. It preserves the exact five/six metadata inventory cardinalities and full-11-column/seven-field ledger encoding boundary.

The specification does not treat the S001–S079 catalog as executable SQL, does not copy synthetic vector values into fixture-derived expected outputs, and does not claim a canonical database or independent oracle already exists. It records the exact missing immutable SQL/Manifest/baseline-fixture/materialization inputs as blockers. No execution or runtime evidence is claimed.


## 47. Coding kickoff and schema-design freeze consistency — 2026-12-16

The coding kickoff record `docs/WP01-PR01-CODING-KICKOFF-AND-FROZEN-BASELINE.md` resolves the handoff from repeated design closure to implementation. C1 ordinal-1/ordinal-2/ordinal-3 and LA-01 physical contracts are treated as frozen design inputs. The S001–S079 catalogue is a materialization specification, not executable SQL; its remaining SQL/Manifest/checksum/fixture/oracle outputs are implementation deliverables and must be verified on exact SQLite 3.37.0. This does not reopen table design.

The ordered implementation path is WP01 PR01-A → PR01-B → PR01-D → PR01-C; WP02 C1 artifact materialization and SQLite acceptance; WP03 EventStore/UoW/Hash Chain/Projection; then WP04–WP11. Existing WP00 E1-01–E1-13 CI evidence is acknowledged; E1-14 Windows 11 local smoke remains pending and is deferred to target-machine/release acceptance rather than blocking pure Domain/Transport code.

The project is single-developer. Independent review, module-owner appointment, per-module implementation authorization and extra sign-off are not prerequisites. Automated quality gates remain mandatory. No implementation or runtime evidence is inferred from this documentation decision; global execution and all Executor/Production Credential Issuer switches remain disabled.
