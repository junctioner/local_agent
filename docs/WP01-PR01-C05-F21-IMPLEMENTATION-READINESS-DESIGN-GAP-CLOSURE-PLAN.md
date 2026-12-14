# WP01 PR01 — Implementation Readiness and Design Gap Closure Plan

- Status: **DESIGN CLOSURE IN PROGRESS — NO RUNTIME IMPLEMENTATION AUTHORIZATION**
- Date: 2026-12-14
- Repository: `junctioner/local_agent`
- Source baseline: PR #102 head `ba00d579f7b98e884c2d8621d3c1eb642180fc5d`
- Working branch: `design/wp01-pr01-readiness-closure`
- Decision model: single project owner; separate reviewer appointment and multi-person approval are not project gates.
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.
- Scope: finite closure of design gaps before coding; no PR merge, runtime code, DDL, migration, database access, tests, credentials or process execution.

## 1. Executive decision

The design is substantial but does not yet constitute one coherent implementation baseline. The remaining work is finite and must be separated into:

1. **Design blockers** — unresolved or contradictory technical contracts that must be closed before the affected code is written.
2. **External facts / deployment gates** — facts that cannot be invented by design work and may block rollout or specific verifier claims, but do not necessarily block isolated component development.
3. **Implementation evidence** — golden vectors, adapter tests, migration tests and runtime observations that can only be produced after the relevant code is separately authorized.

Do not reopen already adopted C-01/C-02/C-03 decisions unless a concrete contradiction is found. Do not create more approval layers. Record the project owner's technical direction accurately; do not attribute it as an unprovided personal statement from another role holder.

## 2. Workstream boundaries

| Workstream | Design position | Coding consequence |
|---|---|---|
| TaskRevision digest / exact-read / logical schema | Core design baselines exist (C-01/C-02/C-03) | Preserve the exact contracts; close the compatibility and error/read-set details below before implementing the affected adapters. |
| TaskRevision persistence and migration | C1 direction adopted; migration-lineage compatibility remains unresolved | Do not implement or execute migrations until the C1 lineage/bootstrap and old-runner fence are closed. |
| PR01-E Launch Evidence verifier | AUTH-31.2.7/2.9 architecture contracts exist; actual R1-R8 readers/adapters are not present | Do not claim verifier implementation readiness. Component work may be split, but end-to-end verification remains blocked by its required capabilities and owner evidence. |
| PR01-F consistency checker | Separate design deliverable with remaining index/coverage/case/report reconciliation | Close its own finite checker design package; do not mix it into TaskRevision persistence coding. |

## 3. D01-D12 finite gap register

### D01 — TaskRevision ContractVersion compatibility

**Status: DESIGN SELECTOR RECONCILED; REGISTRY/VALIDATOR COMPATIBILITY NOT VERIFIED.**

- Adopted TaskRevision selector:
  `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`.
- The M2.9.3 TaskRevision example still uses `task-schema/1.0+canonical-json/1`, while the adopted digest baseline explicitly retains `rfc8785/1` and prohibits assuming `canonical-json/1` is its alias.
- The inspected source tree contains no TaskRevision ContractVersion registry/validator implementation; the current Domain error module only contains generic errors and `JCS_INPUT_INVALID`.

**Closure performed:** M2.9.3 §4.3 was amended on this working branch to use the exact three-part selector and explicitly prohibit aliasing the older `canonical-json/1` example. See the amended M2.9.3 document in this branch.

**Remaining:** the inspected source tree contains no TaskRevision ContractVersion registry/validator implementation. The code-level compatibility check cannot be claimed complete until that component exists and is inspected. Unknown or unmapped values remain fail-closed.

**Exit:** design selector consistency CLOSED; validator support evidence OPEN.

### D02 — TaskRevision predicate binding read set

**Status: CLOSED FOR THE CURRENT LAUNCH PREDICATE.**

AUTH-31.2.9 P-05 and §4.2 say exact Task revision/binding facts are conditional: read them only if an already-approved Launch predicate clause depends on them. The admitted Launch association currently uses Evidence.task_id + Evidence.execution_attempt_id, Attempt.task_id and event associations; it does not add a revision-specific or policy-binding predicate.

**Closure direction:** for the currently admitted Launch Evidence predicate, mark additional TaskRevision binding reads **EXCLUDED / NOT REQUIRED**. Do not invent a BindingRepository, table, field, FK, digest or projection fallback. The standalone TaskRevision exact-read port remains its own feature contract and continues to use the exact `(task_id, request_revision)` key.

**Closure performed:** appended a dated scope-closure addendum to C05-F03. AUTH-31.2.9 P-05/§4.2 controls; the current Launch predicate excludes extra TaskRevision binding reads. Reopen only if the approved predicate itself changes.

### D03 — Application read-error mapping

**Status: DESIGN CROSSWALK RECORDED; IMPLEMENTATION MAPPING PENDING.**

Existing event ReasonCodes are event-scoped and must not be reused for infrastructure read failures. The current source does not contain a complete Application read-error taxonomy.

**Closure direction:** keep valid absence as `None` only after a complete authoritative exact read in a valid snapshot. Define Application-scoped error identifiers (not Domain ReasonCodes and not new Evidence statuses) for:
- `TASK_REVISION_IDENTITY_MISMATCH` — positively established identity contradiction;
- `TASK_REVISION_CONTRACT_UNSUPPORTED` — unknown/unmapped ContractVersion;
- `TASK_REVISION_PAYLOAD_INVALID` — payload is positively invalid under a supported contract;
- `READ_UOW_UNAVAILABLE` — connection/UoW cannot be entered or read capability is unavailable;
- `READ_UOW_INVALIDATED` — established snapshot/connection becomes invalid;
- `READ_SET_INCOMPLETE` — required reader or required proof is incomplete;
- `READ_UOW_LIFECYCLE_VIOLATION` — repository used outside its owning active UoW;
- `READ_ADAPTER_FAILURE` — adapter failure not more specifically classified.

These identifiers are internal Application error identifiers only. Map them to the already-defined operation-level dispositions (FAIL, UNVERIFIABLE, UNAVAILABLE, INCOMPLETE, INVALID_ASSOCIATION) at the owning boundary. Do not create transport codes or global ReasonCodes by implication. Automatic retry is disabled by default; a separately classified transient retry, if later enabled, must create a new UoW and repeat the entire read set.

**Closure performed:** created C05-F22 with the Application-scoped identifier crosswalk, disposition mapping and no-automatic-retry default. Remaining work is to incorporate/confirm the crosswalk in the concrete M2.9.3 implementation contract and verify it against adapters once implemented.

### D04 — SQLite RO-UoW snapshot mechanism

**Status: CONCRETE SQLITE SNAPSHOT DESIGN RECORDED; REAL ADAPTER PROOF PENDING.**

AUTH-31.2.7 requires one connection, one stable snapshot, all reads after snapshot establishment, and no mixed snapshots. M2.9.2 already specifies WAL and read-only connections. The following is the selected implementation design direction for the future adapter:

1. Open exactly one SQLite connection in read-only URI mode for the RO-UoW; enable and verify `query_only=ON`. Do not expose the connection or cursor to Application code.
2. Require the supported database to be in the M2.9.2 WAL mode; if the required mode or sidecar access is unavailable, fail closed rather than silently changing journal mode.
3. Start an explicit deferred read transaction (`BEGIN`).
4. Immediately perform the first authoritative anchor read on that same connection: retrieve the unique `installation_id` from `installation_metadata`. This first read is the snapshot-establishment boundary. Require exactly one valid installation identity; missing/ambiguous/unreadable metadata makes the UoW unusable.
5. Only after the anchor read succeeds may the UoW expose its enlisted repositories or capture ledger head, Evidence, Attempt, Task, event pages, transaction metadata or profile metadata.
6. All repositories use that exact connection. No reconnect, second connection, nested UoW, cache or out-of-band read is permitted.
7. Exit with read-transaction rollback/close (no commit API); cleanup failure invalidates the attempt. Any invalidation discards every read result.
8. No automatic retry inside the UoW. If the caller is explicitly permitted to retry a classified transient failure, it creates a new UoW and repeats the complete read set from the beginning.

The anchor read and transaction behavior must be verified against the supported SQLite version and WAL configuration. If a real integration test disproves the snapshot guarantee, stop and revise the adapter design; do not weaken the one-snapshot invariant.

**Closure performed:** created C05-F23 selecting the read-only connection + explicit deferred read transaction + first authoritative installation-identity SELECT as the snapshot boundary. Adapter integration/fault-injection proof remains implementation evidence.

### D05 — C1 migration lineage and compatibility bootstrap

**Status: PARTIAL — F24 CONTRACT DRAFTED; F25 REPOSITORY SOURCE INVENTORY CLOSED, BUT RUNNER ATOMICITY / GUARD-BYPASS PROOF UNAVAILABLE.**

Preserve original v1-v6 migration artifacts and checksums. Do not rewrite an artifact that may have been published/applied; do not invent a v2 ledger row; do not assign a migration number until the lineage contract is reconciled with the runner.

**Closure direction for the next design revision:**
- A C1 lineage has an immutable manifest, exact physical baseline fingerprint, its own lineage/application ledger and a separately identified compatibility-bootstrap artifact.
- Bootstrap is permitted only from a positively classified supported baseline while Host is quiesced, all UoWs are closed, database ownership is exclusive, and a verified backup exists.
- Preserve the original `schema_migrations` ledger as historical evidence. The C1 runner selects artifacts exclusively from the active lineage manifest; `user_version` remains a consistency mirror, never a lineage selector.
- Establish a durable database-level compatibility fence as well as a version-aware runner check. At minimum, the fence must prevent the original runner from committing migration v2 on a C1 database (including a v2 ledger insertion) and prevent active Task/Revision/Conflict/Event/Projection graph creation while source disposition is `LEGACY_IMPORT_DEFERRED`. The fence must be installed atomically by bootstrap and must cause the old v2 transaction to roll back as a whole.
- The runner must refuse unknown lineage, unsupported manifest, mixed artifacts, checksum mismatch, missing/partial ledger, unexpected active graph, or unsupported baseline before exposing services.
- v2/v5/v6-applied databases retain their original lineage and are never relabelled as deferred. Any conversion requires a separate forward-remediation design.
- Keep `NO_LEGACY_SOURCE`, `LEGACY_IMPORT_DEFERRED` and `LEGACY_IMPORT_COMPLETED` distinct from migration progress and derived Host admission.

**Still unresolved and must be explicitly designed:** exact fence objects and trigger coverage; lineage manifest canonical bytes/digest framing; ledger precedence/freeze rules; bootstrap crash recovery; baseline fingerprints for every supported population; original runner transaction/ledger ordering; cross-process ownership; actual deployed artifact publication and database populations.

**Closure performed:** created C05-F24 specifying runner-level lineage selection, database-level v2 guard, deferred active-graph write guard and bootstrap ordering. C05-F25 then audited the complete repository tree at HEAD `6ead992edc04216657a492258074c8d84d885871`: no Migration Runner, registry/manifest implementation, v0001-v0006 modules or SQLite migration tests exist on that ref. M2.10.7 specifies the intended atomic transaction/rollback contract, but it is design text only. Therefore actual v2 atomicity and old-runner guard-bypass behavior cannot be source-verified. Repository-visible implementation inventory is closed; D05 remains partial. External artifact publication/deployed populations remain unknown. No DDL or migration execution in this design stage.

### F25 — Migration Runner and C1 compatibility fence source audit

**Status: REPOSITORY SOURCE INVENTORY CLOSED; IMPLEMENTATION ATOMICITY / OLD-RUNNER BYPASS NOT PROVEN.**

C05-F25 records the source audit. The audited branch has no migration runner, migration registry/manifest implementation, v0001-v0006 modules, or SQLite migration tests. M2.10.7 §§6.1-6.4 describe the intended static registry, checksum validation, one-transaction migration/ledger/user_version update, and rollback-on-failure contract; those requirements do not prove runtime behavior.

Consequences:
- v2 transaction atomicity: DESIGN-REQUIRED / IMPLEMENTATION-UNVERIFIED.
- old-runner ability to bypass or remove C1 guards: UNVERIFIED; no historical runner source is available.
- lineage selector and bootstrap recovery: design-only; no implementation evidence.
- P0-P7 population classification: design rule only; no executable classifier/tests.
- external artifact history and deployed database populations: UNKNOWN.

F24's two-fence model remains the design direction, but the database guard is defense-in-depth, not a proven barrier against an old runner with schema-modification privileges. D05 is not fully closed and C1 migration is not implementation-ready. See C05-F25 for exact inspected evidence and the test plan required once the runner/artifacts exist.

### D06 — Historical artifact and deployed-database population

**Status: EXTERNAL FACT UNKNOWN; NOT SOLVABLE BY DOCUMENT INFERENCE.**

Repository-side migration inventory is not proof of publication, packaging, distribution or deployment. Maintain per-database P0-P7 classification as UNKNOWN until supported evidence exists. This is a deployment/upgrade gate; it does not prevent isolated implementation against fresh, explicitly supported test databases once D05's design is closed.

### D07 — Digest golden vectors

**Status: IMPLEMENTATION-VALIDATION DELIVERABLE, NOT A DESIGN-BLOCKING GAP.**

The byte-exact formula is already a design baseline. Generate normative golden vectors from the approved formula during authorized implementation validation. Include positive, negative, Unicode, boundary, invalid input and version-change cases. Do not invent expected digests without executing an independently checked reference calculation.

### D08 — Cross-runtime digest agreement

**Status: IMPLEMENTATION-VALIDATION DELIVERABLE.**

Prove byte-for-byte and digest agreement for the supported runtime(s), canonicalization implementation and dependency versions. Pin the supported runtime/library matrix before claiming conformance.

### D09 — SQLite TEXT byte round-trip

**Status: ADAPTER IMPLEMENTATION EVIDENCE PENDING.**

Preserve the adopted strict UTF-8 application-level round-trip rule. Evidence must cover same-connection read, close/reopen, read-only path and isolated backup/restore. Do not claim evidence before the adapter exists and tests run.

### D10 — Digest uniqueness and revision semantics

**Status: DESIGN BASELINE CLOSED; IMPLEMENTATION TESTS PENDING.**

Preserve `UNIQUE(task_id, task_digest)`, immutable revision identity, same-payload/same-contract idempotency and integrity failure for matching digest with contradictory payload/version facts.

### D11 — Host startup, maintenance and recovery admission

**Status: DESIGN CONTRACT CLOSED; IMPLEMENTATION / CROSS-PROCESS EVIDENCE OPEN.**

C05-F26 consolidates F10/F13/F18/F20/F24 and M2.9.3 into one Host admission contract. Every process starts non-serving in `STARTING`; only a complete lineage, schema, source-inventory/disposition, data-graph, integrity and recovery preflight may expose services. Canonical Host modes are `STARTING`, `NORMAL_ACTIVE`, `MAINTENANCE_DEFERRED`, `MIGRATION_BLOCKED`, `RECOVERY_BLOCKED`, and `STOPPED_FOR_TRANSITION`. `LEGACY_IMPORT_DEFERRED` is source disposition, not Host mode; prior F10/F13 Host-mode wording is normalized accordingly.

Only `NORMAL_ACTIVE` admits normal RO-UoW and business writes. Deferred mode admits bounded maintenance diagnostics only; no TaskRevision reads, predicate RO-UoW, business writes or fresh task intake. Migration/import/restore requires request shutdown, UoW drain/close, exclusive transition, verified backup and full postchecks; every restart returns to `STARTING`. The initial deployment assumption is one Host process per database; a second process fails closed.

D11 is closed as a **design contract**, not as runtime implementation. Host lifecycle code, cross-process ownership if multi-process support is required, adapter behavior, fault-injection/backup/restore tests and operational evidence remain implementation/verification work. C05-F25's missing Runner and unknown external population evidence remain D05 dependencies; they are not silently declared closed by F26.

### D12 — Physical DDL and migration sequence

**Status: DESIGN FRAMEWORK CLOSED; PHYSICAL DDL / MIGRATION SEQUENCE NOT FROZEN; IMPLEMENTATION READINESS BLOCKED BY D05.**

C05-F27 reconciles physical ownership boundaries, original versus C1 ledger responsibilities, source inventory/disposition, the two-layer compatibility fence, transition ordering, backup/recovery requirements and population rules. This closes the D12 design framework only. It deliberately does not invent table names, columns, trigger SQL, manifest framing, migration ordinals or transaction boundaries.

D05 remains partial: F25 found no executable Migration Runner or original v1-v6 migration modules/tests on the audited ref. Original-v2 transaction atomicity and guard-bypass/drop behavior remain unverified. Therefore physical DDL and migration sequence are not frozen, and C1 migration is not implementation-ready or safe to execute. See C05-F27 for the exact open items and exit criteria.

## 4. PR01-E Launch Evidence external and implementation gates

The following are not silently folded into TaskRevision design:

- R1-R8 authoritative reader/UoW capabilities are not implemented in the inspected source tree.
- OSD-01 P-14 required event identity inventory, OSD-02 P-14 causal-reference inventory, and OSD-03 P-16 Evidence registration relation inventory remain owner-source inputs not received/verified.
- LA-01 durable Host process-creation observation remains blocked.
- AUTH-31.2.9 excludes TaskRevision-specific binding reads from the current Launch predicate unless an approved clause explicitly requires them; it does not waive the standalone TaskRevision exact-read contract.

These dependencies block a complete Launch Evidence verifier claim. They do not justify inventing event identities, causal edges, Evidence relationships or Host observations.

## 5. PR01-F Checker closure is a separate work package

PR01-F must have a separate finite closure record for:
- F2 v1 Index Schema alignment;
- full index/record coverage and the stated 117-record population;
- stable IDs, input/output schema and assertions for the 222 generated cases;
- FDR severity and report semantics;
- TV-010 / F6-TV-007 authoritative vector reconciliation;
- explicit UNVERIFIED semantics;
- end-to-end mapping from checker stages to FDR-001..023.

The 117 and 222 values are planning/source claims to be reconciled against the authoritative manifests; this document does not assert their completeness. Do not use the checker design gap as a reason to block unrelated TaskRevision persistence work.

## 6. Ordered execution plan

| Order | Work | Required result | Gate |
|---|---|---|---|
| 1 | D01 version selector consistency | Design selector reconciled in M2.9.3; validator implementation absent from inspected source | Before TaskRevision adapter integration |
| 2 | D02 Launch read-set exclusion | C05-F03 addendum records no extra revision-binding reader for current predicate | Closed at design level |
| 3 | D03 error crosswalk | C05-F22 defines Application-scoped mapping, no ReasonCode reuse, retry rule | Before read adapter implementation |
| 4 | D04 RO-UoW mechanism | C05-F23 selects concrete snapshot mechanism and adapter lifecycle | Before RO-UoW adapter implementation |
| 5 | D05 migration lineage/fence | C05-F24 contract + C05-F25 repository source inventory; actual v2 atomicity/guard bypass remain unverified | Before DDL/migration implementation |
| 6 | D11/D12 | D11 design contract closed by C05-F26; D12 remains dependent on D05 and is not ready to freeze | Before migration/Host integration |
| 7 | PR01-F closure package | Checker-specific design baseline | Before Checker implementation |
| 8 | D06 + PR01-E external evidence | Evidence intake and deployed population classification | Before corresponding rollout/verification claims |
| 9 | D07-D10 | Golden vectors and adapter conformance tests | During separately authorized implementation validation |

## 7. Readiness decision

- **TaskRevision digest / exact-read logical design:** substantially complete; D01 and D03 cross-contract closure remain.
- **TaskRevision persistence adapter:** not implementation-ready until D01, D03 and D04 are closed.
- **C1 migration implementation:** NOT READY until D05, D11 and D12 are closed.
- **PR01-E end-to-end Launch Evidence verifier:** NOT READY / BLOCKED until R1-R8, predicate/owner inputs and LA-01 are addressed.
- **PR01-F Checker:** design closure remains a separate finite task; no claim of full implementation readiness is made.
- **Whole PR01:** not ready for a blanket “start all coding” decision. Coding readiness must be granted per component, not by one aggregate label.

## 8. Explicit non-authorization

This plan does not authorize runtime source changes, DDL, migrations, database access, backups/restores, tests, PR merge, Draft-state transition, Executor activation, production credential issuance, OS process creation, Shell/PowerShell, file writes or network execution. It does not represent unknown external evidence as received or accepted.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.
