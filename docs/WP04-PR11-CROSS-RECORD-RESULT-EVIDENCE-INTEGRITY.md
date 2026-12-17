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
