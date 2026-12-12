# PR01-F.7.11 — Index Schema Reconciliation Decision Packet

- Workstream: WP01 / PR01-F
- Status: **DECISION PACKET COMPLETE — RECOMMENDED PATH A; NO NORMATIVE SOURCE OR INDEX MUTATED**
- Date: 2026-12-12
- Target: PR #102 Draft, branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Issue: IDX-01 — populated v1 index contains undeclared nested `source_baseline` properties
- Decision scope: documentation-format reconciliation only
- Authority boundary: this packet recommends a migration; it does not amend F2, rewrite the populated index, or authorize checker implementation

## 1. Executive decision

**Recommended decision: Path A — retain the F2 v1 strict schema and remove the two undeclared inventory arrays from the v1 index's `source_baseline` object in a separately authorized migration.**

The existing trace records already carry the source path and full Git blob SHA through the required `source_artifact` and `source_revision` fields. A direct comparison of the current 11 inventory entries against all 117 records found:

- 11 inventory rows;
- 10 unique `(path, blob_sha)` pairs (one source pin is listed in both inventory groups);
- 10 unique source path/SHA pairs represented by record-level `source_artifact` + `source_revision`;
- zero inventory pairs absent from the record-level source references;
- zero additional record-level source pairs outside the inventory set.

Thus the two extra arrays are redundant as an index-level pin inventory. Removing them does not remove any unique path/SHA pin from the populated index's record graph. The historical distinction between the original and expanded inventory groups remains documented by F3/F4 and the subsequent review artifacts; it is not needed as an undeclared v1 schema property.

This is a recommendation, not a completed migration. The current index remains unchanged and remains schema-invalid under F2 v1 until the authorized migration is separately performed and independently checked.

## 2. Authoritative baseline and source pins

The decision was prepared against the following exact artifacts fetched from the PR #102 target branch:

| Artifact | Blob SHA | Use |
|---|---|---|
| F2 — Traceability Index Schema and Contract Drift Rule Catalog | `feab094417b2fc341b482c5c12dd7ae3b152cf18` | Normative v1 schema and unknown-field rejection |
| Populated v1 index — `docs/pr01f-traceability-index.v1.json` | `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb` | Actual nested fields and record-level source references |
| F3 — Traceability Index Population and Coverage Reconciliation | `3d23cd77015d1bd81a79095e4e83843035abd6a2` | Initial inventory and explicit coverage limitations |
| F4 — Authority, Digest, Predicate and Read-Side Traceability Expansion | `490828debc4aae6e7c9d33854a83025c6df1b824` | Expansion history and 117-record scope |
| F7.3 — Deterministic Contract and Traceability Closure | `35f0a2c0c3d71f2782e28408463bc0fdd115409a` | C02 structural schema ERROR treatment |
| F7.9 — Design Consolidation and Implementation Readiness Gap Assessment | `7956397b176a6f4c38c9362a248217506f0effdf` | IDX-01 statement and prior alternatives |
| F7.10 — Independent Audit of F7.9 Consolidation | `cddb6e0614e1165f70bdf96262d2b174189e6271` | Independent confirmation of IDX-01 |

PR #102 was re-read before preparing this packet: Open, Draft, unmerged; base `main`; head branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`; head SHA `33f4bb225233a64e67cad300eaf8dc868f3a4535`.

## 3. Exact mismatch

### 3.1 F2 v1 contract

F2 §3.1 defines:
- schema identifier `pr01f.traceability-index`;
- `schema_version: 1`;
- unknown fields are rejected in schema version 1;
- future schema revisions must explicitly define compatibility.

F2 §3.3 shows the `source_baseline` object with exactly these two properties:
- `branch`;
- `reviewed_head`.

F2 §3.2 separately requires each trace record to carry:
- `source_artifact`: exact repository-relative path;
- `source_revision`: full 40-character Git blob SHA.

### 3.2 Actual populated index

The actual `source_baseline` has four properties:
- `branch`;
- `reviewed_head`;
- `source_artifacts` — array of four `{path, blob_sha}` objects;
- `expanded_sources` — array of seven `{path, blob_sha}` objects.

The last two properties are not declared by F2 v1. Under the F2 strict unknown-field rule, this is a structural schema violation, not a source-admission change and not an FDR-001/FDR-002 finding. F7.3 classifies the issue as C02 structural schema ERROR; F7.10 independently confirms that classification.

### 3.3 Record-level pin reconciliation

A structural comparison of the current JSON produced the following result:

| Reconciliation item | Result |
|---|---:|
| Trace records | 117 |
| Rows across both inventory arrays | 11 |
| Unique inventory path/SHA pairs | 10 |
| Unique path/SHA pairs in record-level source fields | 10 |
| Inventory pairs missing from record-level fields | 0 |
| Record-level source pairs absent from inventory | 0 |

The comparison used exact string equality for the repository path and full blob SHA. It did not infer equivalence from filenames, document titles or approximate content.

**Finding:** the two extra arrays duplicate a source-pin inventory already represented in the trace records. They do not add a unique source path/SHA pair to the current index.

## 4. Options evaluated

### Path A — Preserve strict v1 and remove the redundant nested arrays

Migration target for `source_baseline`:

```json
"source_baseline": {
  "branch": "design/wp01-pr01-e-auth-08-authorization-schema-closure",
  "reviewed_head": "<existing reviewed commit SHA>"
}
```

The existing record-level `source_artifact` and `source_revision` values remain unchanged. The index schema identifier and version remain `pr01f.traceability-index` / `1`.

**Advantages**
- Conforms to the already-defined F2 v1 contract.
- Avoids a new schema version and compatibility matrix.
- Preserves all 10 unique source path/SHA pins because they are already present in the records.
- Avoids inventing a new sidecar format or a second source-of-truth inventory.
- Keeps the record-level provenance model aligned with F2 §3.2.

**Trade-offs**
- The index-level distinction between the original four-entry group and expanded seven-entry group is no longer represented as separate arrays.
- A checker that needs a source inventory must derive the distinct path/SHA set from records, rather than reading a separate top-level inventory.
- The historical progression remains available in F3/F4 and their pinned revisions, not as a separate machine-readable grouping in the v1 index.

**Assessment:** lowest schema and maintenance risk. The trade-offs do not remove unique source pins or alter trace-record authority.

### Path B — Amend F2 with an explicit schema extension

This path would formally define `source_artifacts` and `expanded_sources` in the `source_baseline` object, including:
- exact object shape for each array item;
- required/optional properties;
- path and full-blob-SHA constraints;
- duplicate handling within and across arrays;
- ordering and uniqueness rules;
- whether the same pair may appear in both arrays;
- meaning and authority of the distinction between the two groups;
- compatibility behavior for existing v1 readers and future schema versions;
- migration and validation rules for old and new index files.

**Advantages**
- Retains the original/expanded inventory grouping in the index.
- Makes the current file shape valid only after a normative schema amendment and a coordinated schema/version decision.

**Costs and risks**
- Changes the F2 normative schema authority and requires owner review.
- Requires explicit compatibility policy; silently accepting the arrays would contradict the existing v1 unknown-field rejection rule.
- Duplicates pin information already present in the trace records, creating a consistency obligation between the inventory arrays and record-level source fields.
- Adds a new schema surface and more failure modes without adding unique path/SHA coverage.
- A version bump or an explicitly approved in-version amendment would need careful treatment; either choice is broader than the demonstrated need.

**Assessment:** technically possible, but disproportionate to the current data and inconsistent with the minimal-change principle.

### Path C — Move the arrays to a new standalone source-inventory sidecar

This would preserve the two groupings in a separately versioned artifact with its own schema and validation contract.

**Advantages**
- Preserves the grouping without changing F2.
- Separates inventory metadata from trace-record schema.

**Costs and risks**
- Creates a new artifact, schema, version lifecycle and pinning/compatibility rules.
- Requires a rule defining whether the sidecar or the trace records are authoritative when they disagree.
- Adds a second inventory source even though the record-level fields already represent every unique path/SHA pair.
- Would need independent review and traceability itself.

**Assessment:** preferable to silently expanding F2 if the grouping is later proven necessary for a machine consumer, but unnecessary for the present index and not recommended now.

## 5. Recommended migration contract (future work only)

If Path A is separately authorized, perform one narrowly scoped index-only migration:

1. Preserve the top-level keys `schema`, `schema_version`, `source_baseline`, and `records`.
2. Preserve `schema` = `pr01f.traceability-index` and `schema_version` = `1`.
3. Preserve `source_baseline.branch` and `source_baseline.reviewed_head` exactly as currently recorded unless a separately documented baseline refresh is explicitly intended.
4. Remove only `source_baseline.source_artifacts` and `source_baseline.expanded_sources`.
5. Do not change any of the 117 records, their order, IDs, dispositions, source paths, source revisions, anchors, notes or other fields.
6. Do not change any source document, source blob SHA, F2 rule, FDR severity, admission, association, fixture classification or gate state.
7. Validate the resulting JSON against the complete F2 v1 schema, including duplicate-key rejection, exact allowed properties, required fields, enums, record ordering, unique trace IDs and full SHA syntax.
8. Independently compare the set of distinct record-level `(source_artifact, source_revision)` pairs before and after migration. Expected result: identical set of 10 pairs.
9. Record the new index blob SHA and the migration commit; do not claim the old blob SHA still identifies the migrated bytes.
10. Run a separate focused review before treating the migrated index as accepted checker input.

No migration is performed by this packet.

## 6. Compatibility, digest and provenance consequences

### 6.1 Schema/version compatibility

Under Path A, the index remains version 1 because the target file is brought into conformance with the already-published v1 contract. No consumer is entitled to rely on the undeclared arrays as v1 fields. A consumer that currently reads them is depending on an invalid extension and must instead derive source pins from records.

No permissive fallback is allowed: unknown v1 properties remain rejected.

### 6.2 Source pins and digest identity

The Git blob SHAs in each record's `source_revision` identify the exact source artifact bytes and are not recomputed or altered by removing the duplicate index-level arrays.

The index file itself will have different bytes after migration and therefore a different Git blob SHA. All downstream documents that pin the index blob must be checked and updated only through a separately authorized, explicit pin-refresh process. No dependent pin is silently rewritten here.

### 6.3 Provenance grouping

The original-versus-expanded grouping is historical population context, not an additional authority decision. F3 documents the initial population and its coverage limits; F4 documents the subsequent expansion to 117 records. Those documents remain the provenance for the staged history.

A future requirement for machine-readable grouping must be stated as a separate consumer requirement and reviewed independently. It must not be smuggled into F2 v1 through undocumented fields.

### 6.4 No semantic or gate effect

Path A changes no trace record and no source/association disposition. It does not:
- broaden any of the 56 source-pair dispositions;
- change the narrow launch/native_host exception;
- turn any rejected pair into an admitted pair;
- resolve COV-01 claim-level coverage gaps;
- resolve NORM-01 F5/F6 proposal gaps;
- satisfy AUTH-31.5 external gates;
- change PR01-E from NOT PASSED.

## 7. Decision and disposition

**Recommended selection: Path A.**

Rationale:
1. F2 v1 already defines the intended schema and strict unknown-field behavior.
2. Every unique source pin in the undeclared arrays is already represented in the required record-level fields.
3. The additional grouping is historical documentation context, not a demonstrated machine-consumer requirement.
4. Path A resolves the structural mismatch with the smallest possible change and without changing the schema authority.

Disposition of alternatives:
- Path A: **RECOMMENDED — pending separate migration authorization and focused acceptance**.
- Path B: **NOT RECOMMENDED — no demonstrated need justifies a normative schema expansion**.
- Path C: **DEFERRED / NOT REQUIRED — reconsider only if a concrete consumer requires machine-readable grouping**.

This is the recommended design disposition for the workstream. It does not itself authorize editing F2 or the populated index. No user confirmation is required for this recommendation under the standing instruction to use recommended values for routine design decisions; the explicit repository safety boundary against changing normative sources without a separate migration step remains in force.

## 8. Acceptance criteria for a later migration

A future Path A migration may be considered accepted only when all of the following are independently verified:

- `source_baseline` contains exactly `branch` and `reviewed_head`.
- The index parses as UTF-8 JSON with duplicate keys rejected.
- The complete F2 v1 schema passes with unknown properties rejected.
- All 117 records remain byte-for-byte semantically unchanged (except for JSON formatting only if explicitly permitted; preferred migration is a minimal structural edit).
- The unique set of record-level source path/SHA pairs remains exactly the same 10-pair set.
- Record count, trace ID uniqueness and lexicographic ordering remain unchanged.
- All 56 source-pair dispositions and eight association rows remain unchanged.
- No source document, F2 rule, FDR severity, fixture, gate or runtime artifact changes.
- The migrated index is read back from GitHub and its new blob SHA is recorded.
- A focused independent review accepts the migration before implementation handoff is reconsidered.

Passing these criteria would establish only v1 index structural conformance and the stated pin-preservation result. It would not establish complete traceability coverage or PR01-E exit readiness.

## 9. Current blockers and non-authorization

The following remain open:
- COV-01 — complete claim-/paragraph-level traceability denominator and required-edge inventory not established.
- NORM-01 — proposed TV-010 and F6-TV-007 clarifications remain non-normative until F5/F6 source revisions and review.
- GATE-01 — AUTH-31.5 owner evidence, Evidence Record format/version, concrete read-side/RO-UoW proof, historical bytes/privacy, Profile/Check and executable fixture/CI prerequisites remain unresolved.
- PR01-E Evidence verification exit: **NOT PASSED**.

This packet does not authorize index migration, F2 amendment, source document changes, checker implementation, generated fixture creation, test execution, CI workflow modification, runtime access, Profile/Check allocation, Evidence admission, Executor activation, production side effects, PR merge or Draft-state change. All execution-disabled safety boundaries remain in force.

## 10. Next recommended step

Proceed to **PR01-F.7.12 — Traceability Coverage Denominator and Required-Edge Inventory**. Enumerate the full required source/anchor/claim/predicate/gate/historical-artifact universe and classify each required edge as present, blocked, explicitly not applicable under authority, or unresolved. Do not treat the 117-record count or 56/56 source-pair coverage as a completeness denominator.

---

**Decision packet result:** Path A recommended; exact migration contract documented; F2 and the populated index unchanged; no implementation or gate status advanced.
