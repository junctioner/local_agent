# PR01-E AUTH-29 — Cross-Type Evidence Verification Consistency Audit

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: cross-type consistency audit completed; implementation readiness not established
- Date: 2026-12-11
- Target: PR #102 draft branch
- Scope: reconcile AUTH-28.1 through AUTH-28.8 decisions against AUTH-24 through AUTH-27 and the existing EvidenceCatalog/event contracts
- Method: source-backed documentation audit; no new per-type permissions or executable verification contracts are approved
- Safety: execution_enabled=false; all executors remain disabled

## 1. Audit purpose and conclusion

AUTH-28.1 through AUTH-28.8 have separately recorded the design direction for all eight existing EvidenceType values. AUTH-29 consolidates those outcomes and checks them against the shared authority, source-admission, association, status, digest, storage and retention constraints.

**Conclusion: the eight per-type decision packets are semantically compatible at the approved design level. They do not yet form an implementation-ready Evidence verification contract.**

The following shared constraints remain binding:
- EvidenceType remains the existing eight-value enum: request, policy, authorization, launch, runtime, result, mock and import.
- Evidence source_type remains a separate seven-value enum; enum membership is not admission.
- The current EvidenceCatalog source matrix remains closed for every cell except the exact launch + native_host + execution.start_failed@1 special case.
- Unapproved association tuples remain fail-closed and are defined only by owning event/domain contracts.
- Evidence remains metadata-only; evidence.storage_ref=NULL; evidence.registered@1 payload remains exactly evidence_type, source_type and evidence_digest.
- No per-type verification profile/check ID/version is assigned by AUTH-28.
- Initial status remains unverified; verified requires all approved checks to pass on authoritative inputs; failed requires a definitive approved failure; unavailable/ambiguous prerequisites remain unverified; not_applicable requires explicit per-type approval.
- Byte-level digest verification requires actual bytes and Host recomputation. Digest consistency does not establish provenance or truth.
- Positive, negative and boundary fixtures are required for every future approved source/association/profile combination.
- WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.

No cross-type conflict was found that authorizes broadening these constraints. Several packet headers had stale “owner decision required/requested” status labels despite completed approval records; those status labels were reconciled in this audit pass. Historical decision content was not changed.

## 2. Per-type approved semantic scope

| EvidenceType | Approved semantic scope | Authority anchor | Important non-inference |
|---|---|---|---|
| request | Verify only exact approved relationships to immutable Host task revisions and authoritative digest/validation facts; task/revision association applies only where the owning use case is task-revision-scoped. | Host task revision, Host digest, exact approved schema/canonicalization and Host-authored validation facts. | A matching stored digest is a metadata/reference check, not byte-level verification; provenance is separate from verification. |
| policy | Verify reference integrity to one exact immutable Host policy evaluation and selected authoritative consistency facts; do not re-evaluate policy. | Host evaluation record and exact immutable policy/catalog snapshot used by that evaluation. | Evidence does not make a new policy decision; provenance remains separate from verification. |
| authorization | Describe/reference only explicitly identified Host-authored authorization workflow facts and non-secret lifecycle metadata. | Host-owned authorization workflow records and exact owning contract versions. | Prompted is not acknowledged; confirmation does not prove identity or legal consent; issued, consumed, expired, invalidated and revoked remain distinct. |
| launch | Limited to the existing Host-generated execution.start_failed@1 special case unless separately approved. | Exact Host event and Evidence registration under the narrow process-creation failure contract. | A failed process-creation call with uncertainty is not proof that no process was created; launch Evidence verification is not task or execution success. |
| runtime | Consider only explicitly named runtime-observation event contracts; preserve each event's own semantics and Host authority. | Host-established facts under exact owning event contracts; Executor-originated content remains distinct. | Event catalog membership does not admit Evidence; progress, completion, exit status, stop confirmation and task/Result success are not interchangeable. |
| result | Initial scope is reference-only to an existing Result; Result and Evidence verification remain independent. | Exact Result identity/lifecycle and owning association contract. | Result.source_type is not Evidence.source_type; Result verification does not automatically verify Evidence; no Result body is copied into Evidence. |
| mock | Metadata Evidence describing a simulation recorded by an explicitly approved Host Mock producer; no real-execution meaning. | Future Host-authored immutable simulation record and producer contract; scenario/generator registry only if separately approved. | Mock Result semantics do not transfer to Mock Evidence; labels/digests do not prove Host Mock provenance or simulation truth. |
| import | Metadata Evidence describing external material and Host-observed receipt; imported provenance remains untrusted. | Future Host import receipt contract; external trust policy only if separately approved. | Receipt, digest, parsing or schema validity does not authenticate creator, origin, signature, embedded claims or content truth. |

## 3. Owner decision record consistency

The approved decision values are not uniformly B; AUTH-29 preserves the exact historical selections.

| Packet | Decision selections |
|---|---|
| AUTH-28.1 request | A28-01 B; A28-02 B; A28-03 A; A28-04 B; A28-05 A; A28-06 B; A28-07 B; A28-08 A |
| AUTH-28.2 policy | A28.2-01 B; A28.2-02 B; A28.2-03 B; A28.2-04 B; A28.2-05 B; A28.2-06 A; A28.2-07 B; A28.2-08 A |
| AUTH-28.3 authorization | A28.3-01 through A28.3-08: B |
| AUTH-28.4 launch | A28.4-01 through A28.4-08: B |
| AUTH-28.5 runtime | A28.5-01 through A28.5-08: B |
| AUTH-28.6 result | A28.6-01 through A28.6-08: B |
| AUTH-28.7 mock | A28.7-01 through A28.7-08: B |
| AUTH-28.8 import | A28.8-01 through A28.8-08: B |

The A selections in AUTH-28.1 and AUTH-28.2 are intentional:
- Request digest equality against an authoritative stored revision is a metadata/reference check only; byte-level verification still requires actual bytes and Host recomputation.
- Request provenance remains independent of verification status.
- Request fixtures are a prerequisite before profile approval.
- Policy provenance remains independent of verification status.
- Policy semantic requirements are approved before exact profile/check IDs and immutable versions are assigned; fixtures and predicates must be finalized first.

These choices are consistent with AUTH-26 and AUTH-27. They do not weaken the shared provenance/status separation or fixture gate.

## 4. Cross-type source admission matrix

AUTH-24's effective EvidenceType × Evidence source_type matrix remains the authoritative current disposition:

| EvidenceType | native_host | firefox_extension | user_interaction | executor_observation | imported | mock | chatgpt_dom |
|---|---|---|---|---|---|---|---|
| request | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| policy | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| authorization | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| launch | Allow only for execution.start_failed@1 | Reject | Reject | Reject | Reject | Reject | Reject |
| runtime | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| result | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| mock | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| import | Reject | Reject | Reject | Reject | Reject | Reject | Reject |

“Reject” means not admitted by the currently approved EvidenceCatalog contract. It does not permanently prohibit a future source pair. A future pair requires a source-backed producer contract, explicit owner-approved matrix revision and positive/negative/boundary fixtures.

Important separations:
- Result.source_type rules do not authorize Evidence source_type pairs.
- EvidenceType=mock does not automatically admit Evidence source_type=mock or native_host.
- EvidenceType=import does not automatically admit Evidence source_type=imported.
- A source-untrusted event does not independently authorize an otherwise rejected Evidence registration pair.
- Event catalog membership does not grant Evidence registration/source/association permission.

## 5. Cross-type association boundary

AUTH-25 remains the controlling association policy.

| EvidenceType | Current effective association disposition |
|---|---|
| request | No per-type tuple is admitted by this audit; exact task/revision semantics remain conditional on the owning request contract. |
| policy | Exact evaluation identity and task/revision scope may be checked semantically, but no physical Evidence association field/tuple is added by AUTH-28.2. |
| authorization | Only exact owning authorization workflow bindings; no generic task/attempt/Result tuple. |
| launch | Exact event-level task/attempt/Host-session requirements apply only to execution.start_failed@1; no general launch manifest allowlist. |
| runtime | Event envelope and Evidence manifest remain independent; exact per-event/per-type tuple required. |
| result | One explicit Result reference is a candidate under the exact owning tuple; existence and same-task checks; no inferred propagation. |
| mock | No inheritance from Mock Result task-scoped/no-attempt semantics; no general task/attempt/Result tuple. |
| import | Imported provenance does not authorize local task/attempt/Result linkage. |

Global invariants:
1. Any supplied attempt must resolve to an existing attempt and belong to the same task.
2. Task identity is never inferred from an attempt-only reference.
3. Any supplied Result must resolve to the corresponding Result and must not cross task boundaries.
4. Event-envelope associations do not automatically populate Evidence manifests; the inverse is also not inferred.
5. Taskless/global/session scope, multi-task sharing, multi-attempt sharing and multi-Result sharing are not admitted without an explicit owning contract.
6. Unapproved tuples fail closed. Atomic persistence does not broaden association scope.

## 6. Cross-type verification status and provenance

AUTH-26 remains the common status floor; AUTH-28 does not approve a per-type exception.

| Status | Cross-type rule |
|---|---|
| unverified | Initial state; also retained when required authority, bytes, registry, profile, check or other prerequisite is missing, unavailable or ambiguous. |
| verified | Only when every check in the exact approved, versioned per-type profile passes on authoritative inputs. The status must not overstate what the checks actually prove. |
| failed | Only for a definitive failure under an approved check predicate. Missing/unavailable/ambiguous inputs alone are not definitive failures. |
| not_applicable | Not granted by AUTH-28; requires explicit EvidenceType-specific approval and predicate. |

Provenance and verification status remain independent:
- a record may be internally consistent while original source trust remains unknown;
- source labels do not authenticate the producer;
- schema validation does not authenticate origin;
- digest consistency does not authenticate origin or truth;
- a verified check must be described narrowly and cannot be generalized into real execution success, authorization, identity or external-world truth.

Authorization-specific distinctions and Mock/Import provenance limits remain additional type-specific constraints, not replacements for the shared status model.

## 7. Digest, content and storage boundary

The following are consistent across the eight packets and the normative baseline:
- A syntactically valid digest is not a verified digest.
- Host byte-level verification requires actual bytes and Host recomputation under an exact approved representation/algorithm contract.
- A stored reference digest match (such as request revision digest) is a reference/consistency check, not byte-level verification.
- Result digest, Evidence digest, external original digest and any policy/catalog digest are not interchangeable without an exact owning contract.
- Digest consistency does not establish source trust, content safety, authorization, execution truth or task success.
- Evidence remains metadata-only. evidence.storage_ref=NULL.
- evidence.registered@1 payload remains exactly evidence_type, source_type and evidence_digest.
- No binary Evidence, Base64 workaround, arbitrary path, remote fetch, copied Result body or content-bearing Evidence is authorized.
- Content/schema checks remain unavailable unless exact content and an approved content contract are provided through a separately authorized boundary. No generic parser, scanner, redactor or rejection behavior is created.

## 8. Retention reconciliation

AUTH-24's per-type metadata retention decisions remain distinct and are not generalized:

| EvidenceType | Approved metadata retention |
|---|---|
| request | At least as long as referencing audit event(s); relative lifecycle, no numeric duration. |
| policy | At least as long as referencing audit event(s); relative lifecycle, no numeric duration. |
| authorization | At least as long as referencing audit event(s); relative lifecycle, no numeric duration. |
| launch | At least as long as referencing audit event(s); relative lifecycle, no numeric duration. |
| runtime | At least as long as referencing audit event(s); relative lifecycle, no numeric duration. |
| result | Coordinate with associated Result lifecycle; Result retention duration remains unresolved. |
| mock | 30 days after associated task reaches terminal state, then cleanup review eligibility. |
| import | 90 days after import, then cleanup review eligibility. |

For every type:
- expiry/eligibility is not automatic deletion;
- retained audit events, Result records and other live references may block cleanup;
- audit history remains append-only;
- no binary Evidence cleanup is authorized because Evidence storage remains metadata-only;
- Evidence metadata retention does not determine retention for exports, diagnostics, imported audit packages, Result payloads, authorization snapshots or source files.

## 9. Approval-packet metadata reconciliation

The audit found stale status labels in the first six AUTH-28 packet headers. The decision registers were already present and the owner approvals were not changed. The following metadata-only corrections were committed:
- AUTH-28.1 through AUTH-28.4: status now reflects that all eight owner decisions in each packet are approved.
- AUTH-28.5: status now reflects all eight B approvals; the stale sentence saying decisions were pending was replaced with the approval state.
- AUTH-28.6: status now reflects all eight B approvals.
- AUTH-28.7 and AUTH-28.8 already reflected recorded decisions and required no status correction.

These corrections do not remove the per-type open gates or assign profiles. The headings “Owner decisions requested” remain as historical labels for the original decision sections; the owner decision registers are the operative approval records.

## 10. Remaining cross-type gates

The following prevent implementation readiness and remain open:

1. Complete source-backed EvidenceType × source_type admission matrix revision for any additional pair. Current matrix remains closed except the exact launch special case.
2. Exact owning event/domain association tuples for each intended Evidence use case, including required/optional/forbidden cardinality and event-to-manifest mapping.
3. Exact authoritative producer/event/record contract for each EvidenceType.
4. Exact per-type check predicates, required inputs, missing/unavailable behavior and definitive failure semantics.
5. Exact immutable profile/check identifiers and versions, after requirements and fixtures are complete.
6. Append-only verification-fact representation and permitted status projection transitions, without inventing event or payload fields.
7. Exact digest fields, representation, algorithm, canonicalization and byte availability rules for each selected check.
8. Result lifecycle eligibility and Result/Evidence reference cleanup behavior.
9. Host Mock producer record, scenario/generator registry decisions and lifecycle.
10. Host Import receipt/identity contract; import source pair admission; any import format/schema; any external signature/trust-root/revocation/timestamp policy.
11. Authorization secret-handling and any input scanning/rejection behavior only under separate security contracts; no such behavior is authorized by AUTH-28.
12. Runtime output-summary schema, privacy classification and secret-handling contract.
13. Positive, negative and boundary fixtures for every future approved source/event/association/profile combination.
14. Existing ReasonCode/event mapping only where the owning contract requires it; no new ReasonCode is presumed or introduced.
15. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation. CI Windows Server 2022 does not replace it.

## 11. Readiness determination and recommended next work

**Readiness: design requirements consolidated; Evidence verification implementation is not ready.**

AUTH-29 closes the cross-type consistency audit only. It does not declare the EvidenceCatalog complete or the Schema Registry ready for implementation.

Recommended next work is **AUTH-30.1 — Evidence Verification Contract Closure Plan**:
- order the remaining gates by dependency;
- identify exact source documents and owning contracts needed for each gate;
- separate contract-definition work from profile/check allocation;
- define a traceability matrix from EvidenceType → source pair → owning event/record → association tuple → authoritative inputs → check predicate → status semantics → fixtures;
- preserve all current fail-closed defaults;
- keep implementation blocked until WP00 E1 local acceptance and all required contract/fixture gates are complete.

No source/association permission, profile, check ID, event, payload, ReasonCode, Schema, Manifest, DDL, migration or runtime behavior is approved by this recommendation.

## 12. Safety and scope

Documentation-only audit. No code or tests are changed. No historical assets are inspected. No schema, manifest, registry, event, payload, ReasonCode, DDL, migration, storage, verifier, parser, signature subsystem, import transport, export behavior, UI or runtime behavior is changed. No process is launched, no Executor is activated, and no production credential is issued or consumed. execution_enabled=false; all executors remain disabled. PR #102 must remain Draft, Open and unmerged.

---

AUTH-29 is a consistency and readiness audit of AUTH-28.1 through AUTH-28.8. It does not supersede any owner decision or parent contract.
