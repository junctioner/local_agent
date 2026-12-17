# WP04-PR11 — Cross-record Result / Evidence Integrity

## Scope

When querying Evidence linked to a Result, validate the linked Result itself against its immutable payload digest, authoritative Result lifecycle events, task/attempt scope, and projection cursor.

## Behavior

- Evidence queries still validate Evidence metadata and lifecycle first.
- A non-null evidence.result_id must resolve to a valid Result record.
- The linked Result payload is re-canonicalized and rehashed.
- Its registration/terminal audit lifecycle and available projection cursor are checked using the same rules as get_result.
- Missing, corrupt, cross-task, or cross-attempt linked Results fail closed.
- This validates both linked records independently. The current evidence.registered event schema does not carry result_id, so the historical fact of the evidence-to-result association remains represented by the immutable Evidence row and is not independently attested by that event. No unsupported claim of audit-backed link proof is made.

No writes, schema migration, projection repair, execution capability, or C1 work is introduced.

## Result source / mock metadata invariants

Both direct Result queries and Evidence queries that traverse to a linked Result
validate the closed Result source type and its source-dependent metadata:
- `mock_only` must be true exactly for `source_type=mock`.
- Mock Results cannot reference an execution attempt.
- Executor-observation Results must reference an execution attempt.
- `execution_verified` remains false.

These checks prevent a tampered mock flag from changing the trust classification
of a Result while leaving its payload digest and audit events unchanged. The
query remains read-only and fails closed.


## WP04-PR12 — Evidence-to-Result association attestation

- Introduce writable `evidence.registered@2`; its required `result_id` is either a Result identifier or explicit `null`.
- Preserve `evidence.registered@1` as historical read-only. Its absence of a link field is not treated as proof of a null association.
- New Evidence registration writes the exact immutable `result_id` into the same atomic registration audit event.
- Projection reduction and read-only Evidence queries compare the event association with the immutable Evidence row.
- A missing or mismatched association field fails closed; no historical event is rewritten and no schema migration is introduced.
