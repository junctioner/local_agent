# PR01-F.7.16 — AUTH-30.4/30.5 and AUTH-31.3.1 Claim Atomization and Edge Gap Ledger

- Workstream: PR01-F
- Status: **BOUNDED ATOMIZATION COMPLETE; EXISTING ROW-LEVEL TRACES PRESERVED; CHILD-EDGE COVERAGE INCOMPLETE; FULL DENOMINATOR UNKNOWN**
- Date: 2026-12-12
- PR: #102 — Open / Draft / Unmerged
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Scope: authoritative record/metadata, digest/content/privacy, historical record version and compatibility claims
- Method: pinned source revisions, source-line anchors, independent obligation atoms, exact existing trace IDs only
- Non-authorization: documentation-only; no source authority, index, schema, fixture, test, CI or runtime artifact modified

## 1. Pinned source baseline

| Source | Blob SHA |
|---|---|
| AUTH-30.4 | `c2a553ac0138b3d8494a687698c66b2fb4e4b744` |
| AUTH-30.5 | `cd79cb1489b9c2c4f2482ac3749fc04dd9524edf` |
| AUTH-31.3.1 | `a66eb20ca8f6156d6e83ff51c14e559dcbd1260e` |
| AUTH-31.3.2 | `050bfb532482b16b60c6b6283a44e790190d477c` |
| F2 rule catalog | `feab094417b2fc341b482c5c12dd7ae3b152cf18` |
| F5 vector catalog | `c324c9723262463fd6fc95e3bdc41ed84e198802` |
| F6 supplemental vector review | `848c9824adac1a640d1f16c452f81558d887dc9d` |
| v1 traceability index | `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb` |

The v1 index contains 117 records with 15 fields. Existing relevant rows include:
- 8 `TR-AUTHORITY-{type}` rows, each `UNVERIFIED`;
- 8 `TR-DIGEST-{type}` rows, each `BLOCKED`;
- `TR-CROSS-DIGEST-PRIVACY`, `BLOCKED`;
- `TR-RECORD-VERSION-AUTHORITY`, `BLOCKED`;
- `TR-HISTORICAL-COMPATIBILITY`, `UNVERIFIED`;
- per-type predicate rows remain `NOT_READY`.

These are exact subsection-level or cross-cutting rows. They are not treated as child-level proof for every normative sentence, decision consequence, fixture candidate or historical matrix row.

## 2. Atomization and status rules

Each atom is independently falsifiable or independently gated. Compound statements are split when a different input, owner, representation, failure condition or FDR/vector applies. Atom IDs in this document are inventory-local identifiers, not Evidence Profile/Check IDs.

- `TRACE_PRESENT`: an exact existing index record covers the same bounded subsection/row. It does not imply all child claims are traced.
- `UNRESOLVED`: no exact child-level index edge is established.
- `BLOCKED`: source/owner evidence is explicitly blocked or unavailable.
- `NOT_APPLICABLE_AUTHORIZED`: not used; no N/A is inferred.
- Related FDR/vector entries are rule relevance only. They do not themselves establish a traceability edge or executed test.

## 3. AUTH-30.4 — authoritative record and metadata atoms

| Atom | Source anchor | Atomic obligation | Class | Relevant FDR | Relevant F5/F6 vector | Edge state | Gap / exact existing trace |
|---|---|---|---|---|---|---|---|
| A304-G01 | §2 L25-L43 | EvidenceType/source_type enumerations remain fixed; source and association admission remain closed except exact launch case | REQUIRE | FDR-001/002/003/004 | TV-009/010/011/013; F6-TV-002/003/004 | UNRESOLVED | No per-clause child trace; existing matrix records cover only matrix cells. |
| A304-G02 | §2 L25-L43 | evidence.storage_ref remains NULL and evidence.registered@1 has exactly three fields | REQUIRE | FDR-007/008 | TV-018/019/020 | UNRESOLVED | Digest records do not separately trace these envelope/storage conjuncts. |
| A304-G03 | §2 L25-L43 | initial status is unverified; verified/failed/not_applicable require later exact approvals; provenance is independent | REQUIRE | FDR-010/011/012 | TV-026/027/028/033; F6-TV-006 | UNRESOLVED | Cross-status trace record is broad and NOT_READY; no child-level status edge. |
| A304-G04 | §3 L44-L55 | Authoritative record means owner-defined identity/lifecycle/semantics; existence alone does not admit source, trust, association or verification | REQUIRE | FDR-002/004/017 | TV-013/036; F6-TV-010 | UNRESOLVED | No standalone vocabulary/non-equivalence edge. |
| A304-G05 | §4 L57-L73 | Missing/deleted/unavailable/ambiguous/unknown-version/conflicting records do not pass; remain unverified unless exact owner contract says otherwise | CONDITIONAL | FDR-011/015/019 | TV-027/042/046; F6-TV-006/008 | UNRESOLVED | Authority row traces only per-type section, not all resolution branches. |
| A304-G06 | §4 L57-L73 | Caller/DOM/imported metadata cannot replace Host authority; mismatch is not automatically definitive failure | PROHIBIT | FDR-009/011/017/019 | TV-021/023/024/036/037 | UNRESOLVED | No child trace for source substitution and failure distinction. |
| A304-T01 | §5.1 L76 onward | Per-type request authoritative identity, permitted metadata, version/lifecycle boundary and unresolved owner dependencies are distinct; only the exact subsection scope applies | DEPENDENCY | FDR-009/011/015/017 | TV-021/023/024/027/042; F6-TV-006/008/010 | TRACE_PRESENT | TR-AUTHORITY-REQUEST covers the §5 subsection only; it does not close its constituent identity/metadata/lifecycle claims. |
| A304-T02 | §5.2 L97 onward | Per-type policy authoritative identity, permitted metadata, version/lifecycle boundary and unresolved owner dependencies are distinct; only the exact subsection scope applies | DEPENDENCY | FDR-009/011/015/017/019 | TV-021/024/027/042; F6-TV-006/008/010 | TRACE_PRESENT | TR-AUTHORITY-POLICY covers the §5 subsection only; it does not close its constituent identity/metadata/lifecycle claims. |
| A304-T03 | §5.3 L115 onward | Per-type authorization authoritative identity, permitted metadata, version/lifecycle boundary and unresolved owner dependencies are distinct; only the exact subsection scope applies | DEPENDENCY | FDR-010/011/017 | TV-026/027/036; F6-TV-006/010 | TRACE_PRESENT | TR-AUTHORITY-AUTHORIZATION covers the §5 subsection only; it does not close its constituent identity/metadata/lifecycle claims. |
| A304-T04 | §5.4 L137 onward | Per-type launch authoritative identity, permitted metadata, version/lifecycle boundary and unresolved owner dependencies are distinct; only the exact subsection scope applies | DEPENDENCY | FDR-003/005/006/011 | TV-011/014/015/016; F6-TV-004/005 | TRACE_PRESENT | TR-AUTHORITY-LAUNCH covers the §5 subsection only; it does not close its constituent identity/metadata/lifecycle claims. |
| A304-T05 | §5.5 L151 onward | Per-type runtime authoritative identity, permitted metadata, version/lifecycle boundary and unresolved owner dependencies are distinct; only the exact subsection scope applies | DEPENDENCY | FDR-006/011/017 | TV-016/027/036; F6-TV-005/006/010 | TRACE_PRESENT | TR-AUTHORITY-RUNTIME covers the §5 subsection only; it does not close its constituent identity/metadata/lifecycle claims. |
| A304-T06 | §5.6 L170 onward | Per-type result authoritative identity, permitted metadata, version/lifecycle boundary and unresolved owner dependencies are distinct; only the exact subsection scope applies | DEPENDENCY | FDR-009/010/020 | TV-022/023/025/026; F6-TV-005/006 | TRACE_PRESENT | TR-AUTHORITY-RESULT covers the §5 subsection only; it does not close its constituent identity/metadata/lifecycle claims. |
| A304-T07 | §5.7 L190 onward | Per-type mock authoritative identity, permitted metadata, version/lifecycle boundary and unresolved owner dependencies are distinct; only the exact subsection scope applies | DEPENDENCY | FDR-002/017 | TV-031/036; F6-TV-003/010 | TRACE_PRESENT | TR-AUTHORITY-MOCK covers the §5 subsection only; it does not close its constituent identity/metadata/lifecycle claims. |
| A304-T08 | §5.8 L209 onward | Per-type import authoritative identity, permitted metadata, version/lifecycle boundary and unresolved owner dependencies are distinct; only the exact subsection scope applies | DEPENDENCY | FDR-002/011/017 | TV-023/027/036; F6-TV-003/006/010 | TRACE_PRESENT | TR-AUTHORITY-IMPORT covers the §5 subsection only; it does not close its constituent identity/metadata/lifecycle claims. |
| A304-M01 | §6 L227-L244 | Only already-authorized metadata fields may be represented; no new schema or field is created | PROHIBIT | FDR-007/008/012 | TV-019/020/028 | UNRESOLVED | No metadata field-by-field trace record. |
| A304-M02 | §6 L227-L244 | request_revision is semantic identity only for scoped request use cases, not a new manifest field or universal tuple | PROHIBIT | FDR-004/012 | TV-013/028 | UNRESOLVED | TR-AUTHORITY-REQUEST is subsection-level only. |
| A304-M03 | §6 L227-L244 | Policy evaluation/snapshot, authorization workflow, runtime event, Result, Mock and Import identities remain distinct domain identities; no generic mapping | PROHIBIT | FDR-004/006/009/021 | TV-016/021/022/029/051 | UNRESOLVED | No child edge for each namespace separation. |
| A304-C01 | §7 L245-L255 | Immutable authoritative records are never overwritten, merged or last-write-wins to align Evidence | PROHIBIT | FDR-010/016/017 | TV-036/038 | UNRESOLVED | No immutability child record. |
| A304-C02 | §7 L245-L255 | Matching labels/digests/caller IDs do not justify merging distinct records | PROHIBIT | FDR-009/019 | TV-021/023/024 | UNRESOLVED | No exact child edge. |
| A304-C03 | §7 L245-L255 | No latest/first/closest record selection absent an exact owner-defined deterministic rule | PROHIBIT | FDR-011/015 | TV-027/042/046 | UNRESOLVED | No exact child edge. |
| A304-C04 | §7 L245-L255 | Missing record is not a negative fact; missing/unavailable/ambiguous ordinarily remains unverified | REQUIRE | FDR-010/011 | TV-027/033/046; F6-TV-006 | UNRESOLVED | Cross-status broad record only. |
| A304-C05 | §7 L245-L255 | Definitive mismatch becomes failed only after exact values, authority, version and predicate are approved | CONDITIONAL | FDR-010/011/019 | TV-023/027/042 | UNRESOLVED | Per-type predicate records remain NOT_READY. |
| A304-C06 | §7 L245-L255 | Conflict resolution uses only existing owner-authorized events/ReasonCodes; no new event/ReasonCode | PROHIBIT | FDR-007/012/017 | TV-019/028/036 | UNRESOLVED | No conflict semantics child edge. |
| A304-C07 | §7 L245-L255 | Audit history remains append-only; revalidation does not rewrite prior verification facts | REQUIRE | FDR-010/016 | TV-026/038 | UNRESOLVED | No append-only verification child edge. |

### 3.1 Eight per-type authority rows

The following eight existing records each cover the exact AUTH-30.4 §5 subsection only:
- `TR-AUTHORITY-REQUEST` — `UNVERIFIED`.
- `TR-AUTHORITY-POLICY` — `UNVERIFIED`.
- `TR-AUTHORITY-AUTHORIZATION` — `UNVERIFIED`.
- `TR-AUTHORITY-LAUNCH` — `UNVERIFIED`.
- `TR-AUTHORITY-RUNTIME` — `UNVERIFIED`.
- `TR-AUTHORITY-RESULT` — `UNVERIFIED`.
- `TR-AUTHORITY-MOCK` — `UNVERIFIED`.
- `TR-AUTHORITY-IMPORT` — `UNVERIFIED`.

The subsection records do not individually prove:
- each identity/version predicate;
- every unavailable/deleted/ambiguous/conflict branch;
- every non-authoritative caller/DOM/import/Executor claim exclusion;
- every type-specific unresolved owner, lookup, lifecycle, producer and profile dependency.

### 3.2 Owner decisions A30.4-01 through A30.4-08

All eight selections are B, as recorded in the pinned AUTH-30.4 decision register. This table records the existing selection and its consequence; it is not a new approval.

| Decision | EvidenceType | Selected option | Binding consequence | Relevant FDR |
|---|---|---|---|---|
| A30.4-01 | request | B | Host immutable task revision; scoped semantic identity only; no manifest tuple | FDR-009/011/015 |
| A30.4-02 | policy | B | Exact Host evaluation and immutable bound snapshot; no current-policy re-evaluation | FDR-009/011/019 |
| A30.4-03 | authorization | B | Host workflow/challenge/confirmation/non-secret lifecycle facts; secrets excluded | FDR-010/017 |
| A30.4-04 | launch | B | Exact Host execution.start_failed@1 only; no launch broadening | FDR-003/005 |
| A30.4-05 | runtime | B | Individually named Host observations and exact event-to-Evidence mapping | FDR-006/017 |
| A30.4-06 | result | B | Reference-only, at most one corresponding Result; independent verification; lifecycle remains unresolved | FDR-009/020 |
| A30.4-07 | mock | B | Exact Host Mock simulation record; registry only if separately approved; isolated from real execution | FDR-002/017 |
| A30.4-08 | import | B | Future Host receipt fact only; external claims untrusted; import source/association remains rejected | FDR-002/017 |

Decision rows are not separately represented as index records. The eight authority subsection traces do not encode option-selection provenance or every binding consequence.

## 4. AUTH-30.5 — digest, content and privacy atoms

| Atom | Source anchor | Atomic obligation | Class | Relevant FDR | Relevant F5/F6 vector | Edge state | Gap / exact existing trace |
|---|---|---|---|---|---|---|---|
| A305-G01 | §2 L26-L43 | Evidence remains metadata-only; storage_ref=NULL; no binary content storage | PROHIBIT | FDR-008 | TV-020/025 | UNRESOLVED | TR-CROSS-DIGEST-PRIVACY is blocked cross-cutting; child edge absent. |
| A305-G02 | §2 L26-L43 | evidence.registered@1 payload remains exactly evidence_type/source_type/evidence_digest | REQUIRE | FDR-007 | TV-018/019 | UNRESOLVED | No separate registration-envelope child edge. |
| A305-G03 | §2 L26-L43 | Digest domains (Evidence, content, task revision, policy snapshot, Result payload/result, external) are not interchangeable | PROHIBIT | FDR-009 | TV-021/022/023/024 | UNRESOLVED | Digest records do not separately map every domain pair. |
| A305-G04 | §2 L26-L43 | Byte-level verification requires exact Host-available bytes, Host recomputation, approved algorithm/representation and authoritative expected digest | REQUIRE | FDR-011/019 | TV-023/024/027; F6-TV-006 | UNRESOLVED | Cross digest record covers summary only; no child edge for every conjunct. |
| A305-G05 | §2 L26-L43 | JCS capability applies only where exact owning object contract names canonical JSON representation/version | CONDITIONAL | FDR-009/012/019 | TV-021/022/024/028 | UNRESOLVED | No JCS applicability edge per EvidenceType. |
| A305-G06 | §2 L26-L43 | Digest match does not prove origin, signer, provenance, safety, truth, authorization, execution or task success | PROHIBIT | FDR-009/010/017 | TV-021/023/026/036 | UNRESOLVED | No trust-separation child edge. |
| A305-G07 | §2 L26-L43 | Missing/unavailable/unsupported/stale/ambiguous inputs remain unverified, not pass or assumed failure | REQUIRE | FDR-010/011/019 | TV-023/027/028/033/046; F6-TV-006 | UNRESOLVED | No per-condition child trace. |
| A305-D01 | §3 L44-L77 | evidence_digest is registration metadata and its name does not prove content bytes exist or define its input object | PROHIBIT | FDR-007/009 | TV-018/021/023 | UNRESOLVED | No digest taxonomy child record. |
| A305-D02 | §3 L44-L77 | content_digest is Host-computed only from actual bytes under an approved flow; not equal to evidence_digest by assumption | CONDITIONAL | FDR-008/009/019 | TV-020/021/023 | UNRESOLVED | No exact child edge. |
| A305-D03 | §3 L44-L77 | Task revision digest is Host-authoritative only from exact immutable task revision; not Evidence byte verification | PROHIBIT | FDR-009/019 | TV-021/023 | UNRESOLVED | No exact child edge. |
| A305-D04 | §3 L44-L77 | Policy snapshot digest is valid only when bound to exact evaluation/snapshot; not another digest domain | CONDITIONAL | FDR-009/019 | TV-021/024 | UNRESOLVED | No exact child edge. |
| A305-D05 | §3 L44-L77 | Result payload_digest covers raw Result UTF-8 bytes; result_digest covers normalized JCS representation; neither equals Evidence digest by default | REQUIRE | FDR-009 | TV-022/023 | UNRESOLVED | No per-digest representation edge. |
| A305-D06 | §3 L44-L77 | External/original digest remains untrusted until compared to exact bytes under approved flow | REQUIRE | FDR-009/019 | TV-023/025 | UNRESOLVED | No child edge. |
| A305-D07 | §3 L44-L77 | Runtime/Mock/Authorization digest input/representation is not inferred | PROHIBIT | FDR-009/012 | TV-021/028 | UNRESOLVED | No per-type digest child record. |
| A305-D08 | §3.1-3.2 L57-L77 | String equality and syntax-valid digest do not establish same object, bytes, encoding, normalization, algorithm, version or trust boundary | PROHIBIT | FDR-009/019 | TV-021/023/024 | UNRESOLVED | No separate syntax-vs-byte-verification edge. |
| A305-J01 | §4.1 L80-L92 | JCS requires exact JSON object contract, identified JCS version, exact serialization boundary and Host computation from authoritative object | CONDITIONAL | FDR-009/012/019 | TV-021/022/024/028 | UNRESOLVED | No child edge for four conjuncts. |
| A305-J02 | §4.2-4.3 L93-L103 | Existing SHA-256/JCS facts remain object-scoped; unknown algorithm/encoding/version/schema/field set/normalization means unverified, no fallback | REQUIRE | FDR-009/011/012/019 | TV-021/022/027/028/042 | UNRESOLVED | No child edge for each unsupported representation. |
| A305-B01 | §5.1 L106-L118 | Metadata-only digest, authoritative metadata digest, exact Host-available bytes, unavailable bytes, partial/transformed bytes and unsupported representation are distinct availability classes | REQUIRE | FDR-011/019 | TV-023/024/027/028; F6-TV-006 | UNRESOLVED | No availability-class child records. |
| A305-B02 | §5.1-5.2 L106-L132 | No digest, length, filename, path, MIME, manifest, Result ref, DOM, screenshot, Executor path, imported manifest or URL proves Host has exact bytes | PROHIBIT | FDR-008/011/019 | TV-020/023/025/027 | UNRESOLVED | No per-source false-availability child edge. |
| A305-B03 | §5.2 L119-L132 | No arbitrary path read, remote fetch, URL dereference, temp file, cache, Base64 or copied domain payload to bypass boundary | PROHIBIT | FDR-008/017 | TV-020/025/036 | UNRESOLVED | No bypass-class child edge. |
| A305-B04 | §5.3 L133-L141 | No Evidence size ceiling, media allowlist, charset, encoding or text/binary admission is defined; Result 1 MiB is Result-only | PROHIBIT | FDR-008/012 | TV-020/025/028 | UNRESOLVED | No size/media child edge. |
| A305-P01 | §6.1 L144-L149 | Evidence metadata is minimized; no request/policy/auth/runtime/Result/Mock/import content duplication | PROHIBIT | FDR-008/017 | TV-020/025/036/037 | UNRESOLVED | No data-class-specific child records. |
| A305-P02 | §6.2 L150-L158 | Credential secrets, tokens, private keys, passwords, cookies and equivalent secrets excluded; only non-secret lifecycle facts may be considered under exact contract | PROHIBIT | FDR-017 | TV-025/036/037; F6-TV-010 | UNRESOLVED | No secret-class child edge. |
| A305-P03 | §6.2 L150-L158 | Runtime output and imported content may contain secrets/personal data; no capture, summary, filtering or export is authorized | PROHIBIT | FDR-017 | TV-025/036/037; F6-TV-010 | UNRESOLVED | No runtime/import privacy child edge. |
| A305-P04 | §6.2 L150-L158 | Caller labels safe/redacted/sanitized/secret-free do not prove handling occurred | PROHIBIT | FDR-017 | TV-036/037; F6-TV-010 | UNRESOLVED | No assertion-versus-attestation child edge. |
| A305-P05 | §6.3 L159-L172 | No scanning, malware verdict, archive extraction, remote resolution, normalization, redaction, tokenization, DLP, quarantine, rejection or raw-content diagnostics without contract | PROHIBIT | FDR-008/017 | TV-025/036/037; F6-TV-010 | UNRESOLVED | No individual processing-prohibition edges. |
| A305-T01 | §7.1-7.8 L175-L249 | Per-type digest/content disposition is distinct for request, policy, authorization, launch, runtime, result, mock and import | DEPENDENCY | FDR-008/009/011/019 | TV-021/022/023/024/025/027 | TRACE_PRESENT | Eight TR-DIGEST-* records exist at subsection scope only; they do not cover each bullet/condition. |
| A305-E01 | §8 L250-L268 | evidence.digest_verified@1 is SHA-256 expected_digest/actual_digest fact for actual-byte consistency; cannot be emitted from metadata string equality | REQUIRE | FDR-007/009/011 | TV-018/019/021/023/027 | UNRESOLVED | No event-field and emission-predicate child edge. |
| A305-E02 | §8 L250-L268 | Digest check does not admit source pair/association or promote provenance/authorization/execution/task-success status | PROHIBIT | FDR-002/004/009/010 | TV-021/026/031 | UNRESOLVED | No non-propagation child edge. |
| A305-R01 | §9 L269-L286 | Retention differs by type; expiry means cleanup review eligibility, not automatic deletion; references can block cleanup; audit append-only | REQUIRE | FDR-016/017 | TV-036/037/038; F6-TV-009/010 | UNRESOLVED | No per-type retention child edge; owner evidence absent. |
| A305-R02 | §9 L269-L286 | storage_ref NULL, no binary storage, no universal Evidence size/media policy; no bypass workaround | PROHIBIT | FDR-008/017 | TV-020/025/037 | UNRESOLVED | Cross digest row is blocked; no separate storage/limit edges. |

### 4.1 Eight per-type digest rows

The index contains eight exact subsection-level records:
- `TR-DIGEST-REQUEST` — `BLOCKED`.
- `TR-DIGEST-POLICY` — `BLOCKED`.
- `TR-DIGEST-AUTHORIZATION` — `BLOCKED`.
- `TR-DIGEST-LAUNCH` — `BLOCKED`.
- `TR-DIGEST-RUNTIME` — `BLOCKED`.
- `TR-DIGEST-RESULT` — `BLOCKED`.
- `TR-DIGEST-MOCK` — `BLOCKED`.
- `TR-DIGEST-IMPORT` — `BLOCKED`.

These records do not separately trace every digest input, expected-digest authority, byte availability, content prohibition, privacy class, or type-specific exception. The cross-cutting `TR-CROSS-DIGEST-PRIVACY` row is also BLOCKED and does not close the child obligations above.

### 4.2 Existing digest event boundary

The only stated existing event contract is `evidence.digest_verified@1` with `algorithm=sha256`, `expected_digest` and `actual_digest`, representing actual-byte digest consistency. It cannot be emitted merely because two metadata strings match or a digest string is syntactically valid. This event does not admit a source pair, association tuple, content ingestion or verification-status promotion.

### 4.3 AUTH-30.5 decisions A30.5-01 through A30.5-08

| Decision | Topic | Selection | Binding consequence | Relevant FDR |
|---|---|---|---|---|
| A30.5-01 | Digest domain separation | B | Bind each digest to exact domain object and representation; no implicit equivalence. | FDR-009 |
| A30.5-02 | Algorithm and canonicalization | B | JCS only under exact owning JSON contract; preserve scoped SHA-256/Result semantics. | FDR-009/012 |
| A30.5-03 | Expected digest authority | B | Expected digest must be Host-authoritative or separately trusted under approved contract. | FDR-009/019 |
| A30.5-04 | Byte availability | B | Exact Host-available bytes and Host recomputation required for byte verification. | FDR-011/019 |
| A30.5-05 | Metadata-only/content boundary | B | No transient content flow, storage workaround or content duplication is authorized. | FDR-008/017 |
| A30.5-06 | Privacy and secret handling | B | Secrets/content handling stays closed; no scanner, redactor, DLP or rejection behavior. | FDR-017 |
| A30.5-07 | Per-type digest application | B | Digest applicability remains per type and exact object; no universal digest profile. | FDR-009/012 |
| A30.5-08 | Limits, media and unsupported inputs | B | Evidence limits remain unresolved; Result 1 MiB remains Result-only; unknown representations unverified. | FDR-008/011/012 |

All eight selections are B as recorded in the pinned source. No new digest algorithm, content flow, media policy, privacy scanner, redactor, DLP behavior or universal profile is approved.

## 5. AUTH-30.5 fixture candidate decomposition

AUTH-30.5 §12 lists 18 fixture requirements. They remain design candidates, not assigned executable fixture IDs, tests, test results or pass evidence. The FX305 labels below are inventory-local references only.

| Candidate | Exact source anchor | Fixture obligation | Relevant FDR | Relevant vector | State |
|---|---|---|---|---|---|
| FX305-01 | AUTH-30.5 §12 L352 | Same digest string used for two different domain objects; no implicit equivalence. | FDR-009 | TV-021 | specification only |
| FX305-02 | AUTH-30.5 §12 L353 | evidence_digest versus content_digest versus task revision digest versus policy snapshot digest. | FDR-009 | TV-021/023 | specification only |
| FX305-03 | AUTH-30.5 §12 L354 | Result payload_digest versus result_digest versus Evidence digest, including same string with different representation. | FDR-009 | TV-022/023 | specification only |
| FX305-04 | AUTH-30.5 §12 L355 | JCS applied to an object whose owner contract specifies JCS versus an object without that contract. | FDR-009/012 | TV-021/024 | specification only |
| FX305-05 | AUTH-30.5 §12 L356 | Caller-supplied expected digest versus Host-authoritative expected digest. | FDR-009/019 | TV-023 | specification only |
| FX305-06 | AUTH-30.5 §12 L357 | Syntax-valid digest with no bytes; no evidence.digest_verified@1 and status remains unverified. | FDR-011 | TV-018/027 | specification only |
| FX305-07 | AUTH-30.5 §12 L358 | Exact bytes available under a future approved flow versus unavailable, deleted, truncated or transformed bytes. | FDR-011/019 | TV-023/027 | specification only |
| FX305-08 | AUTH-30.5 §12 L359 | Unsupported algorithm, encoding, canonicalization version, schema version or ambiguous byte boundary. | FDR-011/012 | TV-028 | specification only |
| FX305-09 | AUTH-30.5 §12 L360 | Host recomputation matches expected digest versus definitive mismatch only under future approved predicate. | FDR-019 | TV-023 | specification only |
| FX305-10 | AUTH-30.5 §12 L361 | Matching digest but untrusted source; provenance remains independent. | FDR-009/017 | TV-023/036 | specification only |
| FX305-11 | AUTH-30.5 §12 L362 | Attempt to hash or persist credential secret material; prohibited. | FDR-017 | TV-025 | specification only |
| FX305-12 | AUTH-30.5 §12 L363 | Attempt to store raw runtime output, request body, policy document, Result payload or imported file in Evidence. | FDR-008/017 | TV-025 | specification only |
| FX305-13 | AUTH-30.5 §12 L364 | Attempt to use Result 1 MiB limit as Evidence byte limit. | FDR-008 | TV-020 | specification only |
| FX305-14 | AUTH-30.5 §12 L365 | Attempt to bypass storage boundary with Base64, event payload, Result JSON, arbitrary path, remote URL or hidden temporary file. | FDR-008 | TV-020/025 | specification only |
| FX305-15 | AUTH-30.5 §12 L366 | Attempt parser, scanner, malware verdict, archive extraction, redaction, DLP or content rejection without approved contract. | FDR-008/017 | TV-025 | specification only |
| FX305-16 | AUTH-30.5 §12 L367 | Digest-only Import Evidence with claimed origin; imported provenance remains unverified. | FDR-009/017 | TV-023 | specification only |
| FX305-17 | AUTH-30.5 §12 L368 | Mock digest matches but Host Mock producer/registry authority absent; no provenance pass. | FDR-002/017 | TV-031/036 | specification only |
| FX305-18 | AUTH-30.5 §12 L369 | Missing/unavailable/ambiguous authoritative input versus approved definitive mismatch; distinguish unverified from failed. | FDR-010/011 | TV-027 | specification only |

The candidate list does not establish fixture implementation. FDR-013 applies if prose candidates are represented as runnable or passed tests.

## 6. AUTH-31.3.1 — historical format/version atoms

| Atom | Source anchor | Atomic obligation | Class | Relevant FDR | Relevant F5/F6 vector | Edge state | Gap / exact existing trace |
|---|---|---|---|---|---|---|---|
| A3131-H01 | §2 L28-L50 | Evidence row has no schema_version/record_version/profile_id/check_id; event schema versions and unrelated registry IDs do not define Evidence Record version | PROHIBIT | FDR-012/021 | TV-028/029/051 | UNRESOLVED | TR-RECORD-VERSION-AUTHORITY is blocked at §2 only. |
| A3131-H02 | §3 L51-L70 | Unversioned record remains format-unknown; preserve as stored and do not infer profile | REQUIRE | FDR-011/012/019 | TV-027/028; F6-TV-006 | UNRESOLVED | TR-HISTORICAL-COMPATIBILITY covers entire matrix only. |
| A3131-H03 | §3 L51-L70 | Event schema version does not transfer to Evidence row | PROHIBIT | FDR-012/021 | TV-028/029/051 | UNRESOLVED | No row-specific edge. |
| A3131-H04 | §3 L51-L70 | Unknown version or unavailable authoritative decoder remains UNVERIFIABLE; no newest-reader fallback | REQUIRE | FDR-011/012/015 | TV-028/042/046; F6-TV-006/008 | UNRESOLVED | No row-specific edge. |
| A3131-H05 | §3 L51-L70 | Malformed/truncated/uninterpretable records are not repaired, normalized, default-filled or inferred; parsing failure alone is not definitive failed | PROHIBIT | FDR-010/011/012 | TV-026/027/028 | UNRESOLVED | No row-specific edge. |
| A3131-H06 | §3 L51-L70 | Conflicting format/version or identity indicators remain ambiguous; no precedence/recency/best-effort choice | REQUIRE | FDR-011/015 | TV-027/042/046; F6-TV-006/008 | UNRESOLVED | No row-specific edge. |
| A3131-H07 | §3 L51-L70 | Missing authority and unavailable source/store/decoder are distinct from definitive content contradiction | REQUIRE | FDR-010/011/015 | TV-027/042/046; F6-TV-006/008 | UNRESOLVED | No row-specific edge. |
| A3131-H08 | §3 L51-L70 | Ambiguous identity does not select first/latest/closest candidate | PROHIBIT | FDR-011/015 | TV-027/042 | UNRESOLVED | No row-specific edge. |
| A3131-H09 | §3 L51-L70 | Potential legacy compatibility requires exact owner-approved historical contract and tested reader; no automatic status promotion | CONDITIONAL | FDR-012/015/017 | TV-028/036/042; F6-TV-008/010 | UNRESOLVED | No owner attestation or exact decoder edge. |
| A3131-H10 | §3 L51-L70 | Historical read-only format cannot be used for new writes or in-place upgrade | PROHIBIT | FDR-012/016 | TV-028/038 | UNRESOLVED | No read-only lifecycle edge. |
| A3131-H11 | §3 L51-L70 | Digest mismatch may be failed only if an approved exact byte-level profile predicate says so; otherwise unverified | CONDITIONAL | FDR-010/011/019 | TV-023/026/027 | UNRESOLVED | No approved profile/check IDs or predicate. |
| A3131-H12 | §3 L51-L70 | Rejected registration/projection state remains distinct from Evidence verification failed | PROHIBIT | FDR-010 | TV-026 | UNRESOLVED | Cross status record only. |
| A3131-H13 | §3.1-3.2 L71-L82 | No supported legacy format is established; absence in reviewed sources is not owner attestation that none exists elsewhere | REQUIRE | FDR-015/016/017 | TV-036/038/042; F6-TV-008/009/010 | UNRESOLVED | Existing TR-HISTORICAL-COMPATIBILITY is UNVERIFIED; owner evidence absent. |

### 6.1 Historical compatibility decision boundary

- LV-01: semantic non-inference is closed; positive Evidence Record format/version authority remains absent/blocked.
- LV-02: conservative historical handling matrix is closed; positive legacy compatibility is not established.
- No supported legacy format, decoder, Evidence Record version, Profile ID or Check ID is declared or allocated.
- Absence of positive support in reviewed sources is not an owner attestation that no implementation exists elsewhere.
- Historical bytes/metadata remain immutable; no backfill, normalization, repair, migration or rewrite.

The index's `TR-RECORD-VERSION-AUTHORITY` and `TR-HISTORICAL-COMPATIBILITY` rows remain respectively BLOCKED and UNVERIFIED. They do not trace each matrix state independently.

## 7. Required-edge gap ledger

| Edge family | Required relation | Existing exact support | State |
|---|---|---|---|
| E-01 per-type authority | each EvidenceType authority subsection → authority row | 8 `TR-AUTHORITY-*` | TRACE_PRESENT at subsection level |
| E-02 identity/version | each identity, version and lifecycle claim → exact owner contract | subsection rows only | UNRESOLVED |
| E-03 metadata fields | each allowed/forbidden field → exact schema/manifest authority | no field-level rows | UNRESOLVED |
| E-04 resolution behavior | each missing/deleted/unavailable/ambiguous/conflict branch → status predicate | broad status/read-side rows | UNRESOLVED |
| E-05 digest taxonomy | each digest domain and representation → owning object contract | 8 `TR-DIGEST-*` plus cross row | TRACE_PRESENT at subsection level; child edges UNRESOLVED |
| E-06 digest byte proof | expected digest authority + exact bytes + algorithm + representation + Host recomputation | cross digest row only | BLOCKED / UNRESOLVED |
| E-07 JCS applicability | exact object/schema/version/serialization boundary → digest predicate | no per-object JCS edges | UNRESOLVED |
| E-08 content availability | each positive/negative/partial/unsupported availability class → authorized transport boundary | no class-level rows | UNRESOLVED |
| E-09 privacy/data classes | each secret/personal/content class → owner approval and retention/access policy | cross digest/privacy row | BLOCKED |
| E-10 retention/storage | per-type retention, cleanup eligibility, reference blockers and storage limits → owner evidence | broad gate/digest rows | BLOCKED / UNRESOLVED |
| E-11 historical version | each historical format state → exact reader/decoder and compatibility authority | 2 historical rows | TRACE_PRESENT at matrix scope; child edges UNRESOLVED |
| E-12 decisions | each owner decision → option B → binding consequence | source decision registers only | UNRESOLVED |
| E-13 fixtures | each of 18 AUTH-30.5 candidates → exact positive/negative/boundary executable fixture | no fixture child records | UNRESOLVED |
| E-14 rule/vector | each atom → exact FDR trigger and TV/F6 subcase | catalogs only | UNRESOLVED as index edge |
| E-15 owner attestation | each asserted owner, backend, retention, deletion or capability → accepted source evidence | no new owner attestation | BLOCKED |

## 8. Bounded counts and coverage

| Population | Count |
|---|---:|
| AUTH-30.4 general authority/metadata/conflict atoms | 24 |
| AUTH-30.5 digest/content/privacy/event/retention atoms | 31 |
| AUTH-31.3.1 historical compatibility atoms | 13 |
| Total bounded atoms in this ledger | 68 |
| AUTH-30.4 per-type authority rows | 8 |
| AUTH-30.5 per-type digest rows | 8 |
| AUTH-30.5 fixture candidates | 18 |
| AUTH-30.4 owner decisions | 8 |
| AUTH-30.5 owner decisions | 8 |
| Historical compatibility matrix states | 13 |
| Exact per-type authority index rows | 8 |
| Exact per-type digest index rows | 8 |
| Historical version/compatibility index rows | 2 |
| Child-level exact trace edges newly established | 0 |
| Complete claim-level denominator for these source families | **UNKNOWN** |
| Complete PR01-F claim-level denominator | **UNKNOWN** |

The atom counts are a bounded inventory of the explicitly enumerated source sections, not proof that every claim in every referenced authority document has been exhausted. The existing 8 authority, 8 digest and 2 historical rows remain valid at their recorded subsection/matrix scope. They are not counted as child-level trace edges. No coverage percentage is calculated because the complete denominator is unknown.

## 9. Next step

Proceed with **PR01-F.7.17 — AUTH-30.6 Per-Type Predicate and Verification-Status Claim Atomization**:
1. Pin AUTH-30.6 and its exact predecessor/owner sources.
2. Atomize each per-type predicate into authoritative input, representation/version, lookup, comparison and definitive-failure condition.
3. Separate `verified`, `failed`, `unverified`, `rejected` and the currently unavailable `not_applicable` disposition.
4. Map exact claims to FDR-010/011/012/015/016/017/019 and TV/F6 vectors only when the trigger matches.
5. Keep Profile/Check IDs unallocated and preserve every owner/lookup/read-side blocker.
6. Do not execute fixtures, tests, checker code or CI.

## 10. Non-authorization

This document does not:
- modify AUTH-30.4, AUTH-30.5, AUTH-31.3.1, AUTH-31.3.2, F2, F5, F6 or the v1 index;
- admit a new source pair, association tuple, event mapping, metadata field, Evidence content flow, byte-processing path or storage capability;
- allocate an Evidence Record format/version, Profile ID, Check ID, verifier ID or fixture ID;
- authorize JCS for every EvidenceType, a universal digest, binary Evidence, transient byte processing, arbitrary paths, remote fetch, Base64 or copied domain payload;
- authorize scanning, malware verdicts, archive extraction, redaction, tokenization, DLP, quarantine, content rejection or secret handling;
- declare historical formats supported or authorize historical rewrite/migration;
- claim any fixture executed or passed;
- change checker code, tests, CI, schema, registry, database or runtime;
- activate Executors, enable production side effects or merge PR #102.

**PR01-E Evidence verification exit remains NOT PASSED.** PR #102 must remain Open / Draft / Unmerged.
