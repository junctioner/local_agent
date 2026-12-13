# WP01 PR01-D — TaskRevision Digest Envelope Contract Reconciliation

- Status: **REQUIREMENT CONFIRMED; TASKREVISION ENVELOPE AND VERSION MAPPING NOT SPECIFIED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- Review branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Review baseline: PR #102 head `c1283fd46ab45eaac7064f771b8e148bad5e3657`
- Nature: documentation-only contract reconciliation
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Executive determination

The repository sources reviewed establish a normative requirement that a persisted `TaskRevision.task_digest` be bound to the canonicalization version. They do **not** define the exact TaskRevision digest-envelope bytes, field framing, domain separator, envelope identifier, or an authoritative mapping between PR01-D's `rfc8785/1` and the illustrative composite contract version `task-schema/1.0+canonical-json/1`.

Accordingly, the TaskRevision digest-envelope contract remains **OPEN**. No formula or alias is inferred in this reconciliation.

PR01-D's existing behavior remains accurately described as SHA-256 over JCS canonical payload bytes, with the canonicalization version carried separately on the in-memory TaskRequest. This is valid within PR01-D's stated scope, but it does not demonstrate the later TaskRevision version-bound digest requirement.

## 2. Controlling source reconciliation

### 2.1 M2.9.2 — physical schema requirement

M2.9.2 defines `task_revisions` with `task_digest`, `canonical_payload_json`, and `schema_version`. Its design note explicitly requires `task_digest` to bind the canonicalization version (M2.9.2, §4.3, around lines 194–214).

This is a binding requirement, not a byte-level algorithm specification. The reviewed section does not state how the version is encoded into the digest input.

### 2.2 M2.9.3 — composite TaskRevision contract

M2.9.3 §4.3 defines `TaskRevision.schema_version` as a persisted composite contract identifier containing the Task Protocol schema version and `canonicalization_version`. It gives `task-schema/1.0+canonical-json/1` as an example and explicitly requires `canonicalization_version` to participate in the digest envelope rather than relying on the current Host default (around lines 231–232).

The section does not specify:
- whether the composite `schema_version` string itself is the envelope version input;
- whether the canonicalizer identifier is separately included;
- the envelope field set or field order;
- UTF-8 encoding, length framing, separators, or domain separation;
- the digest profile identifier or exact SHA-256 input bytes.

### 2.3 M2.10.6 — shared ContractVersion type

M2.10.6 §4.4 lists `task-schema/1.0+canonical-json/1` as an example fixed-format `ContractVersion`. The reviewed occurrence does not define a normative mapping from `canonical-json/1` to PR01-D's `rfc8785/1`, nor does it define a TaskRevision hash envelope.

The example therefore cannot be treated as an approved alias or as a complete digest specification.

### 2.4 M2.10.8 — event hash is a separate domain

M2.10.8 WP03 §5.1–5.2 defines a detailed Audit Event hash profile using `clea-event-jcs-v1`, `clea-event-hash-v1`, a domain separator, and length framing. This is an Audit Event contract. Its formula and identifiers are not TaskRevision authority and must not be copied or reused to fill the TaskRevision gap.

The distinction is material: TaskRevision and Audit Event digests are separate domains with separate version authorities.

### 2.5 PR01-D — existing digest behavior

The PR01-D implementation document §1 specifies:
- canonicalization by RFC 8785/JCS;
- canonical bytes as UTF-8;
- digest as `SHA-256(canonical_bytes)`;
- `canonicalization_version=rfc8785/1`.

The implementation in `host/clea_host/infrastructure/jcs_canonicalizer.py` declares `CANONICALIZATION_VERSION = "rfc8785/1"`; `Sha256DigestProvider.digest()` hashes the supplied canonical bytes directly. `TaskRequestFactory` returns the digest and canonicalization version as separate TaskRequest fields.

No TaskRevision envelope is constructed by this implementation.

## 3. Findings

| ID | Finding | Status |
|---|---|---|
| TRE-01 | Persisted TaskRevision digest must bind canonicalization version | REQUIREMENT CONFIRMED |
| TRE-02 | Exact TaskRevision envelope bytes/framing/domain separator are not specified in reviewed controlling sources | OPEN |
| TRE-03 | Mapping from `rfc8785/1` to composite `schema_version` example is not authoritative | OPEN |
| TRE-04 | Whether PR01-D's digest remains a payload digest alongside a distinct TaskRevision digest, or is superseded through an explicitly versioned contract, is undecided | OWNER DECISION REQUIRED |
| TRE-05 | Durable immutable TaskRevision write/read authority is outside PR01-D and is not proven by its in-memory TaskRequestFactory | SEPARATE PERSISTENCE GATE |
| TRE-06 | Audit Event JCS/hash profile is separately specified and must remain isolated from TaskRevision digest semantics | RECONCILED / KEEP SEPARATE |

## 4. Required authoritative decisions

The TaskRevision contract owner must supply or approve all of the following before implementation or golden-vector creation:

1. **Digest identity:** the authoritative name and version of the TaskRevision digest profile.
2. **Version mapping:** the exact relationship among Task Protocol schema version, `rfc8785/1`, the persisted composite `schema_version`, and the TaskRevision digest profile version. An illustrative string is not sufficient.
3. **Envelope definition:** the complete ordered envelope field set and exact serialized representation.
4. **Byte framing:** encoding, separators or length framing, domain separation (if any), and exact bytes passed to SHA-256.
5. **Compatibility disposition:** whether PR01-D's current digest is retained as a payload digest with a distinct version-bound TaskRevision digest, or whether any replacement is introduced through a separately approved versioned compatibility/migration contract.
6. **Historical verification:** how already-created digest values are identified and verified without silently reinterpreting or rewriting them.
7. **Persistence proof:** the separate immutable TaskRevision insertion, authoritative read-side, and transaction/UoW evidence required before a digest can be treated as belonging to a durable revision.

Until these decisions are authoritative, implementations must not invent a prefix, domain separator, framing scheme, field order, alias, formula, or migration.

## 5. Verification and test prerequisites

After the owner approves the complete contract, a later implementation package should add deterministic vectors covering at least:
- identical payload and identical version produce the same digest;
- identical payload with a different canonicalization/contract version produces a different digest where the approved envelope requires it;
- independent Python and Node implementations produce byte-identical envelope input and digest;
- historical PR01-D payload digests remain verifiable under their original meaning;
- malformed or unsupported version identifiers fail closed;
- TaskRevision digest verification is performed against the exact immutable revision read from the authoritative store, not a caller-supplied digest.

These are future acceptance requirements, not tests run by this document.

## 6. Disposition and next step

**Disposition: OPEN — AUTHORITATIVE TASKREVISION DIGEST CONTRACT REQUIRED.**

The next valid action is to obtain the owning design authority's explicit contract decision for TRE-01 through TRE-07. If that decision is already recorded elsewhere, it must be identified by an authoritative repository path, revision, and exact section before this gap is closed. If no such decision exists, the owner must approve one before implementation proceeds.

This document does not:
- modify PR01-D implementation, TaskRequestFactory, domain types, schema, migrations, Ports, repositories, EventStore, or UoW;
- define or imply a TaskRevision digest formula, alias, domain separator, or byte framing;
- change existing digest values or historical meaning;
- authorize golden-vector changes, runtime implementation, or migration;
- authorize Evidence-wide JCS use or historical Evidence decoding;
- run tests or CI, activate an Executor, issue credentials, or trigger process execution;
- merge PR #102, close it, or change its Draft state.

**Final result:** PR01-D remains verified within its merged implementation scope. The downstream TaskRevision version-bound digest requirement is confirmed, but its authoritative byte-level contract and version mapping remain unresolved. All execution and credential safety boundaries remain unchanged.
