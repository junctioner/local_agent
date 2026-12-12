# PR01-F.7.36 — F7.30 Atom-Level Exact Source-Anchor Reassignment and Independent Atomicity Verification: F723-LA-035

- Workstream: WP01 / PR01-F
- Target: PR #102 Draft branch
- Parent register: PR01-F.7.30
- Prior stage: PR01-F.7.35
- Scope: F723-LA-035 — RO-UoW lifecycle, one-connection/stable-snapshot guarantees, repository enlistment, read-only capability separation, invalidation and retry boundaries
- Change class: documentation-only source-anchor and atomicity audit
- Result: **PARTIAL — 40/60 PROPOSED F730-LA035 CANDIDATES ACCEPTED AT DOCUMENTATION LEVEL; 8 REQUIRE FURTHER ATOMIZATION, 10 ARE DUPLICATE/OVERLAPPING, AND 2 ARE CONDITIONAL. ADAPTER CONFORMANCE AND GLOBAL ACCEPTANCE REMAIN UNRESOLVED.**

## 1. Determination

F7.30 proposes 60 child-of-child candidates under F728-LA035-01 through -12 and -14. This stage re-fetched the controlling AUTH-31.2.7 source from the target branch, verified its Blob SHA against the F7.28/F7.30 pin, assigned narrow line anchors, and assessed whether each candidate has one independently assessable proposition.

The 40 accepted count is local to this parent group and means only that the proposed proposition is sufficiently atomic and directly anchored in the design contract. It does not establish that a reader, adapter, connection, snapshot, or invalidation mechanism exists or conforms. The 60 candidates are not a global AUTH-31 denominator.

F728-LA035-13 was separately reviewed as a leaf candidate; it is not included in the 60 proposed child-of-child candidates.

## 2. Source revision pin

| Source | Document | Blob SHA | Lines |
|---|---|---|---:|
| S07 | AUTH-31.2.7 — M2.9.3 ReadOnlyUnitOfWork Read-Side Integration Contract Closure | `06430276611bdb9fa37254ca327e13c335419631` | 435 |

S07 was re-fetched from the exact PR #102 branch. Its Blob SHA matches the F7.28/F7.30 pinned revision. The line anchors below refer to this exact revision and are 1-based.

## 3. Candidate-by-candidate review

Disposition vocabulary:
- **ACCEPTED_ATOMIC** — one independently assessable design proposition with a direct, narrow source anchor.
- **DUPLICATE / OVERLAP** — same obligation is already represented by a canonical atom or another parent; retain a cross-reference, not another denominator entry.
- **COMPOUND — SPLIT REQUIRED** — source supports the requirement, but the candidate contains multiple independently testable conditions.
- **CONDITIONAL** — applies only if the approved predicate explicitly requires the capability; do not count as an unconditional Launch read requirement.

### 3.1 F728-LA035-01 — attempt, UoW, connection and snapshot cardinality

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA035-01-01 — one verification attempt | §4 L71 | **ACCEPTED_ATOMIC** — one verification attempt enters exactly one RO-UoW. |
| F730-LA035-01-02 — one UoW | §4 L71 | **ACCEPTED_ATOMIC** — retained as the single-UoW ownership proposition; do not reinterpret “one attempt” as permission for multiple UoWs. |
| F730-LA035-01-03 — one connection | §4 L72 | **ACCEPTED_ATOMIC** — one Infrastructure-owned SQLite connection per RO-UoW, with enlisted readers bound to it. |
| F730-LA035-01-04 — one stable snapshot | §4 L73 | **ACCEPTED_ATOMIC** — all authoritative observations used by the attempt belong to one adapter-established logical snapshot. |

The source separately states attempt/UoW cardinality, connection cardinality and snapshot consistency. These are independently assessable dimensions and are not collapsed into one compound atom.

### 3.2 F728-LA035-02 — snapshot-before-facts, head ordering and enlistment

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA035-02-01 — snapshot before authoritative facts | §4 L74 | **DUPLICATE / OVERLAP** — same snapshot-before-facts rule as the canonical F730-LA035-01-04 snapshot boundary; preserve as a cross-reference, not a second count. |
| F730-LA035-02-02 — capture head after snapshot | §4 L75 | **ACCEPTED_ATOMIC** — ledger head and related integrity metadata are read only after snapshot establishment. |
| F730-LA035-02-03 — enlist every required reader | §4 L76 | **ACCEPTED_ATOMIC** — every reader required by the approved predicate is exposed through and enlisted in the active RO-UoW. |

### 3.3 F728-LA035-03 — read-only capability, escape, lazy mutation and mixed snapshots

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA035-03-01 — read-only capability | §4 L77 | **DUPLICATE / OVERLAP** — broad parent-level summary of the concrete capability prohibitions in F730-LA035-12-01 through -12-04 and the read-only event-reader boundary in F728-LA035-13. Do not count both summary and specific prohibitions. |
| F730-LA035-03-02 — no connection escape | §4 L78 | **DUPLICATE / OVERLAP** — general prohibition summarized by the independently reviewable escape mechanisms in F730-LA035-11-01 through -11-05. Keep as the parent summary/cross-reference. |
| F730-LA035-03-03 — no lazy mutation | §4 L79 | **ACCEPTED_ATOMIC** — reads cannot cause persistent repair, projection rebuild, event append, access-time update or other mutation. |
| F730-LA035-03-04 — no mixed snapshots | §4 L80 | **DUPLICATE / OVERLAP** — consequence of the canonical one-stable-snapshot requirement at F730-LA035-01-04; do not count the same snapshot invariant twice. |

### 3.4 F728-LA035-04 — failure, reuse, nesting and bounded lifetime

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA035-04-01 — failure is not absence | §4 L81 | **DUPLICATE / OVERLAP** — general fail-closed rule already represented by the cross-parent F728-LA036-05 failure-is-not-absence family. Keep a cross-reference; do not add another count under LA-035. |
| F730-LA035-04-02 — no cross-attempt reuse | §4 L82 | **DUPLICATE / OVERLAP** — the complete discard/restart obligations are represented by F728-LA036-08 and the specific invalidation/retry atoms under LA-035-09. |
| F730-LA035-04-03 — no nested UoW | §4 L83 | **ACCEPTED_ATOMIC** — the same verification decision cannot enter a second RO-UoW for a required reader. |
| F730-LA035-04-04 — bounded UoW lifetime | §4 L84 | **DUPLICATE / OVERLAP** — same bounded-lifetime proposition as F730-LA035-07-04; retain one canonical atom. |

### 3.5 F728-LA035-05 — factory injection and usable entry

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA035-05-01 — injected factory | §5.1 L90 | **ACCEPTED_ATOMIC** — Application Service obtains the RO-UoW from the injected ReadOnlyUnitOfWorkFactory and does not instantiate Infrastructure objects. |
| F730-LA035-05-02 — usable active context | §5.1 L92-L93 | **ACCEPTED_ATOMIC** — successful entry returns a usable active read context governed by the adapter lifecycle contract. |
| F730-LA035-05-03 — fail before use when entry is unusable | §5.1 L92-L94 | **ACCEPTED_ATOMIC** — unsuccessful entry fails before the Application Service treats the UoW as usable. This is the negative branch of the entry contract, not permission to return an empty result. |
| F730-LA035-05-04 — partial initialization is not exposed as ready | §5.1 L96 | **ACCEPTED_ATOMIC** — partially initialized UoW must not expose repositories as ready; entry failure is not an empty database result. |

### 3.6 F728-LA035-06 — explicit snapshot establishment

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA035-06-01 — identify exact snapshot-establishment operation | §5.2 L100-L102 | **ACCEPTED_ATOMIC** — adapter contract identifies the first authoritative operation establishing the stable snapshot. |
| F730-LA035-06-02 — explain shared-snapshot behavior | §5.2 L100 | **ACCEPTED_ATOMIC** — adapter contract explains why later enlisted reads observe the same snapshot. |
| F730-LA035-06-03 — connection creation alone is insufficient | §5.2 L102 | **ACCEPTED_ATOMIC** — connection creation alone is not assumed to establish a stable snapshot. |
| F730-LA035-06-04 — query_only alone is insufficient | §5.2 L102 | **ACCEPTED_ATOMIC** — setting query_only alone is not assumed to establish a stable snapshot. |

The source also rejects treating Python context-manager entry alone as proof of snapshot establishment. That remains part of the same adapter-defined establishment rule; no new atom or SQLite mechanism is invented.

### 3.7 F728-LA035-07 — stable view and lifetime

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA035-07-01 — one logical view | §5.3 L116-L117 | **DUPLICATE / OVERLAP** — same stable-snapshot obligation as F730-LA035-01-04; do not count again. |
| F730-LA035-07-02 — concurrent-commit isolation | §5.3 L118 | **ACCEPTED_ATOMIC** — a concurrent commit after the snapshot boundary cannot leak into only some reads. |
| F730-LA035-07-03 — no snapshot refresh/swap | §5.3 L121 | **ACCEPTED_ATOMIC** — a repository cannot refresh or replace its connection/snapshot during the attempt. |
| F730-LA035-07-04 — bounded active lifetime | §5.3 L123 | **DUPLICATE / OVERLAP** — same bounded-lifetime rule as F730-LA035-04-04; retain one canonical atom. |

### 3.8 F728-LA035-08 — normal exit and cleanup

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA035-08-01 — resource release | §5.4 L127 | **COMPOUND — SPLIT REQUIRED** — source requires release of snapshot/transaction resources and closure of the single connection. These are separate cleanup outcomes and must be separately assessable. |
| F730-LA035-08-02 — no write/commit event | §5.4 L129 | **COMPOUND — SPLIT REQUIRED** — source separately says RO-UoW exposes no commit, cleanup creates no application write transaction, and no audit event is persisted. Split only into independently testable prohibitions; do not infer that a particular rollback mechanism is selected here. |
| F730-LA035-08-03 — cleanup failure propagation | §5.4 L131 | **COMPOUND — SPLIT REQUIRED** — do not swallow an application exception; cleanup failure blocks success; owner-defined disposition is surfaced. These are related but separately testable exception/cleanup outcomes. |

### 3.9 F728-LA035-09 — invalidation and retry boundary

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA035-09-01 — invalidation observable | §5.5 L135 | **ACCEPTED_ATOMIC** — adapter/UoW makes snapshot or transaction invalidation observable to the application layer. |
| F730-LA035-09-02 — no successful read after invalidation | §5.5 L138 | **ACCEPTED_ATOMIC** — after invalidation no further read contributes to a successful decision. |
| F730-LA035-09-03 — discard prior values | §5.5 L139-L140 | **ACCEPTED_ATOMIC** — previously read objects/pages and cached values are discarded for decision purposes. The two adjacent lines express one discard obligation, not two atoms. |
| F730-LA035-09-04 — retry only in a new UoW | §5.5 L142 | **COMPOUND — SPLIT REQUIRED** — retry begins in a new RO-UoW and repeats the entire read set. Preserve both independently testable conditions; do not carry forward prior pages or partial results. |

### 3.10 F728-LA035-10 — repository binding and lifetime

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA035-10-01 — reader bound to owning UoW | §6.1 L148 | **ACCEPTED_ATOMIC** — every exposed reader is constructed/bound as a member of its owning UoW and uses its connection/snapshot. |
| F730-LA035-10-02 — no independent session | §6.1 L151 | **ACCEPTED_ATOMIC** — a repository cannot be used as an independent session outside its owning UoW. |
| F730-LA035-10-03 — no reconnect | §6.2 L169 | **DUPLICATE / OVERLAP** — same reconnect prohibition as F730-LA035-11-05; retain one canonical escape-mode atom. |
| F730-LA035-10-04 — no independent close | §6.1 L154 | **ACCEPTED_ATOMIC** — repository cleanup cannot independently close the UoW-owned connection. |
| F730-LA035-10-05 — no post-exit use | §6.2 L168 | **ACCEPTED_ATOMIC** — a repository cannot retain a connection after its UoW exits. |
| F730-LA035-10-06 — invalid/inactive state detectable | §6.1 L156 | **ACCEPTED_ATOMIC** — application can identify invalid/inactive UoW use. |

### 3.11 F728-LA035-11 — concrete connection-escape modes

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA035-11-01 — no repository-factory escape | §6.2 L163 | **ACCEPTED_ATOMIC** — repository factory cannot create its own connection during a read. |
| F730-LA035-11-02 — no general-connection-factory escape | §6.2 L164 | **ACCEPTED_ATOMIC** — repository method cannot call a general connection factory. |
| F730-LA035-11-03 — no helper/out-of-band read escape | §6.2 L165 | **ACCEPTED_ATOMIC** — helper cannot perform an out-of-band SELECT. |
| F730-LA035-11-04 — no lazy-load second-connection escape | §6.2 L166 | **ACCEPTED_ATOMIC** — lazy property cannot fetch related data through a second connection. |
| F730-LA035-11-05 — no cached-connection/reconnect escape | §6.2 L167-L169 | **COMPOUND — SPLIT REQUIRED** — candidate conflates cached connection from another UoW (L167) with silent reconnect after connection loss (L169). Split these into distinct atoms; the reconnect half duplicates F730-LA035-10-03. The cached-connection half is a separately assessable escape mode. |
| F730-LA035-11-06 — adapter prevention/detection evidence | §6.2 L171 | **COMPOUND — SPLIT REQUIRED** — real adapter tests must demonstrate same-connection enlistment and rejected/detected escape attempts. This is implementation evidence across multiple escape modes, not a single design-only capability atom. |

### 3.12 F728-LA035-12 — prohibited writable capabilities

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA035-12-01 — no writable Repository Protocol | §6.3 L175-L176 | **ACCEPTED_ATOMIC** — verifier receives no writable Repository Protocol. |
| F730-LA035-12-02 — no writable UoW/factory | §6.3 L177 | **ACCEPTED_ATOMIC** — verifier receives no writable UnitOfWork or UnitOfWorkFactory. |
| F730-LA035-12-03 — no raw connection/SQL/cursor | §6.3 L178-L179 | **COMPOUND — SPLIT REQUIRED** — connection factory/raw SQLite connection and direct SQL/cursor access are separate capability classes. Split into separately assessable prohibitions. |
| F730-LA035-12-04 — no repair/write service | §6.3 L180 | **ACCEPTED_ATOMIC** — verifier receives no generic Infrastructure service capable of writing or repairing records. |

F730-LA035-03-01 remains a parent-level read-only summary and is not counted in addition to these specific prohibitions.

### 3.13 F728-LA035-13 — read-only event-reader separation (leaf candidate)

| Existing leaf | Exact S07 anchor | Disposition |
|---|---|---|
| F728-LA035-13 | §6.3 L184 | **ACCEPTED_ATOMIC — LEAF** — read-side audit-event capability must be distinct from writable AuditEventRepository; writable read_after exposure does not authorize append capability exposure to the verifier. |

This is a capability-separation proposition, not proof that a separate event reader already exists. It is not counted in the 60 F730 candidates and must not be double-counted as the event-reader enlistment atom under LA035-14.

### 3.14 F728-LA035-14 — predicate-driven read-set capabilities

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA035-14-01 — Task reader | §7 table L192 | **ACCEPTED_ATOMIC** — Task identity/authoritative record is read through the same RO-UoW. |
| F730-LA035-14-02 — exact revision/binding reader | §7 table L193; §7.1 L207-L209 | **COMPOUND — SPLIT REQUIRED** — exact immutable Task revision and the predicate-referenced binding facts are distinct read facts/capability obligations. Split without inventing a new revision or binding field. |
| F730-LA035-14-03 — Evidence reader | §7 table L194 | **ACCEPTED_ATOMIC** — Evidence authoritative facts are read through the same RO-UoW under the owning Evidence contract. |
| F730-LA035-14-04 — Attempt reader | §7 table L195 | **ACCEPTED_ATOMIC** — Attempt identity, task association and predicate-required lifecycle facts are read through the same RO-UoW. |
| F730-LA035-14-05 — event reader | §7 table L196 | **ACCEPTED_ATOMIC** — complete ordered event prefix capability is enlisted in the same RO-UoW under AUTH-31.2.6. |
| F730-LA035-14-06 — ledger-head reader | §7 table L197 | **ACCEPTED_ATOMIC** — captured head and required installation/genesis metadata are read in the same RO-UoW after snapshot establishment. |
| F730-LA035-14-07 — transaction-group reader | §7 table L198 | **ACCEPTED_ATOMIC** — transaction-group metadata and complete membership proof are read in the same RO-UoW under AUTH-31.2.6. |
| F730-LA035-14-08 — hash-profile reader | §7 table L199 | **ACCEPTED_ATOMIC** — genesis/profile metadata required for event-chain verification is read in the same RO-UoW. |
| F730-LA035-14-09 — projection reader | §7 table L200 | **CONDITIONAL** — only projections required by the approved predicate are included; derived data cannot replace authoritative source. Not an unconditional Launch reader. |
| F730-LA035-14-10 — legacy-result reader | §7 table L201 | **CONDITIONAL** — legacy results are read only if an approved predicate explicitly requires them. No reader or predicate expansion is authorized. |

The §7 table is a capability inventory, not proof of implementation. The current-baseline column explicitly records several read-only capabilities as absent or not separately enlisted.

## 4. Cross-parent deduplication and atomization controls

1. F730-LA035-02-01, -03-04 and -07-01 all express the snapshot-before-facts/same-snapshot invariant. Keep the canonical one-stable-snapshot proposition at F730-LA035-01-04 and retain the others as cross-references.
2. F730-LA035-03-01 is a summary of specific forbidden writable capabilities; do not count it alongside F730-LA035-12 atoms.
3. F730-LA035-03-02 is the general escape summary; count concrete escape modes under F730-LA035-11 instead.
4. F730-LA035-04-01 overlaps the F728-LA036 failure-is-not-absence family. F730-LA035-04-02 overlaps the complete retry/discard obligations under F728-LA036-08.
5. F730-LA035-04-04 and -07-04 are one bounded-lifecycle requirement.
6. F730-LA035-10-03 and the reconnect portion of -11-05 are one no-reconnect prohibition. The cached-connection-from-another-UoW case is distinct and must retain its own atom.
7. F728-LA035-13 (read-only event-reader separation) and F730-LA035-14-05 (event reader enlisted in the read set) are different propositions; do not merge them or count either twice.
8. Conditional projection and legacy-result readers remain conditional on the approved predicate. Their appearance in the read-set inventory does not make them mandatory for every Launch verification.

## 5. Requirement versus implementation evidence

S07 defines design requirements and expressly states that adapter conformance is not established.

- The adapter must identify and prove the snapshot-establishment mechanism; connection creation, query_only, and context-manager entry alone are not accepted as proof (S07 §5.2 L100-L112).
- Same-connection binding, escape prevention/detection and invalidation observability require actual adapter evidence (S07 §6.1-L6.2; §10).
- Evidence, Attempt, exact Task revision/binding, event, head, transaction-group and profile read capabilities are not all currently exposed by RO-UoW (S07 §7 table L192-L201).
- Adapter-level SQLite integration tests are required; this stage does not run or claim them.
- No concrete SQLite pragma, journal mode, isolation level, lock mode, timeout, retry count, Protocol signature, SQL, schema field or repository method is selected or created.

## 6. Traceability, readiness and safety gates

- Per-atom direct Trace IDs: **UNRESOLVED / NONE ESTABLISHED**.
- Exact FDR mapping: **UNRESOLVED** absent direct rule-level evidence.
- Exact TV/F6 subcase mapping: **UNRESOLVED**.
- Full AUTH-31 source/claim denominator: **UNKNOWN**.
- Full required-edge denominator: **UNKNOWN**.
- PR01-E Evidence Verification Exit Gate: **NOT PASSED**.
- Launch Evidence verification: **NOT READY / BLOCKED**; LA-01 remains BLOCKED.
- No F2/F3/F4 index, FDR, schema, fixture, test, CI or runtime artifact is modified.
- No checker, reader, adapter, snapshot mechanism or database operation is implemented or tested.
- No owner evidence or adapter conformance is claimed.
- Executors remain disabled; `execution_enabled=false`.
- PR #102 remains Open / Draft / Unmerged.

## 7. Result and next stage

**F7.36 result: PARTIAL — 40/60 PROPOSED F730-LA035 CANDIDATES ACCEPTED AT DOCUMENTATION LEVEL; 8 REQUIRE FURTHER ATOMIZATION, 10 ARE DUPLICATE/OVERLAPPING, AND 2 ARE CONDITIONAL. ADAPTER CONFORMANCE AND GLOBAL ACCEPTANCE REMAIN UNRESOLVED.**

Completed:
1. Re-fetched S07 and verified its pinned Blob SHA.
2. Reviewed all 60 proposed F730-LA035 candidates against exact source lines.
3. Assigned direct anchors and separated accepted atomic propositions from duplicate/overlapping, compound and conditional candidates.
4. Reviewed F728-LA035-13 as a separate leaf proposition.
5. Preserved the distinction between documented contract requirements and absent adapter/owner proof.

Not completed:
1. Further split the seven compound candidates and update their stable atom lineage in a later reconciliation stage.
2. Reconcile cross-parent duplicates against the full AUTH-31 claim/edge universe.
3. Establish exact Trace/FDR/TV/F6 mappings.
4. Obtain adapter implementation evidence and run the separately authorized integration acceptance work.

Next: **PR01-F.7.37 — F7.30 Atom-Level Exact Source-Anchor Reassignment and Independent Atomicity Verification: F723-LA-036** (application orchestration, complete read-set coverage, valid absence versus read failure, failure taxonomy and retry).

---

Documentation-only. No implementation, schema change, test/CI execution, database operation, Executor activation, production side effect, PR merge or Draft-state change is authorized.
