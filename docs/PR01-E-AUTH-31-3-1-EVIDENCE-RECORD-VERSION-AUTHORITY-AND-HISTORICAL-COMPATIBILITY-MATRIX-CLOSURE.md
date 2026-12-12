# PR01-E AUTH-31.3.1 — Evidence Record Version Authority and Historical Compatibility Matrix Closure

- Workstream: WP01 / PR01-E
- Status: historical handling matrix defined; LV-01 format authority remains absent; LV-02 conservative compatibility semantics closed subject to future owner evidence
- Date: 2026-12-12
- Target: PR #102 Draft branch
- Parent: AUTH-31.2.12 — Owner Contract Evidence Acquisition Review
- Scope: Evidence Record metadata and historical interpretation; Launch-specific LV-01 / LV-02 residuals
- Change class: documentation-only compatibility decision record
- Safety: execution_enabled=false; all Executors remain disabled

## 1. Purpose and bounded outcome

This record closes the missing *decision matrix* for historical Evidence Record handling without inventing a record format, version, legacy decoder, migration, or owner attestation.

It carries forward the already approved decisions:

- AUTH-31.2.1 A31.2.1-05: do not infer or allocate an Evidence Record version from `execution.start_failed@1` or `evidence.registered@1`; unsupported or uninterpretable historical records remain unverified.
- AUTH-31.2.12: the physical Evidence row has no `schema_version`, `record_version`, `profile_id` or `check_id`; LV-01 format authority is absent; LV-02 had a conservative fallback but lacked a complete historical handling matrix.
- AUTH-30.4 and AUTH-30.6: unknown or unsupported required versions/representations, missing contracts, unavailable sources and ambiguous identity remain unverified; do not coerce or normalize by guess.
- AUTH-16 / AUTH-17: version families are distinct; compatibility is explicit; a higher version does not establish compatibility; immutable historical artifacts are not silently reinterpreted.

**Disposition:**
- **LV-01:** semantic decision CLOSED; positive Evidence Record format/version authority remains ABSENT / BLOCKED.
- **LV-02:** conservative historical handling matrix CLOSED; no historical format is declared supported by this record; any positive legacy compatibility claim remains NOT ESTABLISHED.
- No Evidence Record version, profile, check, or verifier version is assigned.

## 2. Authority inventory and non-equivalence

The M2.9.2 Evidence row currently contains:

`evidence_id`, `task_id`, `execution_attempt_id`, `result_id`, `evidence_type`, `source_type`, `content_digest`, `storage_ref`, `recorded_at_utc`.

It does not contain `schema_version`, `record_version`, `profile_id` or `check_id`.

The following identities remain distinct:

| Identity/version | Meaning | May it define Evidence Record format version? |
|---|---|---|
| `execution.start_failed@1` | Event type and event schema version | **No** |
| `evidence.registered@1` | Event type and event schema version | **No** |
| `event_schema_version` | Per-event payload contract version | **No** |
| `content_digest` | Existing Evidence row digest metadata | **No**; it does not imply a record format |
| `evidence_digest` | Exact Evidence registration metadata value | **No**; its name does not establish a format version or byte representation |
| `evidence_v1` | Existing registry identifier | **No**; not assigned to any EvidenceType by this decision |
| WP07 Result profile/check identifiers | Result-domain verification contracts | **No**; cannot be reused for Evidence |
| HostVersion / PR01-E manifest version | Software/package or manifest identity | **No**; neither is an Evidence Record format identity |

No equality, derivation, coercion or compatibility relation is implied by similar names or numeric suffixes.

## 3. Historical Evidence Record compatibility matrix

The matrix below defines the safe handling of records encountered by a future authorized reader. It does not claim that any historical representation has a supported decoder.

| Historical record condition | Classification | Permitted handling | Verification/status consequence | Rewrite/migration |
|---|---|---|---|---|
| Record has no explicit Evidence Record format/version marker | UNVERSIONED / FORMAT UNKNOWN | Preserve the record as stored; use only already-established field meanings that do not require guessing a format | Remains `unverified`; no profile may be selected by inference | Prohibited |
| Record contains only an event schema version in associated event history | EVENT VERSION ONLY | Interpret the event only under its exact event schema contract; do not transfer that version to the Evidence row | Evidence format remains unknown; no Evidence verification promotion | Prohibited |
| Record contains a syntactically valid but unrecognized format/version claim | UNKNOWN VERSION | Do not load an assumed decoder or substitute the newest reader | `unverified` / UNVERIFIABLE | Prohibited |
| Record claims a known version but the authoritative format contract/decoder is unavailable | UNSUPPORTED VERSION / READER UNAVAILABLE | Preserve bytes/metadata; stop format-dependent interpretation | `unverified` / UNVERIFIABLE | Prohibited |
| Record is malformed, truncated, or fails exact structural parsing | MALFORMED / UNINTERPRETABLE | Do not repair, normalize, fill defaults, or infer missing fields | `unverified` / UNVERIFIABLE; parsing failure alone is not a definitive Evidence `failed` predicate | Prohibited |
| Record contains conflicting format/version indicators or contradictory identity metadata | CONFLICTING / AMBIGUOUS | Do not choose one value by precedence, recency, or best effort; retain the conflict for authorized review | `unverified` / UNVERIFIABLE | Prohibited |
| Required historical record or referenced authoritative source is absent | MISSING AUTHORITY | Do not synthesize a record or infer absence as a definitive content contradiction | `unverified`; distinguish missing from definitive predicate failure | Prohibited |
| Required source/store/decoder is temporarily unavailable | UNAVAILABLE | Retry only under a separately authorized read/retry contract; do not substitute caller, cache, DOM, imported data, or current state | `unverified` | Prohibited |
| Multiple candidate historical records match and no existing deterministic uniqueness rule selects exactly one | AMBIGUOUS IDENTITY | Do not select first/latest/closest; preserve ambiguity | `unverified` | Prohibited |
| Record is structurally interpretable under an exact future owner-approved legacy contract, with exact identity and compatibility evidence | POTENTIALLY LEGACY-READ-COMPATIBLE | Only a separately approved reader may interpret it under that exact historical contract and version; compatibility must be explicit and tested | No automatic promotion; only a later separately approved profile may evaluate its own exact predicates | Original record remains immutable |
| Record has been superseded by a newer format but has an explicit, tested historical read contract | HISTORICAL READ-ONLY | Read only under its exact retained historical reader; do not use it for new writes | Historical interpretation only; verification still requires an approved profile and predicates | No in-place upgrade |
| Record's claimed digest does not match bytes, where an exact approved byte-level check actually applies | CONTRACT-DEFINED DIGEST MISMATCH | Apply only the exact owning digest predicate and its approved semantics | May support `failed` only if the approved Evidence profile explicitly defines that mismatch as definitive; otherwise remain unverified | No mutation of original record |
| Record is merely associated with a `rejected` registration/projection outcome | REJECTION STATE, NOT FORMAT CLASS | Preserve `rejected` as distinct from Evidence verification status `failed` | No synonym mapping; no status inference | Prohibited |

### 3.1 Current support declaration

This record identifies **no currently established supported legacy Evidence Record format**. That statement means no positive format/decoder compatibility authority was found in the reviewed contract set. It is not an owner attestation that no such implementation exists outside the reviewed sources.

Until an Evidence Record owner supplies an exact format identity and compatibility evidence, every historical Evidence Record that requires a format interpretation beyond the existing unversioned row contract follows the fail-closed rows above.

### 3.2 No implicit legacy format

The existence of old rows, event history, a digest string, a timestamp, or a field shape does not establish a named legacy format. No `legacy/v1`, `evidence/1`, or other identifier is created or inferred here.

A future owner may identify an existing legacy format only by citing its exact original authority, immutable implementation/version, field semantics, and deterministic reader behavior. That would be a new evidence-backed compatibility finding, not a retroactive inference from this matrix.

## 4. Later profile and historical re-evaluation rules

A future separately approved Evidence profile may evaluate a historical record only if all of the following are true:

1. The exact historical record identity and immutable stored representation are available.
2. The record's format identity is established by an existing owner-authoritative contract, not inferred from event schema version or current code.
3. The exact historical reader/decoder is explicitly supported for that format and remains available.
4. The profile explicitly names the historical format/version and its permitted read-only use.
5. Every predicate's authoritative input, representation, lookup and version compatibility are exact and deterministic.
6. Unsupported, malformed, unavailable, ambiguous or conflicting cases retain the matrix outcomes above.
7. The evaluation is append-only and bound to its own approved profile/check identity and version once such identifiers are separately authorized.
8. The historical record, its digest, event history, transaction membership and original timestamps are not rewritten.

A later profile must not:
- silently reinterpret an unversioned record using the current format;
- infer a historical format from an associated event version;
- backfill a record-version field;
- normalize or repair the original bytes before verification;
- convert an unavailable or unsupported reader into `failed`;
- upgrade historical `rejected` to `failed` or vice versa;
- retroactively claim that an earlier verification occurred under a profile that did not then exist.

If the exact historical format is unknown or unsupported, no historical re-evaluation is permitted; the record remains unverified/UNVERIFIABLE.

## 5. LV-01 and LV-02 gate reconciliation

| Gate | Decision now recorded | What is closed | What remains open |
|---|---|---|---|
| LV-01 — Evidence Record format identity/version | Do not infer or allocate a version from event schema; current Evidence row has no version field | The non-inference decision and separation of version families | Positive format/version authority, owner, exact representation, lifecycle and any authorized schema change |
| LV-02 — Historical format compatibility | Use the matrix in §3; unknown/unsupported/uninterpretable records remain unverified; no migration or rewrite | Conservative handling for all identified historical states; no silent fallback or reinterpretation | Positive legacy support, if any, requires owner-supplied exact format/decoder evidence and separately approved compatibility |
| Profile/check lifecycle | No allocation | No identifiers or versions are inferred from unrelated registries | Separate per-type contract closure and explicit identifier/version approval remain required |

**LV-02 outcome: SEMANTIC MATRIX CLOSED; POSITIVE LEGACY COMPATIBILITY NOT ESTABLISHED.** This closes the decision gap without claiming that legacy formats are supported.

**LV-01 outcome: SEMANTIC NON-INFERENCE CLOSED; FORMAT AUTHORITY ABSENT.** This does not authorize a new Evidence version field or format.

## 6. Evidence required for any future positive compatibility claim

An owner proposing that a historical format is supported must provide:

- exact owner role and implementation/deployment boundary;
- immutable source/release identity for the writer that produced the format;
- exact historical record shape and field semantics;
- exact format identity, if one was actually assigned at the time;
- exact reader/decoder identity and supported versions;
- deterministic parsing and rejection behavior;
- compatibility evidence and fixtures covering valid, malformed, unknown, conflicting and boundary cases;
- proof that historical reads do not rewrite or normalize the original record;
- retention and availability assumptions;
- exact profile-specific predicate boundary, if verification rather than mere decoding is claimed.

No owner response or positive legacy support is fabricated by this record. If no such evidence exists, the conservative matrix remains in force.

## 7. Explicit non-authorization

This document does not:
- add `schema_version`, `record_version`, `profile_id`, `check_id` or any other field;
- allocate or reserve Evidence format, Profile, Check, verifier or compatibility version identifiers;
- define a new schema, registry entry, event, payload, enum, ReasonCode, API, repository method, Port, DDL, migration, decoder or storage mechanism;
- declare any legacy format supported;
- rewrite, backfill, migrate, repair, normalize or delete historical Evidence records;
- assign `evidence_v1` or reuse Result-domain identifiers;
- change the exact Launch association `task_id + execution_attempt_id`, event semantics, Audit Event integrity rules, read-only UoW/snapshot contract, or `failed` / `rejected` distinction;
- authorize profile execution, verifier implementation, tests, production side effects, Executor activation or PR merge.

`execution_enabled=false`; all Executors remain disabled. PR #102 remains Open, Draft and unmerged.

## 8. Gate result and next dependency

- LV-01: **SEMANTIC DECISION CLOSED; POSITIVE FORMAT AUTHORITY ABSENT / BLOCKED**.
- LV-02: **CONSERVATIVE HISTORICAL HANDLING MATRIX CLOSED; POSITIVE LEGACY COMPATIBILITY NOT ESTABLISHED**.
- Evidence Profile/Check IDs and versions: **NONE ALLOCATED**.
- Evidence verification implementation: **BLOCKED**.

The next dependency is not another generic versioning proposal. It is evidence from the Evidence Record owner identifying an existing authoritative format/reader, or an explicit statement that no legacy interpretation is supported within a stated boundary. Any new format design or persisted version field requires a separately scoped and authorized decision.

---

Documentation-only compatibility decision record. It does not establish a versioned Evidence Record format or authorize historical migration or verification implementation.
