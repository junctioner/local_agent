# WP01 PR01 — C05-F14 Historical TaskRevision Digest, Event and Projection Trust Audit

- Status: **AUTHOR-SIDE TRUST AUDIT COMPLETE — HISTORICAL IMPORT TRUST NOT ESTABLISHED / OWNER DECISIONS REQUIRED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- PR: #102
- Related: C-03; TR-DIGEST candidate v1; C05-F01–F13; M2.9.2; M2.9.3; M2.9.6; M2.10.7 WP02; M2.10.8 WP03; AUTH-31.2.6/.7/.8
- Scope: define what evidence would and would not establish historical TaskRevision trust for P3/P4 populations
- Database access, runtime inspection, tests, migration, implementation and production operations: **NOT AUTHORIZED**

## 1. Executive conclusion

A P3 database (v2 legacy import committed) or P4 database (v5 event/projection migration committed) is not automatically trustworthy or business-admissible.

The current design record contains three distinct digest meanings which must not be conflated:

1. **Legacy Host `payload_sha256`:** digest stored by the old TaskStore under its historical serialization rule. It is a legacy payload digest; its exact producer/version provenance must be established from the applicable source implementation and artifact.
2. **PR01-D payload digest:** SHA-256 over the JCS canonical payload bytes alone. It is not the version-bound TaskRevision envelope digest.
3. **Candidate TaskRevision `task_digest`:** SHA-256 over the exact four-member, version-bound JCS envelope proposed by TR-DIGEST, including canonicalization version, digest profile, payload value and Task Protocol schema version.

The three values may all be 64-character hex SHA-256 strings but are not interchangeable. Equality of bytes or values does not prove equality of semantic domain.

**Current trust disposition:** Historical TaskRevision digest/profile/schema provenance is not proven by the reviewed migration design. P3/P4 remain blocked from normal TaskRevision exact-read, predicate verification and business-write admission until the technical owners approve a deterministic historical contract and the required per-database evidence is produced. No such per-database evidence was collected in this audit.

## 2. Evidence baseline and boundaries

Reviewed design materials establish:

- M2.9.2 defines immutable TaskRevision rows keyed by `(task_id, request_revision)`, with non-null `task_digest`, `canonical_payload_json`, `schema_version` and `source_type`; `UNIQUE(task_id, task_digest)` is retained as a candidate invariant.
- C-03 explicitly says legacy Host `payload_sha256` must not be relabelled as the new TaskRevision envelope digest; historical rows without authoritative schema/profile metadata must not be assigned the candidate digest profile by inference.
- F06 records the conflict: M2.9.2 proposes importing each legacy task as revision 1, but the legacy source does not establish all required TaskRevision version/digest provenance. Project-owner recommendation is Path C / C1 deferral until Path A or B is specified and approved.
- M2.9.2 v5 proposes adding a migration-origin `task.received` event and RECEIVED task projection for each imported legacy task. The event's `occurred_at_utc` is migration time; the original legacy `created_at_utc` is retained in payload; `request_id` is a separate migration request ID, not the original request ID.
- M2.9.6 makes `audit_events` authoritative historical facts and projections derived read models. Hash-chain, transaction-group, sequence, profile and ledger-head semantics are authoritative under the event contract.
- AUTH-31.2.6 requires a complete ledger prefix from sequence 1 through the captured head, with same-snapshot head, pages, transaction groups, genesis and hash-profile metadata.
- AUTH-31.2.8 states projections are not authoritative evidence. For the currently admitted Launch Evidence predicate, none of the five projections is part of the Launch Event uniqueness read set.
- AUTH-31.2.7 requires all predicate facts to be read through one stable RO-UoW snapshot. Design documentation is not adapter evidence.

These are design facts and unresolved conditions. They do not prove that any deployed database contains P3/P4 data, that a migration ran, or that a specific historical row is trustworthy.

## 3. Digest-domain separation and proof requirements

| Digest fact | Semantic input | What it can prove if verified | What it cannot prove |
|---|---|---|---|
| Legacy `payload_sha256` | Legacy Host serialization output bytes, subject to exact historical implementation/version | The stored digest matches bytes under the proven legacy algorithm | Task Protocol schema version, RFC 8785 profile, TaskRevision envelope digest, source authenticity, original request identity |
| PR01-D payload digest | JCS canonical payload bytes alone | The payload bytes match the PR01-D payload digest rule | Version-bound envelope digest or historical request/revision provenance |
| Candidate TaskRevision `task_digest` | Exact JCS bytes of approved four-member TaskRevision envelope | Content-and-contract digest under the approved profile | Who submitted the task, whether a source event occurred, authorization, execution, or row provenance |
| Audit Event `event_hash` | M2.9.6 canonical event and transaction metadata under applicable event hash profile | Integrity/ordering linkage of the event ledger under the supported profile | Truth of arbitrary claims in the payload; historical TaskRevision digest validity unless the event explicitly binds and the verifier proves it |

### 3.1 Candidate TaskRevision digest validation

Only after TR-DIGEST is approved, a historical candidate may be evaluated against its exact profile:

1. Obtain the exact stored `canonical_payload_json` text through the approved read adapter.
2. Strictly parse JSON under the approved parser rules; reject duplicate keys, invalid UTF-8, unsupported numeric forms and malformed input.
3. Canonicalize using the explicitly selected supported Task Protocol and JCS versions.
4. Require canonical UTF-8 bytes to equal the exact stored text's UTF-8 bytes; do not normalize, repair or reserialize persisted data in place.
5. Construct exactly the approved envelope member set and values.
6. JCS-canonicalize the envelope, calculate SHA-256 and compare with stored `task_digest`.
7. Verify that the stored `schema_version` selects exactly the same Task Protocol/canonicalization/digest profile mapping; do not use current Host defaults.
8. Verify the row's source provenance and migration eligibility independently of the digest result.

A digest recomputation PASS establishes only that the stored bytes and declared profile agree. It does not establish that the historical source actually declared or used that profile at creation time.

### 3.2 No digest conversion by relabeling

- Never copy legacy `payload_sha256` into `task_digest`.
- Never treat PR01-D payload digest as a candidate TaskRevision envelope digest.
- Never replace a historical digest with a newly computed value and call it the original digest.
- If an approved import contract requires calculating a new versioned digest from preserved source payload, record that as a distinct migration-produced fact under a separately approved contract. Preserve the original legacy digest and provenance unchanged.
- No second digest column, source metadata field or migration table is proposed by this audit. Any physical representation change requires its own schema-owner decision and forward migration authorization.

## 4. Historical TaskRevision eligibility and row-level provenance

A P3/P4 row cannot be admitted solely because its non-null columns satisfy SQLite constraints.

The owners must define an eligibility record sufficient to answer, from authoritative evidence:

- Which exact source database and source schema fingerprint produced the row?
- Which Host/package/source commit and migration artifact/checksum performed the import?
- Which exact legacy source row maps to this `(task_id, request_revision)`?
- Is the original payload text preserved byte-for-byte, and what evidence establishes it?
- Which legacy digest algorithm and serialization rule produced `payload_sha256`?
- Which approved rule establishes the Task Protocol schema version and canonicalization profile, if any?
- Was `task_digest` copied, recomputed, or generated under a separately approved import contract?
- Which migration version and transaction committed the row?
- Do source/target key sets, row counts and digest facts reconcile?
- Is the row immutable since import, with no unapproved update, backfill or repair?
- Does the row's source_type truthfully represent migration origin without being treated as a cryptographic trust assertion?

If any required fact is absent, contradictory, unsupported or inferred from the current Host default, the row remains unclassified/unverifiable and cannot be used as authoritative TaskRevision proof.

The current schema's `source_type='legacy_migration'` identifies a source category; it does not by itself authenticate the migration artifact, prove source bytes, or prove the selected digest profile.

## 5. v5 task.received event — migration provenance, not original receipt evidence

M2.9.2 describes a migration-origin event for each imported legacy task. Its semantics must be read carefully:

- `occurred_at_utc` is the migration-time observation/recording point under the migration contract, not the old task's original receipt time.
- The legacy `created_at_utc` is retained as source payload data; it is not converted into an assertion that the migration event itself occurred at that historical time.
- The migration `request_id` is independently generated for the migration operation; it is not the original extension request ID and must not be presented as such.
- The event's migration source/actor provenance must remain explicit and consistent with the approved event schema and importer identity.
- A migration-generated `task.received` event records the migration's assertion that an import action occurred. It does not independently prove that the legacy task was originally received through the current Task Protocol, that the old digest had the new digest meaning, or that authorization/execution occurred.
- No original request, authorization, attempt, result verification or process execution event may be fabricated to fill gaps in legacy history.

The event must bind the correct task/revision/digest facts under the approved event schema. Any repeated task identifiers, revision or digest in the event payload must agree with the event envelope and authoritative TaskRevision row according to the event-specific contract.

A mismatch is not repaired by changing the event, projection or TaskRevision. It is classified under the existing integrity/outcome contract and blocks admission as appropriate.

## 6. Event-ledger integrity required for P4

A P4 population requires more than the presence of v5 event rows. Under AUTH-31.2.6, a complete authoritative ledger proof within one stable RO-UoW snapshot must establish:

1. Captured ledger head sequence and hash, genesis identity and supported hash-profile metadata belong to the same snapshot.
2. The complete event prefix from sequence 1 through the captured head is returned exactly once, strictly ordered and contiguous.
3. No missing, duplicate, reordered, prematurely terminated or beyond-head event is silently accepted.
4. Every event belongs to exactly one complete transaction group; expected count, ordinal, sequence interval, purpose and recorded time agree.
5. Every event's previous hash and recomputed event hash validate under the profile applicable to its sequence.
6. Profile ranges are complete, ordered, supported and agree with the active profile metadata.
7. The terminal event sequence/hash exactly matches the captured head.
8. Any required event-specific schema and cross-field/association constraints pass.
9. No read path repairs, rebuilds, skips, reorders or infers missing ledger facts.

A missing sequence, broken hash link, mismatched head, orphan event or inconsistent transaction group that is positively established is an integrity contradiction. Missing/unsupported profile data, unavailable reads or inability to prove the complete prefix remains unverifiable under AUTH-31.2.6; do not convert an incomplete read into valid absence.

The ledger integrity proof establishes event-ledger integrity. It does not, by itself, prove that the historical TaskRevision digest/profile was correctly assigned. Both proofs are independently required where the predicate needs both.

## 7. Projection trust and source alignment

Projection rows are derived state, not historical authority.

For any projection included by an independently approved predicate, the same RO-UoW snapshot must establish:

- the authoritative source events and source records required by that projection;
- the applicable event schema versions and state-machine reducer semantics;
- strict sequence processing and valid source-event references;
- projection cursor `last_event_id` / `last_sequence_no` points to a real relevant event;
- projection cursor is not behind, ahead of, or inconsistent with the required source boundary;
- projection values match the deterministic reduction of the authoritative source prefix required by the projection contract.

The projection must never be used to:
- substitute for TaskRevision, Evidence, Attempt, Audit Event, transaction metadata or ledger head;
- prove that an authoritative event or revision is absent;
- repair or backfill missing historical facts;
- turn an untrusted legacy task into an authoritative TaskRevision;
- shortcut the complete Launch Event ledger scan.

**Specific Launch Evidence boundary:** AUTH-31.2.8 explicitly excludes all five projections (Task, Authorization, Attempt, Result, Evidence) from the currently admitted Launch Event uniqueness read set. Therefore a P4 Task projection being present or aligned does not prove Launch Event uniqueness and is not a substitute for AUTH-31.2.6's complete ledger proof.

If a separate business-state predicate later requires Task projection facts, that predicate must explicitly identify them and obtain the projection owner's approved source-alignment contract. Do not retroactively include projections in the current Launch predicate.

## 8. P3/P4 row and population trust matrix

| Evidence item | P3: v2 import committed | P4: v5 events/projections committed | Admission consequence if missing |
|---|---|---|---|
| Exact migration artifact, version and checksum | Required | Required | Population provenance unknown; block |
| Exact source schema fingerprint and source inventory | Required | Required | Cannot establish import source; block |
| Pre-migration backup identity/digest and verification | Required | Required | Migration provenance incomplete; block |
| Source-to-target task key/count reconciliation | Required | Required | No authoritative imported graph; block |
| Exact payload byte preservation | Required | Required | Payload provenance unverifiable; block |
| Legacy digest algorithm/producer provenance | Required | Required | Legacy digest remains opaque historical fact; no conversion |
| Approved TaskRevision digest/profile/schema mapping | Required | Required | No TaskRevision exact-read admission |
| Per-row TaskRevision digest recomputation under approved profile | Required | Required | Row remains unverified/unclassified |
| Revision immutability and no unauthorized backfill evidence | Required | Required | Cannot trust current stored row as original import |
| Conflict mapping/source-target reconciliation | Required if conflicts existed | Required if conflicts existed | Conflict facts incomplete; affected graph blocked |
| Legacy result snapshot identity/digest reconciliation | Required if result snapshots existed | Required if result snapshots existed | Keep results non-authoritative/unverified; no promotion |
| Migration `task.received` event provenance and TaskRevision association | N/A for v2-only state | Required | v5 import event not trusted |
| Complete event prefix/hash/transaction/profile/head validation | Not implied by v2 | Required for any ledger-dependent predicate | Ledger proof unavailable/invalid |
| Projection source alignment | No v5 projection assumption | Required only for projections explicitly required by a predicate | Exclude projection; block predicate if required |
| Same-snapshot RO-UoW adapter evidence | Required before exact reads | Required before any predicate read set | Design contract alone insufficient |
| Independent review and owner approval | Required | Required | No technical closure/admission |

P3 and P4 are population-level labels, not a substitute for row-level classification. A mixed set of proven and unproven rows cannot be silently treated as fully eligible if the migration contract requires all-or-nothing import.

## 9. Failure and outcome classification boundary

Use the existing distinctions; this audit introduces no ReasonCodes or status values:

- **FAIL / integrity contradiction:** a complete authoritative read establishes a persisted contradiction, such as a digest mismatch under an approved profile, duplicate or missing ledger sequence, broken hash chain, orphan event, invalid transaction group, or source/target key mismatch.
- **UNVERIFIABLE / UNAVAILABLE / INCOMPLETE:** required profile/contract is unsupported or missing; source provenance is unavailable; adapter/snapshot proof is absent; read fails or terminates early; a complete authoritative conclusion cannot be established.
- **Valid MISSING:** only after a complete exact lookup in an admitted, fully reconciled NORMAL_ACTIVE snapshot establishes absence. Deferred/blocked P3/P4 populations cannot turn lack of authoritative mapping into MISSING.
- **No fallback:** legacy rows, compatibility readers and projections do not satisfy an exact TaskRevision lookup.
- **No repair:** do not rewrite a digest, schema version, event, transaction group or projection in the verification path. Any remediation is a separately authorized forward migration/recovery process and must preserve the original facts.

A digest mismatch is FAIL only when the applicable digest profile and source bytes are authoritatively known and the recomputation was complete. If the profile itself cannot be established, the correct result is unverifiable, not an invented FAIL against the current default.

## 10. Required owner decisions and evidence package

### 10.1 TR-DIGEST owner

- Approve or revise the exact TaskRevision envelope member set, canonical bytes, digest profile and version mapping.
- Decide whether any legacy row can qualify under Path A or whether a separately versioned Path B import contract is required.
- Define how a migration-produced digest is represented without relabelling the legacy digest.
- Approve golden-vector creation only after the normative contract is closed.

### 10.2 M2.9.2 Schema/Migration owner

- Reconcile the current v2 import assumptions with C-03/F06 Path C.
- Specify the exact source-to-target row eligibility and all-or-nothing migration behavior.
- Define how a v5 migration event records import provenance without claiming original request/receipt history.
- Define source/target reconciliation and immutable artifact/checksum requirements.
- Decide whether the existing migration design must be revised before any supported database can run v2/v5.

### 10.3 M2.9.6 Event / Projection owners

- Confirm event-specific semantics for migration-origin `task.received`, including event source, actor, task/revision/digest binding and timestamp/request ID interpretation.
- Confirm the exact event ledger integrity proof and supported historical hash profiles.
- Confirm the projection source alignment rules and preserve the AUTH-31.2.8 Launch predicate exclusion.
- Define any projection-specific forward remediation without rewriting authoritative events.

### 10.4 M2.9.3 Host / adapter owner

- Supply real SQLite adapter evidence for exact TaskRevision read, strict text byte round-trip, stable snapshot, one-connection enlistment, RO-UoW invalidation and failure handling.
- Prove that every authoritative fact required by a predicate is read in the same snapshot.
- Do not treat design-level Protocol declarations or fake repositories as adapter conformance evidence.

### 10.5 Independent reviewer

- Review the joined C-03, TR-DIGEST, F06–F14, M2.9.2, M2.9.6, AUTH-31.2.6/.7/.8 package independently.
- Reviewer must be appointed, qualified, conflict-disclosed and distinct from `bjw` and the material authors.
- No independent review is claimed in this audit.

## 11. Required future evidence package (not collected)

For each supported P3/P4 database, the eventual evidence package must include, under approved access controls:

1. Database identity/provenance and exact population classification.
2. Host/package/source commit and exact migration artifact identity/checksum.
3. Source schema fingerprint, source row inventory and pre-migration backup verification.
4. Source-to-target task/conflict/result reconciliation.
5. Exact stored payload text/byte evidence and legacy digest producer/algorithm provenance.
6. Approved Task Protocol/canonicalization/digest profile mapping and per-row envelope recomputation results.
7. Evidence that immutable rows have not been rewritten or silently backfilled.
8. v5 migration event source/actor/request/time semantics and exact TaskRevision association.
9. Complete AUTH-31.2.6 ledger proof: head, full prefix, transaction groups, hash chain, genesis/profile metadata.
10. Projection-specific source-alignment evidence only for projections required by a separate approved predicate.
11. Actual SQLite adapter/RO-UoW conformance and fault-injection results.
12. Independent review report, owner decisions and explicit admission disposition.

This list is a design requirement, not a request to access or upload a production database in this stage.

## 12. Gate disposition

| Gate | Status |
|---|---|
| Legacy / PR01-D / TaskRevision digest domains distinguished | AUTHOR-SIDE AUDIT COMPLETE |
| TR-DIGEST exact envelope and profile approved | OPEN |
| Historical Task Protocol/canonicalization provenance established | NO |
| P3 row-level source-to-target proof collected | NO |
| Historical TaskRevision digest recomputation performed | NO |
| M2.9.2 v2 import reconciled with C-03/F06 Path C | BLOCKED / OWNER DECISION REQUIRED |
| v5 migration event historical semantics clarified | DESIGN FACTS IDENTIFIED; OWNER APPROVAL OPEN |
| P4 event-ledger integrity evidence collected | NO |
| Projection source alignment evidence collected | NO |
| Launch Evidence projection exclusion preserved | YES — AUTH-31.2.8 boundary retained |
| SQLite adapter / RO-UoW evidence collected | NO |
| Independent reviewer appointed/performed review | NO |
| P3/P4 normal business admission | NOT APPROVED |
| TaskRevision implementation / migration authorization | NOT GRANTED |

## 13. Non-authorization

This audit does not access, inspect, export, classify or modify any deployed database; execute SQL, tests, migration, backup or restore; generate golden vectors; calculate or backfill historical digests; change schema_version, task_digest, payload text, events, transaction groups or projections; create new schema fields/tables/ReasonCodes; authorize Path A/B/C, P3/P4 business admission, TaskRevision implementation, migration, adapter implementation, Executor activation, production credential issuance or process execution; appoint or contact an independent reviewer; merge PR #102 or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled. PR #102 remains Open / Draft / Unmerged.


## 14. C05-F15 — C1 migration design delta

Candidate: `docs/WP01-PR01-C05-F15-C1-DEFERRED-IMPORT-M2-9-2-MIGRATION-DESIGN-DELTA-CANDIDATE.md`.

F15 converts F08/F11/F12/F13/F14 into a candidate M2.9.2 migration delta. It states that C1 must defer the whole active Task/TaskRevision/conflict/event/projection graph, not merely skip TaskRevision inserts; preserves legacy snapshots; separates schema ledger from source disposition; and requires positive distinction between fresh no-source and legacy-present deferred. It does not select physical storage or amend M2.9.2. Owner approval, artifact compatibility evidence and independent review remain open.
## 15. Superseding governance and C1 disposition (2026-12-16)

This addendum supersedes only the governance and migration-disposition statements in §§1, 8, 10–12 and 14 where they require separate owner approvals, multi-owner sign-off or an independent reviewer. The user's adopted project governance is single-developer, assistant-led technical decision-making; the assistant selects the recommended technical solution. There is no independent-review gate, no multi-role owner-approval gate and no separate implementation-authorization gate after design closure. These governance changes do not waive engineering assurance, evidence requirements, tests, compatibility, data-integrity checks or recovery requirements.

The substantive historical trust conclusion remains unchanged:

- The audit did not collect per-database P3/P4 evidence. No P3/P4 population is thereby admitted, trusted, or reclassified.
- A newly closed TaskRevision digest contract does not prove which serialization, schema or digest profile an old Host actually used. Recomputing a digest today cannot establish historical producer provenance.
- P3/P4 remain blocked from authoritative TaskRevision reads, predicate verification and business-write admission until exact per-database source, artifact, row, event and integrity evidence establishes eligibility.
- Missing evidence remains UNVERIFIABLE/BLOCKED; do not convert it into a digest FAIL unless the applicable historical profile and source bytes are authoritatively established.
- No historical row, digest, event, transaction group or projection may be rewritten, backfilled, relabelled or repaired in the verification path.

F08/F20 have since adopted C1 snapshot-only deferral as the governing design for legacy rows without provable TaskRevision provenance. Original v1–v6 migration artifacts and checksums remain immutable historical lineage; C1 is a separate lineage with its own manifest, baseline predicates and ledger. F06 historical import is deferred. This does not automatically classify any existing P3/P4 database as safely deferred: each existing installation remains unknown/P7 or blocked until its actual database, artifact and migration history are evidenced. A database may be classified LEGACY_IMPORT_DEFERRED only after the C1 preflight and lineage contract positively establish that state; unknown or mixed states remain MIGRATION_BLOCKED/RECOVERY_BLOCKED.

TR-DIGEST/F01's current TaskRevision contract is design-closed under the separate C03/F01 decision. This closes the prospective contract definition only. It does not supply missing historical source provenance, authorize F06 import, or satisfy the per-database P3/P4 evidence matrix in §8.

Accordingly, read the §8 “Independent review and owner approval” row as **NOT A REQUIRED GOVERNANCE GATE**. Its removal does not change any technical evidence requirement in the other rows. Read references to “owner decision”, “owner approval”, “reviewer appointment” and “independent review” in §§10–12 and 14 as superseded governance workflow, not outstanding blockers. The technical work/evidence listed in those sections remains required where applicable, and the no-implementation/no-database-access boundary remains in force until the relevant design and operational evidence work is actually undertaken.

No per-database evidence was collected, no migration or database operation was performed, and no tests or runtime implementation are claimed by this addendum.
