# B-02 WP02 Evidence / Recovery Observation Contract Gap Refinement

- Branch: `design/clea-v1-b01-ddl`
- Status: design-gap analysis only; no production DDL or migration SQL is authorized by this document.
- Scope: reconcile the authoritative M2.7.3, M2.9.6, M2.9.7, M2.10.12 and M2.10.13 contracts for Evidence associations and Recovery Observation persistence.
- Safety baseline unchanged: `execution_enabled=false`; all Executors remain disabled.

## 1. Source documents inspected

| Document | Relevant contract |
|---|---|
| `docs/M2.7.3-AUDIT-STATE-EVIDENCE-DESIGN.md` | Evidence registration event and broad Evidence metadata semantics |
| `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md` | Evidence event payloads, Evidence/source enums, special launch Evidence rule |
| `docs/M2.9.7-RECOVERY-EVIDENCE-BACKUP-AND-MANUAL-REMEDIATION-DESIGN.md` | Recovery Observation enum, association requirements, strict-schema requirement |
| `docs/M2.10.12-WP07-RESULT-V2-EVIDENCE-PIPELINE-DESIGN.md` | Result source semantics and proposed Evidence catalog examples |
| `docs/M2.10.13-WP08-RECOVERY-RECONCILIATION-BACKUP-DESIGN.md` | Recovery Observation/Evidence reconciliation requirements |

## 2. Confirmed Evidence contract

### 2.1 Authoritative Evidence source_type values

M2.10.12 §7.1 explicitly points to the M2.9.6 Event Enum Catalog. The allowed Evidence `source_type` values are:

- `native_host`
- `firefox_extension`
- `user_interaction`
- `executor_observation`
- `imported`
- `mock`
- `chatgpt_dom`

This is the Evidence source enum. It must not be confused with Result `source_type` (`host_internal`, `mock`, `executor_observation`, `imported`, `unknown`) or Event envelope source.

### 2.2 Evidence type catalog is not fully closed by the inspected authority

M2.9.6 defines `evidence_type` as a controlled Domain Enum and describes broad semantic categories (request/policy/authorization/launch/runtime/result/mock/import). M2.10.12 §7.2 gives examples such as `result_payload`, `result_manifest`, `schema_validation`, `digest_check`, `provenance_observation`, `launch`, `imported_artifact`, and `mock_fixture`, but explicitly prohibits treating these examples as an amendment to the authoritative M2.7.3/M2.9.6 catalog.

Therefore the example list is not adopted as a normative complete allowlist here. The precise canonical EvidenceType symbol inventory and its per-type source allowlist still require a single authoritative catalog reference or an explicit amendment to that catalog.

### 2.3 Confirmed special-case rule

For `execution.start_failed` only, M2.9.6 §5.2.4 requires the referenced launch Evidence to have:

- `source_type=native_host`
- `evidence_type=launch`

This special case must not be generalized to every Evidence row or every event that happens to describe a launch.

### 2.4 Association rules that are already explicit

- An Evidence row may carry task, attempt and result associations when applicable.
- Any non-null attempt association must reference an existing attempt and be consistent with its task.
- The inspected contracts do not provide a complete per-EvidenceType required/optional/forbidden matrix for task_id, execution_attempt_id and result_id.
- A registered Evidence record is not thereby trusted or digest-verified.
- Evidence used by a Recovery Observation may remain unverified; association is a traceability requirement, not a trust upgrade.

## 3. Confirmed Recovery Observation contract

M2.9.7 §3.3 defines the fixed ObservationType allowlist:

1. `DATABASE_OPENED`
2. `SCHEMA_CHECKED`
3. `AUDIT_CHECKED`
4. `TRANSACTION_GROUP_CHECKED`
5. `BASE_RECORDS_CHECKED`
6. `PROJECTION_CHECKED`
7. `PROCESS_IDENTITY_OBSERVED`
8. `PROCESS_EXIT_OBSERVED`
9. `RESULT_RECEIVED`
10. `RESULT_VERIFIED`
11. `EVIDENCE_VERIFIED`
12. `EXTERNAL_STATEMENT_RECORDED`
13. `BACKUP_VERIFIED`
14. `RESTORE_DIFF_COMPUTED`
15. `MANUAL_DECISION_RECORDED`

The same section establishes:

- `observation_id` is Host-generated and unique.
- `task_id` and `execution_attempt_id` are nullable exact associations.
- `evidence_id` is required for every persisted observation emitted through `execution.recovery_observation_recorded`.
- The referenced Evidence must already be registered; it may be unverified.
- `observation_json` must use a strict schema selected by `observation_type`; unknown fields are rejected and size is limited.

## 4. Remaining normative gaps

The following contracts are not specified sufficiently by the inspected authoritative documents to safely encode as SQL CHECK constraints, composite foreign keys, triggers, or strict JSON validators:

### G-1 EvidenceType association matrix

For every canonical EvidenceType, specify:
- allowed Evidence source_type values;
- task_id: required / nullable / forbidden;
- execution_attempt_id: required / nullable / forbidden;
- result_id: required / nullable / forbidden;
- whether an attempt association must be paired with task_id;
- any event-specific restrictions beyond the `execution.start_failed` launch rule.

### G-2 ObservationType association matrix

For each of the 15 ObservationTypes, specify:
- task_id: required / nullable / forbidden;
- execution_attempt_id: required / nullable / forbidden;
- whether attempt implies task and the exact consistency rule;
- permitted EvidenceType/source_type combinations for its required evidence_id, if narrower than the general Evidence rules.

M2.9.7 currently makes task_id and execution_attempt_id nullable at the physical-field level but does not provide the per-ObservationType applicability matrix.

### G-3 Strict Observation JSON Schemas

For each of the 15 ObservationTypes, specify:
- schema version / stable schema identifier;
- required and optional properties;
- property types, enum allowlists, ID formats and timestamp formats;
- additionalProperties=false;
- maximum encoded byte length, nesting depth, array length and string lengths;
- secret/path redaction constraints;
- canonicalization and digest treatment, if any.

M2.9.7 requires strict per-type schemas but does not enumerate their property-level definitions in the inspected section. M2.10.13 reiterates the requirement but does not close the schemas.

## 5. SQL readiness impact

Until G-1 through G-3 are normatively closed:

- Do not invent per-type association rules.
- Do not create speculative JSON CHECK constraints or trigger logic.
- Do not make task_id or execution_attempt_id globally NOT NULL merely because some observation types need them.
- Keep `recovery_observations.evidence_id` NOT NULL, with a foreign key to registered Evidence, as already required by M2.9.7 §3.3 and M2.10.13 §8.2.
- Preserve the confirmed same-task attempt binding rule wherever an attempt association is present.
- Keep the `execution.start_failed` native_host/launch restriction local to that event.
- Do not generate final WP02 migration SQL until the remaining normative matrices and schemas are supplied or formally adopted.

## 6. Recommended closure artifact

The next authoritative design amendment should add three versioned registries to the upstream contract set:

1. EvidenceTypeAssociationCatalog v1;
2. RecoveryObservationAssociationCatalog v1;
3. RecoveryObservationSchemaRegistry v1 (15 strict schemas).

The amendment should identify its owner document and explicitly supersede any illustrative EvidenceType examples that conflict with the canonical allowlist. WP02 should then import those registries without redefining their semantics.
