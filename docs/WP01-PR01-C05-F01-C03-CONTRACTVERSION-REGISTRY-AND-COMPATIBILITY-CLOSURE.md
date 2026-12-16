# WP01 PR01 — C-03 / C05-F01 ContractVersion Registry and Compatibility Closure

- Date: 2026-12-16
- Status: **C-03 / F01 DESIGN CLOSED — PROJECT TECHNICAL DECISION**
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Scope: TaskRevision persisted contract selector, shared ContractVersion value type, exact registry resolution and compatibility behavior.
- Implementation status: **NOT IMPLEMENTED; runtime compatibility NOT DEMONSTRATED.**

## 1. Decision

Adopt the existing `task_revisions.schema_version TEXT` column as the single persisted selector for the complete TaskRevision digest contract. Do not add a digest-profile column.

The selector is an **opaque, exact-match registry key**. The implementation MUST NOT split it on `+`, normalize it, infer missing components, accept aliases, or fall back to the current Host default. Its semantic components are stored as explicit metadata in the registry entry.

The sole initial supported v1 key is:

```text
task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1
```

Its registry tuple is exactly:

| Registry member | Exact value |
|---|---|
| Task Protocol schema | `task-schema/1.0` |
| Canonicalization profile | `rfc8785/1` |
| TaskRevision digest profile | `clea-task-revision-jcs-sha256-v1` |
| Persisted selector | `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1` |
| Digest algorithm | SHA-256 |
| Envelope contract | C-01/TR-DIGEST candidate v1, four-member JCS envelope |

The three components are semantic registry metadata. The serialized selector is not a general-purpose parse format.

## 2. Shared ContractVersion value type

M2.10.6 §4.4's shared `ContractVersion` remains a controlled string Value Object, distinct from numeric `SchemaVersion` and from `EventSchemaVersion`.

The shared value object performs lexical safety validation only:
- input is a string;
- non-empty;
- ASCII only;
- no whitespace, control characters, NUL, or leading/trailing padding;
- maximum 128 ASCII bytes;
- preserved exactly and compared case-sensitively.

It does not assign meaning to separators, parse component families, or establish support. A value can be lexically valid yet unsupported.

TaskRevision support is decided only by exact lookup in the dedicated registry. This avoids imposing TaskRevision's composite selector semantics on unrelated ContractVersion users elsewhere in Host.

## 3. Registry ownership and shape

Create the immutable TaskRevision contract registry as a pure Application contract mapping, colocated with the planned `application/contract_mapping.py` module from M2.10.6. It has no SQLite, filesystem, network, environment-variable, or mutable runtime configuration dependency.

Each registry entry contains:
- exact persisted `ContractVersion` key;
- `task_schema_version`;
- `canonicalization_version`;
- `digest_profile`;
- digest algorithm identifier;
- envelope/profile implementation selector;
- lifecycle classification (current-write and readable);
- immutable contract revision identity.

Initial registry cardinality is exactly one entry: the v1 tuple in §1. Duplicate keys, duplicate semantic tuples under conflicting keys, incomplete descriptors, and conflicting implementation selectors are startup/configuration defects and fail closed.

Registry lookup is exact string equality. The returned descriptor is the sole source for selecting the Task Protocol validator, canonicalizer profile and TaskRevision digest profile. The verifier MUST then compare all three identifiers embedded in or associated with the C-01 envelope against the descriptor before recomputing the digest.

The registry is code/package-local and version-controlled. It is not fetched from the database, user input, Extension, network, or mutable external catalog. Adding a supported contract requires a source-controlled new immutable registry entry and corresponding test vectors; an existing entry is never repointed to new semantics.

## 4. Exact-key and compatibility rules

| Persisted value class | Disposition |
|---|---|
| Exact v1 key in §1 | Resolve to the one v1 descriptor |
| Two-part `task-schema/1.0+rfc8785/1` | Unsupported; no digest-profile inference |
| Illustrative `task-schema/1.0+canonical-json/1` | Unsupported; not an alias |
| Unknown three-part value | Unsupported |
| Malformed/non-ASCII/whitespace value | Invalid ContractVersion; fail closed |
| Empty or NULL persisted value | Corrupt/incomplete persisted record; fail closed |
| Future exact key with a separately registered descriptor | Supported only by a Host build that contains that exact immutable entry |
| Historical value with no proven mapping | Remains legacy/unclassified; no rewrite or inferred assignment |

No prefix matching, semantic-version ordering, component-wise fallback, case folding, Unicode normalization, alias table, implicit default, or “newest supported” substitution is permitted.

A newer Host may read an older value only if that exact value remains in its read registry. An older Host encountering a value it does not register must fail closed. Downgrade compatibility is not inferred.

The illustrative two-part value in M2.9.3/M2.10.6 remains an example only. This decision does not reinterpret `canonical-json/1` as `rfc8785/1`.

## 5. Layering and error behavior

- `domain.value_objects.ContractVersion`: immutable lexical value type; no registry lookup or infrastructure dependency.
- `application.contract_mapping.TaskRevisionContractRegistry`: immutable exact-key registry and descriptor resolution.
- Application read use case: resolves the persisted key before digest verification; unsupported or incomplete mapping maps to the C-02 stable Application error `TASK_REVISION_READ_CONTRACT_UNSUPPORTED`.
- Infrastructure canonicalizer/digest implementations: selected by the resolved descriptor; they do not independently reinterpret `schema_version`.

A complete exact-key absence remains distinct from a row containing an unsupported key. The former may return `None` only under the C-02 valid-snapshot rule; the latter is a persisted-record read error. No SQLite exception text, raw value, payload, or stack trace is exposed in the safe error envelope.

For new intake/write validation, an unsupported requested contract is rejected before persistence. This document does not invent a new TaskValidationError identifier; implementation must use the already-established intake validation contract and add a stable identifier only through its own authoritative error-catalogue update if one is genuinely missing.

## 6. C-01 / C-03 / M2.9.2 alignment

The M2.9.2 seven-field `task_revisions` row shape is retained. `schema_version` remains TEXT and stores the exact v1 key in §1. No additional digest-profile column is introduced.

The C-01 envelope continues to contain exactly:
- `canonicalization_version = "rfc8785/1"`;
- `digest_profile = "clea-task-revision-jcs-sha256-v1"`;
- `payload`;
- `task_schema_version = "task-schema/1.0"`.

The persisted selector identifies the complete tuple; it does not replace the envelope members. A verifier resolves the selector, verifies exact tuple equality, strictly parses and canonicalizes the payload under the selected profile, then recomputes the digest. The C-01 byte-construction rules and C-02 exact-read identity/snapshot rules are otherwise unchanged.

The existing `UNIQUE(task_id, task_digest)`, composite primary key, immutable-row rules, and historical digest separation are unchanged.

## 7. M2.10.6 and M2.9.3 reconciliation

M2.10.6 §4.4's generic ContractVersion type is retained as a controlled string. Its example `task-schema/1.0+canonical-json/1` is illustrative, not a normative TaskRevision registry entry. The TaskRevision-specific three-part tuple is resolved by the dedicated exact-key registry, not by changing all Host ContractVersion consumers to a TaskRevision grammar.

M2.9.3 §4.3's statement that TaskRevision.schema_version is a composite contract identifier is refined: it selects Task Protocol schema, canonicalization and digest profile together. The prior two-part example is historical/illustrative and unsupported for the new TaskRevision v1 registry.

## 8. Implementation acceptance criteria

The design is closed; runtime compatibility is not claimed. Implementation acceptance MUST include:
1. ContractVersion immutable value-object tests for ASCII, empty, whitespace, controls, NUL, boundary length and exact preservation.
2. Exact registry hit for the sole v1 key and rejection of two-part, illustrative, unknown, malformed and case-modified keys.
3. Registry integrity tests for duplicate keys, incomplete descriptors and conflicting tuple/selector mappings.
4. Tests proving there is no split-based parsing, aliasing, normalization, prefix match or current-default fallback.
5. Cross-check tests that persisted key, three envelope identifiers and selected digest implementation agree exactly.
6. Unknown persisted key maps to `TASK_REVISION_READ_CONTRACT_UNSUPPORTED` with safe message and non-retryable classification.
7. Exact C-01 golden vectors are generated and verified by the selected pinned JCS implementation; no vector/test pass is claimed by this design document.
8. Read tests prove unsupported version is not treated as absence and do not bypass the C-02 active RO-UoW snapshot.

## 9. Risks and controls

- **Risk: generic ContractVersion semantics are over-specialized.** Control: shared value object performs lexical validation only; TaskRevision-specific support is an application registry concern.
- **Risk: string decomposition creates accidental aliases.** Control: exact-key lookup; no runtime splitting or normalization.
- **Risk: old persisted rows are silently reclassified.** Control: all unmapped historical values remain unclassified and are not rewritten.
- **Risk: registry drift from digest implementation.** Control: descriptor-to-envelope consistency tests and immutable source-controlled entries.
- **Risk: documentation is mistaken for runtime evidence.** Control: runtime compatibility remains NOT DEMONSTRATED until implementation acceptance passes.

## 10. Closure disposition

| Item | Status |
|---|---|
| C-03 TaskRevision schema-version semantics | **CLOSED — DESIGN** |
| F01 three-part selector and exact v1 value | **CLOSED — DESIGN** |
| Generic ContractVersion vs TaskRevision registry boundary | **CLOSED — DESIGN** |
| Registry ownership, cardinality and lookup semantics | **CLOSED — DESIGN** |
| Unknown/legacy/two-part compatibility behavior | **CLOSED — DESIGN** |
| M2.9.2 seven-field schema alignment | **CLOSED — DESIGN** |
| Runtime ContractVersion implementation | NOT IMPLEMENTED |
| Registry/digest integration tests and golden vectors | REQUIRED IMPLEMENTATION EVIDENCE |
| SQLite adapter and byte-roundtrip evidence | TRACKED UNDER F05 |
| Path C1 migration lineage and historical population | TRACKED UNDER F08/F20; not resolved here |

This closure is a technical design decision under the project's single-developer workflow. It does not claim that code, DDL, migrations, adapters, tests or CI have been run or changed. It does not enable Executors, production credentials or process execution.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.
