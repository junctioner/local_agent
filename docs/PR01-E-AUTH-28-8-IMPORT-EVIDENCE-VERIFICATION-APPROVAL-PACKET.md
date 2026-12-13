# PR01-E AUTH-28.8 — Import Evidence Verification Approval Packet

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: recommended owner decisions recorded; source admission and import contract remain closed
- Date: 2026-12-11
- Target: PR #102 draft branch
- EvidenceType: import
- Scope: imported artifact receipt, provenance limits, import metadata, digest/content verification, external signature claims, local associations, retention and status
- Decision policy: the project owner directed that subsequent design questions use recommended values without stopping for manual confirmation; this packet records the recommended B option for each decision
- Implementation: documentation only; implementation is not authorized
- Safety: execution_enabled=false; all executors remain disabled

## 1. Purpose

AUTH-28.8 defines candidate verification requirements for EvidenceType import and records conservative recommended decisions.

Imported Evidence is a record about externally supplied material and the Host's receipt of that material. It can establish that a Host import boundary received particular bytes or metadata, but it does not authenticate the original creator, original path, embedded claims, external system, signature, or truth of the imported content.

A critical distinction remains:
- EvidenceType=import describes the evidence family.
- Evidence source_type=imported describes provenance as imported material.
- The current AUTH-24 EvidenceCatalog matrix rejects every import × source_type pair, including import × imported. The source category's existence and descriptive meaning do not constitute admission.
- Therefore, this packet does not authorize Evidence registration for import or open the import/imported matrix cell. A future explicit owner-approved matrix revision and source-backed producer contract are required before implementation.

This packet is design-only. It does not create an import transport, file store, parser, signature verifier, trust-root registry, content scanner, source allowlist, association tuple, event, schema or runtime behavior.

## 2. Normative baseline

1. **AUTH-24:** The existing EvidenceType enum contains import. Its source-backed family meaning is imported evidence: file origin, import time and original digest. Imported provenance remains imported/unverified. The exact source allowlist and associations remain unspecified. Metadata retention is 90 days after import, then eligible for cleanup review. Expiry is not automatic deletion; retained audit/Result/live references block cleanup. Evidence remains metadata-only; evidence.storage_ref=NULL; evidence.registered@1 payload remains exactly evidence_type, source_type and evidence_digest.
2. **AUTH-24 source matrix:** Every EvidenceType × Evidence source_type pair is currently rejected except the narrowly scoped launch + native_host + execution.start_failed@1 case. In particular, import × imported is currently rejected. A source-untrusted event does not independently authorize an otherwise rejected registration pair.
3. **AUTH-24 association matrix:** Import task_id, execution_attempt_id and result_id permissions are unspecified. Imported provenance does not imply local task/attempt/Result linkage. No wildcard, taskless/global scope or cross-task association is inferred.
4. **AUTH-25:** An unapproved tuple fails closed. Owning event/domain contracts determine required/optional/forbidden references. Supplied attempt and Result references must resolve and obey same-task constraints. Event-envelope and Evidence-manifest associations remain independent.
5. **AUTH-26:** Initial status is unverified unless a per-type contract explicitly approves otherwise. Verified requires every approved check to pass on authoritative inputs. Failed requires a definitive approved failure. Missing/unavailable/ambiguous prerequisites remain unverified. not_applicable requires explicit per-type approval. Revalidation is versioned and append-only.
6. **AUTH-27 import requirements:** Candidate checks include Host-recorded receipt metadata, digest recomputation only when imported bytes are actually available to Host, preservation of imported provenance, content/schema checks only under an approved import format/version and actual content availability, and association checks only under owning contracts. External signature/certificate verification requires separately approved trust-root, revocation, timestamp and validation policy.
7. **M2.7.3 trust model:** External imported files are user-imported historical records/results; their source is unverified and they must be marked imported/unverified. Import only establishes receipt of external material; it does not prove the material's claimed source.
8. **M2.7.3 Evidence taxonomy:** Import Evidence describes file origin, import time and original digest. It proves only that the file was imported, not that its claims about origin or contents are true.
9. The existing seven Evidence source_type values remain unchanged: native_host, firefox_extension, user_interaction, executor_observation, imported, mock and chatgpt_dom. These are not blanket permissions across EvidenceTypes.
10. No new EvidenceType/source_type value, event, payload field, ReasonCode, schema, manifest field, DDL, migration, storage or verifier is authorized here.

## 3. Meaning and trust boundary

### 3.1 What import Evidence may describe

Subject to a future approved source/producer contract, import Evidence may describe:
- that the Host import boundary received an external item;
- the Host-observed receipt time and permitted receipt metadata;
- an original digest claimed by the external source, clearly distinguished from a Host-recomputed digest;
- the actual digest recomputed by Host when the exact bytes were available under an approved import flow;
- a claimed origin label/path as an untrusted claim, only if a future contract explicitly permits recording it.

The current event payload and Evidence manifest do not gain any fields from this list. AUTH-24's exact three-field evidence.registered@1 payload remains unchanged. This section is a semantic boundary, not a field proposal.

### 3.2 What import does not prove

Import does not prove:
- who created the file or which person/account/system exported it;
- that a filename, path, filesystem timestamp, embedded metadata or claimed origin is authentic;
- that an external signature is valid or trusted;
- that a signed file was signed by an authorized identity at a trusted time;
- that a certificate was valid, unrevoked or trusted under a policy;
- that the imported content is true, safe, complete, current or authorized;
- that the content was generated by this Host, an Executor or a particular application;
- that a referenced local task, attempt or Result is the original source of the imported item.

A correct digest establishes byte equality only against the exact bytes and digest representation being compared. It does not authenticate who created those bytes or validate their claims.

### 3.3 Imported status is not upgraded by parsing

Successful parsing, schema validation, digest consistency or a syntactically valid signature claim cannot promote imported provenance to Host-authored, native_host or executor_observation. Imported provenance remains distinct even if the content is well-formed or appears plausible.

## 4. Candidate verification dimensions (not yet executable)

| Dimension | Candidate question | Authoritative input required | Prohibited inference |
|---|---|---|---|
| Receipt | Did the Host import boundary receive this item, and when? | Host-authored receipt fact under an approved import transport contract | Caller timestamp or file metadata is not Host receipt time |
| Import identity | Does the Evidence refer to the exact received item? | Host-generated immutable receipt/object identity under an approved contract | Caller-chosen IDs and filenames are not authoritative identity |
| Digest | Do actual received bytes match the expected digest? | Actual bytes available to Host; exact approved digest algorithm and representation; Host recomputation | Supplied digest without bytes is syntax-only, not verified |
| Provenance | What is known about the original creator/source? | Separately approved external trust policy, if any | Filename, path, embedded claim, digest or import receipt does not authenticate origin |
| Signature/certificate | Is an external signature valid and trusted under a named policy? | Approved trust roots, chain policy, revocation, timestamp and algorithm rules | Signature presence or cryptographic validity alone does not establish trusted identity |
| Content/schema | Does the content satisfy an approved import format/version? | Actual content plus exact approved format/schema/check version | Parser success does not prove origin or truth |
| Association | Is a local task/attempt/Result reference expressly permitted? | Owning event/domain contract and authoritative local records | Imported metadata does not authorize local linkage |
| Status | Have all approved import checks passed? | Future versioned Import-specific profile and authoritative inputs | Import receipt or digest syntax alone cannot set verified |

## 5. Import receipt and identity

A future import contract must distinguish at least conceptually:
- the external item and any claims it carries;
- the Host's receipt of the item;
- the Host's own receipt time and identity;
- any digest claimed by the external source;
- any digest recomputed by Host from actual bytes.

This packet does not add fields or assign identifiers for those concepts. Exact representation, identity lifecycle, duplicate handling, transport boundary, retry semantics and receipt event mapping remain open.

A receipt record, if authorized later, can establish only that the Host import boundary accepted/received an item under that contract. It cannot establish that the external file's author, path, source application, account, timestamp or embedded history is authentic.

Duplicate or conflicting imports must not silently overwrite prior Evidence or rewrite original provenance. Conflict behavior must follow an existing owning contract; this packet creates no new conflict event or ReasonCode.

## 6. Digest and actual-byte boundary

1. If the Host does not possess the exact imported bytes, a supplied original digest can receive syntax checking only; no byte-level digest verification is established.
2. If actual bytes are available to Host within an explicitly approved import flow, a future exact contract may permit Host to recompute the digest and compare it to the expected digest.
3. The algorithm, canonical byte representation, expected-digest authority, comparison predicate and event mapping must be explicit before a digest check can pass.
4. A mismatch is a definitive failure only if an approved check defines the compared bytes and expected digest. Missing bytes, unknown representation or unavailable algorithm definition remain unverified.
5. A Host-recomputed digest proves consistency of the received bytes with that digest. It does not prove origin, signer identity, content truth, safety, authorization or execution.
6. A source-provided digest and Host-computed digest must not be conflated or silently substituted for one another.
7. Result payload digest, Evidence digest and any external archive/package digest remain distinct unless an owning contract explicitly binds them.

AUTH-24 remains metadata-only: evidence.storage_ref=NULL; no persistent binary Evidence, Base64 payload, arbitrary path, remote fetch or copied file content is authorized. A future transient byte-processing flow would require its own approved import transport/content handling contract and would not itself authorize persistent Evidence byte storage.

## 7. Provenance and external signature boundary

The current design has no approved external trust-root or signature-verification policy for Import Evidence.

If a future proposal includes signature or certificate verification, it must separately specify:
- trusted root set and ownership;
- accepted algorithms and key sizes;
- certificate-chain construction and policy;
- revocation source, freshness and unavailable-revocation behavior;
- trusted timestamp source and timestamp validation;
- signer identity mapping and authorization scope;
- signature format/version and exact bytes covered;
- failure versus unavailable/unknown semantics;
- key rotation, root replacement and historical revalidation behavior;
- audit and privacy implications.

No signature verification is authorized merely because the file includes a signature or certificate. A mathematically valid signature from an untrusted or unidentified key does not establish trusted provenance. Missing trust roots, unavailable revocation data, unknown format or ambiguous identity must not be treated as success.

This packet does not create a trust-root registry, certificate store, revocation client, timestamp authority, cryptographic policy, signer allowlist or signature event.

## 8. Content and schema validation

Content/schema validation is a separate dimension from receipt, digest and provenance.

A future content check may run only if:
- the exact import format and version are approved;
- the content is actually available to the Host under an approved import boundary;
- the schema/check version and validation predicate are explicit;
- the check's failure and unavailable-input semantics are approved;
- content handling, privacy and security boundaries are separately authorized.

The current metadata-only Evidence contract does not authorize copying imported file contents into Evidence, Result JSON or event payloads. It does not authorize arbitrary parser execution, archive extraction, recursive traversal, macro/script execution, remote resource resolution, content scanning, malware verdicts, redaction or rejection behavior.

A schema-valid imported object remains imported. Schema validation does not establish external origin or factual correctness.

## 9. Source admission and registration gate

The current AUTH-24 effective matrix rejects all seven source_type values for EvidenceType import:
- native_host: reject;
- firefox_extension: reject;
- user_interaction: reject;
- executor_observation: reject;
- imported: reject;
- mock: reject;
- chatgpt_dom: reject.

This packet does not change that matrix. In particular:
- EvidenceType=import does not automatically admit Evidence source_type=imported;
- the source_type=imported enum member describes imported provenance but is not itself an admission grant;
- source-untrusted event semantics do not independently authorize registration;
- the exact import × imported cell remains closed until an explicit owner-approved matrix revision and source-backed import producer contract exist.

The recommended decisions in §13 preserve this gate. They do not approve any registration, event production or source pairing.

## 10. Association and local linkage

AUTH-25 and AUTH-24 establish no general association permission for Import Evidence:
- task_id is not admitted by default;
- execution_attempt_id is not admitted by default;
- result_id is not admitted by default;
- a claimed task ID in an imported file is not a local association;
- an external run ID, filename, path, timestamp or digest cannot be used to infer a local task;
- a supplied attempt must exist and belong to the same task if an owning contract ever permits it;
- a supplied Result must resolve to the corresponding Result and must not cross task boundaries if an owning contract ever permits it;
- no task identity may be inferred from an attempt-only reference;
- event-envelope references and Evidence-manifest references remain independent;
- no taskless/global/session scope or multi-task/multi-Result sharing is inferred.

Imported provenance does not become locally authoritative because a user selects a task in a UI or because an imported document contains a matching task ID. Any future linkage must state whether it means user annotation, local attachment, domain ownership or a verified origin relationship; these meanings must not be conflated. This packet authorizes none of them.

## 11. Retention and cleanup boundary

AUTH-24's approved Import Evidence metadata retention is:
- retain metadata for 90 days after import;
- after that period, metadata becomes eligible for cleanup review;
- expiry/eligibility does not trigger automatic deletion;
- retained audit events, Result records or other live references block cleanup;
- audit history remains append-only;
- Evidence storage remains metadata-only and evidence.storage_ref=NULL.

The 90-day clock is measured from the import event/time defined by the future owning contract; this packet does not create a receipt timestamp field or define a new clock source. The current contract does not authorize retaining imported binary files as Evidence.

Imported audit packages, exports, diagnostics, Result payloads, source files and Evidence metadata have separate lifecycle decisions. The Evidence metadata retention period must not be copied to those other artifacts.

## 12. Recommended decisions recorded automatically

Per the project owner's standing instruction, the recommended B option is recorded for every decision below. These decisions settle design direction only and do not bypass the open gates in §14.

### A28.8-01 — Meaning of Import Evidence

- **A:** Treat Import Evidence as proof that the claimed external origin and embedded metadata are authentic.
- **B (recommended; recorded):** Define Import Evidence narrowly as metadata describing external material and Host-observed receipt; preserve imported provenance and do not authenticate origin or claims.
- **C:** Treat Import Evidence as a complete immutable copy of the external file.

**Recorded selection: B.**

### A28.8-02 — Source admission

- **A:** Automatically allow EvidenceType=import with source_type=imported.
- **B (recommended; recorded):** Preserve the current fail-closed matrix: all import source pairs, including import × imported, remain rejected until a separate source-backed owner-approved matrix revision.
- **C:** Allow import × native_host because Host receives the file.

**Recorded selection: B.**

### A28.8-03 — Receipt metadata and identity

- **A:** Trust caller-supplied import time, filename, path and external ID.
- **B (recommended; recorded):** Treat only Host-observed receipt facts as authoritative; keep external origin, filename/path and embedded timestamps as untrusted claims; exact receipt identity contract remains a separate gate.
- **C:** Introduce a new receipt event and manifest fields within AUTH-28.8.

**Recorded selection: B.**

### A28.8-04 — Digest verification

- **A:** Accept a syntactically valid supplied original digest as verified.
- **B (recommended; recorded):** Recompute only when exact bytes are actually available to Host under an approved import flow; digest-only or unavailable-byte cases remain unverified; a digest never proves origin or truth.
- **C:** Require a persistent binary Evidence store before any import digest can be checked.

**Recorded selection: B.**

### A28.8-05 — External signatures and certificates

- **A:** Treat any valid cryptographic signature as trusted provenance.
- **B (recommended; recorded):** Do not perform signature/certificate trust verification until a separate policy approves trust roots, chain, revocation, timestamp, algorithm and signer identity rules; unavailable/ambiguous inputs cannot pass.
- **C:** Create a trust-root registry and signature-verification subsystem in AUTH-28.8.

**Recorded selection: B.**

### A28.8-06 — Content/schema validation

- **A:** Parse arbitrary imported content and treat schema validity as authenticity.
- **B (recommended; recorded):** Permit future validation only against an explicitly approved import format/version and when actual content is available under an approved boundary; schema success never promotes imported provenance; no content storage or scanning behavior is introduced.
- **C:** Add a generic parser/scanner and content-ingestion framework now.

**Recorded selection: B.**

### A28.8-07 — Local task/attempt/Result associations

- **A:** Allow imported metadata to link to local tasks/results based on matching IDs or filenames.
- **B (recommended; recorded):** Keep all Import Evidence association tuples closed unless an owning event/domain contract explicitly authorizes the exact tuple; no inferred local linkage or task identity.
- **C:** Allow task_id only and universally forbid attempt/result references.

**Recorded selection: B.**

### A28.8-08 — Status, retention and fixtures

- **A:** Mark an imported item verified after receipt and digest syntax validation; delete automatically after 90 days.
- **B (recommended; recorded):** Initial status remains unverified; verified/failed follow AUTH-26 only after exact Import checks/profile are separately approved; not_applicable requires explicit per-type approval. Retain metadata 90 days after import, then cleanup review eligibility, not automatic deletion. Require positive, negative and boundary fixtures before implementation.
- **C:** Reuse Mock or Result Evidence profiles and status transitions.

**Recorded selection: B.**

## 13. Required fixtures after contract closure

Before any future implementation proposal, every approved source/event/association/profile combination requires positive, negative and boundary fixtures under AUTH-24 A24-12. Candidate fixtures include:

1. Host-observed receipt of an imported item under an explicitly approved import producer contract.
2. Caller-supplied import timestamp that differs from Host receipt time.
3. Caller-supplied filename/path/external ID and embedded timestamp; ensure none is treated as authenticated origin.
4. Import × imported registration attempt while the current matrix still rejects the pair.
5. Each of the seven Evidence source_type values paired with EvidenceType=import; all remain rejected until separately admitted.
6. Imported bytes available to Host; Host recomputes digest under an approved algorithm/representation.
7. Digest-only item with bytes unavailable; remain unverified.
8. Digest mismatch where exact bytes and expected-digest authority are established.
9. Digest syntax valid but claimed origin forged; provenance remains unverified.
10. Duplicate imports and conflicting content for the same claimed external ID; no silent overwrite or provenance rewrite.
11. Malformed, unsupported or unknown import format/version.
12. Schema-valid content with false embedded origin claim; remains imported.
13. Signature present but no trusted root; no trust upgrade.
14. Signature cryptographically valid but signer identity unauthorized or unknown.
15. Revocation data unavailable/stale, timestamp unavailable/untrusted, unknown algorithm or chain ambiguity; no pass by default.
16. Attempted parser behavior involving archive extraction, recursive paths, scripts/macros or remote resource resolution; ensure no such behavior is authorized by this design.
17. Imported item contains a task_id/attempt_id/result_id matching local records; no local linkage without exact tuple approval.
18. Missing/nonexistent/cross-task attempt or Result references; reject if an owning contract later permits these references.
19. Task identity inferred from attempt-only reference; reject.
20. Attempt to copy imported content into Evidence, Result JSON, event payload or binary storage.
21. Initial status unverified; missing bytes/trust roots/schema remain unverified; only definitive approved mismatch may fail.
22. Import time plus 90-day retention boundary; cleanup review eligibility without automatic deletion.
23. Retained audit/Result/live reference blocks cleanup; audit history remains append-only.
24. Revalidation under a new profile version appends a new fact and does not rewrite prior verification history.

Fixture IDs, expected event mappings, profile/check identifiers and exact status transition records are not assigned here.

## 14. Open gates

The following remain unresolved and are not implicitly approved by the recorded B decisions:

- Exact Host import transport/receipt boundary, receipt identity and immutable receipt record contract.
- Explicit source-backed revision admitting any EvidenceType=import × Evidence source_type pair; the current matrix rejects all seven.
- Exact import Evidence registration/event mapping and allowed metadata representation, without expanding evidence.registered@1 payload.
- Whether any import format/version exists as an approved contract and which parser/schema owns it.
- Exact digest algorithm, byte representation, expected-digest authority and Host byte availability lifecycle.
- Whether any signature/certificate verification will ever be supported; trust roots, revocation, timestamps, algorithms and signer policy remain unapproved.
- Exact local task/attempt/Result association tuple and any user-annotation versus authoritative-linkage distinction.
- Import-specific verification profile/check IDs, versions, authoritative inputs and definitive failure semantics.
- Exact event/ReasonCode mapping where an owning contract requires it; no new ReasonCode is created.
- Positive, negative and boundary fixtures for every future approved combination.
- 90-day retention clock's exact Host-owned import-time source and cleanup review implementation remain tied to the future owning contract; no automatic deletion is authorized.
- WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.

## 15. Approval record and limits

The project owner instructed that subsequent design questions use recommended values without manual confirmation. Accordingly, A28.8-01 through A28.8-08 are recorded as option B in §16.

These recorded choices settle only the design directions described in §12. They do not:
- admit import × imported or any other Evidence source pair;
- authorize an import receipt event, payload field or manifest field;
- define an import transport, file store, parser, content scanner or trust-root registry;
- authorize signature/certificate verification;
- authorize local task/attempt/Result association tuples;
- assign a profile/check ID/version or not_applicable eligibility;
- create a new event, payload, ReasonCode, Schema, Manifest, DDL or migration;
- authorize binary/content storage, verifier implementation or runtime behavior.

All open gates in §14 remain in force. PR #102 must remain Draft, Open and unmerged.

## 16. Owner decision register

| Decision | Owner selection | Record |
|---|---|---|
| A28.8-01 | B | Approved by standing instruction to use recommended values without manual confirmation. |
| A28.8-02 | B | Approved by standing instruction to use recommended values without manual confirmation. |
| A28.8-03 | B | Approved by standing instruction to use recommended values without manual confirmation. |
| A28.8-04 | B | Approved by standing instruction to use recommended values without manual confirmation. |
| A28.8-05 | B | Approved by standing instruction to use recommended values without manual confirmation. |
| A28.8-06 | B | Approved by standing instruction to use recommended values without manual confirmation. |
| A28.8-07 | B | Approved by standing instruction to use recommended values without manual confirmation. |
| A28.8-08 | B | Approved by standing instruction to use recommended values without manual confirmation. |

---

Documentation-only decision packet. No code, tests, event catalog, payloads, enums, ReasonCodes, Schema JSON, Manifest, Registry, SQLite DDL, migrations, Evidence storage, verifier, parser, signature subsystem, import transport, export behavior, UI or runtime behavior is changed. No historical assets are inspected. No process is launched, no Executor is activated, and no production credential is issued or consumed. execution_enabled=false; all executors remain disabled. PR #102 remains Draft, Open and unmerged.
