# WP01 PR01 — Author-Side Cross-Document Consistency Audit v2

- Status: AUTHOR-SIDE AUDIT COMPLETE WITH EXPLICIT OPEN FINDINGS; NOT INDEPENDENT REVIEW; NOT TECHNICAL-OWNER APPROVAL
- Branch: design/clea-v1-b01-ddl
- Audit date: 2026-12-15
- Scope: C-01 normative digest, C-02 exact-read and error/consumer candidates, C-03 schema/migration alignment, F01/F02/F05/F08 decision packet, M2.9.3, M2.10.6, WP06 and AUTH-31.4.1–4.3.
- No runtime code, DDL, migration, adapter, test, or production behavior changed.

## 1. Executive result

The current design set is materially more consistent after two corrections:
1. C-02 TaskRevisionStoredRecord now contains all seven persisted TaskRevision fields required by the M2.9.2 logical schema and adopted C05-F03 boundary.
2. C-02 WP06 no longer claims that WP03 already supplies an authoritative PolicyEvaluation read capability. It now correctly blocks WP06 admission until the owning contract defines that reader, query, lookup/uniqueness proof and same-Write-UoW enlistment.

The current fresh-only project-owner scope is also now recorded in the adoption record: create/use a new database under the new schema; do not import historical TaskStore rows; keep any old database outside the active path and never use it as fallback.

**Overall result: consistency improved, but C-02 and C-03 remain OPEN.** F01/F02 project-owner positions are adopted but technical-owner clauses remain pending. F05 adapter evidence and UTF-8 policy disposition remain open. F08 new database identity/manifest/anti-fallback contract remains open. Formal independent review and implementation authorization remain absent.

## 2. Exact audited branch artifacts

| Artifact | Current path | Current blob SHA / status |
|---|---|---|
| C-01 normative digest | docs/WP01-PR01-TASKREVISION-DIGEST-NORMATIVE-CONTRACT-v1.md | 53036b694527839e9456b7194b04cee53c53e867 |
| C-02 exact-read/UoW candidate v3 | docs/WP01-PR01-C02-TASKREVISION-EXACT-READ-PORT-UOW-CONTRACT-CANDIDATE-v3.md | 3f545e35b6d4d55b1a4d56b0de20cec50c190fcc |
| C-02 error/consumer candidate v3 | docs/WP01-PR01-C02-TASKREVISION-ERROR-TAXONOMY-AND-CONSUMER-CLOSURE-CANDIDATE-v3.md | afe27a48ad30a7ec0282c9345a24a33de76bcf4d |
| C-03 schema/migration candidate v2 | docs/WP01-PR01-C03-TASKREVISION-SCHEMA-AND-MIGRATION-ALIGNMENT-CANDIDATE-v2.md | 045d5199af6fbb8c1e871b92f2d6bf0a7425c061 |
| F01/F02/F05/F08 packet v1 | docs/WP01-PR01-F01-F02-F05-F08-CONSOLIDATED-TECHNICAL-DECISION-PACKET-v1.md | 6e7f24b0bd593aaf31550283c61e7d50291b0c44 |
| Owner adoption record | docs/WP01-PR01-PROJECT-OWNER-TECHNICAL-DECISION-ADOPTION-RECORD.md | 260078bf62cb4fd045f6f548fb44fe79bdeab21b |
| Closure queue | docs/WP01-PR01-REMAINING-TECHNICAL-CLOSURE-QUEUE.md | latest branch version must be read back at audit publication |

Control sources inspected:
- M2.9.3 Host Layering and Interface Contracts, blob 93b6963fbdd7d2ef993ad332c583842d45b29365.
- M2.10.6 WP01 Shared Contracts and Base Types, blob ef965a3053b50f062cbfd4bbd32dc37ca159f9c7.
- M2.10.11 WP06 Authorization Design, blob fd6dadc2c54f14b68696472afed89c1bfc0c72f6.
- AUTH-31.4.1 Policy Evaluation Authority and Snapshot Binding, blob dd7b107b6825f6c3552150075c3dbfa7ca6edb62.
- AUTH-31.4.2 Policy Evidence Producer/Source and Association, blob 17afdebfaab2a5310c4307378975a90a0253e159.
- AUTH-31.4.3 Policy Evaluation Read-Side and Historical Snapshot Availability, blob  (source read from readiness-closure branch; exact blob retained in its branch record).
- AUTH-31.2.7 RO-UoW Read-Side Integration Contract, blob 06430276611bdb9fa37254ca327e13c335419631.

## 3. Verified consistent decisions

### 3.1 Digest and ContractVersion

- C-01 specifies the only supported complete ContractVersion: task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1.
- C-01 uses exactly four logical inputs: complete ContractVersion, validated TaskId, positive request_revision, and exact JCS canonical UTF-8 payload bytes.
- source_type and created_at_utc are persisted TaskRevision metadata, not digest inputs.
- M2.10.6 HexDigest contract is 64 lowercase hexadecimal characters; C-01 output matches it.
- schema_version remains the persisted exact selector; no separate digest-profile column is added.
- PR01-D payload-only digest remains a separate digest domain.

Result: CONSISTENT.

### 3.2 Seven-field TaskRevision storage/read shape

M2.9.2 logical schema has seven persisted fields:
task_id, request_revision, task_digest, canonical_payload_json, schema_version, source_type, created_at_utc.

C05-F03 requires exact immutable revision identity and prohibits invented binding fields. The initial C-02 v3 five-field record was inconsistent with the adopted seven-field read boundary. It has been corrected to include source_type and created_at_utc. C-03 v2 and the corrected C-02 v3 now agree on the seven-field shape.

Result: CORRECTED; current candidate shape CONSISTENT.

### 3.3 Uniqueness and duplicate semantics

- M2.9.2 logical schema retains PRIMARY KEY(task_id, request_revision) and UNIQUE(task_id, task_digest).
- F02 project-owner position retains the unique constraint and defines duplicate resolution by exact task, canonical payload bytes and complete ContractVersion, not digest equality alone.
- Matching digest with contradictory payload or selector is an integrity contradiction, not an ordinary duplicate.
- Technical-owner clause approval remains pending.

Result: PROJECT-OWNER SEMANTICS CONSISTENT; TECHNICAL APPROVAL OPEN.

### 3.4 Fresh-only historical boundary

- Project-owner adoption record §2O adopts new-schema-only deployment, no historical TaskStore import, and old database outside the active path.
- C-03 v2 and F01/F02/F05/F08 packet now reflect that scope.
- Old M2.9.2 v2/v5 migration-chain conflict is not solved by a fake ledger entry or by skipping v2. Under the current project scope, old database compatibility/import is out of scope; any future requirement reopens F08/F19/F20 as a separate approved project.
- New database baseline/manifest identity, exact path/identity fencing, and no-fallback behavior remain to be owner-defined.

Result: PROJECT SCOPE CONSISTENT; NEW-BASELINE OPERATING CONTRACT OPEN.

## 4. Open findings / blockers

### AUD-01 — C-02 Application error identifiers

F04 adopts semantic distinctions and prohibits repurposing event-scoped ReasonCodes. It leaves exact Application identifiers and owner mapping open. The C-02 error candidate proposes a closed M2.9.3 Application error vocabulary, but those identifiers are author-side proposals only. They require explicit M2.9.3 owner adoption through the normal contract process. They are not existing codes and must not be implemented yet.

### AUD-02 — C-02 binding read-set

F03 adopts the no-invention boundary, but the complete predicate-to-reference/read-capability/association matrix remains open. No generic BindingRepository, new TaskRevision column, or inferred FK may be introduced. M2.9.3 owner must name each required reference, owner, reader, exact key and association predicate or explicitly exclude it with rationale.

### AUD-03 — WP06 PolicyEvaluation read capability

AUTH-31.4.1 identifies the canonical Host-authored policy.evaluated@2 event and exact evaluation_id + task_id + request_revision binding. AUTH-31.4.2 rejects Policy Evidence source/association admission. AUTH-31.4.3 states that there is no dedicated policy read repository, exact lookup method/query, payload extraction contract, lookup index, or physical uniqueness proof; the policy event's semantic evaluation_id uniqueness is not itself a physical exact-read proof.

Therefore WP06 cannot assume that WP03 already supplies an authoritative PolicyEvaluation reader. The owner must define a read-only event query capability and prove exact evaluation/decision-event resolution and uniqueness within the actual admission Write UoW, or provide another approved source. Until then, WP06 authorization admission is blocked as incomplete.

### AUD-04 — F05 database encoding policy and adapter evidence

F05 adopted the application-level equality between original canonical UTF-8 bytes and strict UTF-8 encoding of exact adapter-returned TEXT. It also requires TEXT storage class, close/reopen, RO connection and backup/restore tests. The UTF-8-only database encoding policy is proposed in the F01/F02/F05/F08 packet but is not yet owner-adopted. Regardless of encoding policy, adapter-level byte equality evidence remains mandatory and has not been executed.

### AUD-05 — C-03 lowercase digest physical enforcement

The logical SQL check length(task_digest)=64 does not enforce lowercase hex. M2.10.6 HexDigest and C-01 require lowercase ASCII hex. Application/domain validation is mandatory. Whether the fresh baseline adds a lowercase-hex CHECK remains a physical schema-owner decision; no migration/DDL change is authorized.

### AUD-06 — F08 new baseline identity and anti-fallback

Fresh-only/no-import scope is project-owner adopted. The M2.9.2/Host owners still need to define the new baseline/manifest identity, database creation-vs-open semantics, path/identity fencing, no-fallback behavior, backup/restore and startup admission. No filesystem path or artifact identifier is invented here.

### AUD-07 — Independent review and implementation authorization

The current audit is by the preparation author and is not independent. The project owner must appoint a reviewer who is not the author of the material. WP01 E1 remains NOT PASSED. TaskRevision implementation authorization and schema/migration implementation authorization remain NOT GRANTED.

## 5. Required owner dispositions to exit C-02/C-03

M2.9.3/TR-READ owner:
1. adopt/revise C-02 dual-UoW exact-read Protocol and seven-field record;
2. adopt/revise the closed Application error representation and mapping;
3. provide complete WP05/WP06 predicate-to-read-set/association matrix;
4. define the PolicyEvaluation exact read capability and same-Write-UoW enlistment;
5. confirm retry=false default and no cross-snapshot composition.

M2.9.2 Schema/Migration owner:
1. approve seven-field TaskRevision schema and exact constraints;
2. confirm ContractVersion registry compatibility;
3. decide lowercase-hex physical CHECK versus application-only enforcement;
4. approve UTF-8-only database encoding policy or define supported encoding matrix;
5. define the fresh-only new baseline/manifest and database identity/no-fallback contract.

TR-DIGEST owner:
1. confirm C-01 digest profile and canonical byte source;
2. confirm the F05 adapter byte boundary and evidence protocol.

## 6. Gate snapshot

| Gate | Status |
|---|---|
| C-01 digest specification | Closed at project-owner decision level; independent review pending |
| C-02 exact read / error / consumer contract | OPEN |
| C-03 TaskRevision schema alignment | OPEN |
| F01 project-owner mapping | Adopted; technical-owner approval pending |
| F02 project-owner duplicate semantics | Adopted; technical-owner approval pending |
| F05 acceptance criteria | Adopted; encoding policy and adapter evidence pending |
| F08 fresh-only/no-import project scope | Project-owner adopted; new baseline/anti-fallback technical contract pending |
| C-04 independent reviewer | Not appointed |
| WP01 E1 | NOT PASSED |
| TaskRevision implementation authorization | NOT GRANTED |
| Schema/migration implementation authorization | NOT GRANTED |

## 7. Audit conclusion

The current branch is a coherent author-side design candidate set for continuing owner closure. It is not yet a complete executable specification. The most material remaining blockers are owner-authored C-02 read/error/binding contracts, WP06 PolicyEvaluation read-side capability, M2.9.2 fresh-baseline/encoding/constraint decisions, F05 adapter evidence, and independent review.

No code, DDL, migration, adapter or tests were generated or executed in this audit. The next work must close the owner decisions against the exact revisions above, then conduct formal independent review. Implementation must remain blocked until the explicit implementation authorization is recorded.
