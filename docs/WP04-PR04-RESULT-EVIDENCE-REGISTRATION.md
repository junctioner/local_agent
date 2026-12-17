# WP04-PR04 — Result and Evidence Registration

## Scope

This increment adds the application service that registers immutable result and
evidence metadata in the new SQLite schema. It does not import legacy results,
authorize tasks, issue credentials, or execute commands.

## Result registration

`ResultEvidenceRegistrationService.register_result`:

1. Validates the closed result source type and required task reference.
2. Canonicalizes the JSON object with RFC 8785 and computes SHA-256 in the Host.
3. Rejects a missing task or an execution attempt that is missing or belongs to
   another task.
4. Inserts an immutable `results` row with `execution_verified=0`.
5. Appends `result.received@2` and `result.normalized@2` in one
   `result_ingestion` audit transaction.
6. Applies the result projection events in the same write Unit of Work.
7. Commits once. Any failure rolls back the base row, audit transaction, and
   projection together.

The `normalized` event means the payload has been canonicalized and recorded.
It does not mean execution was verified.

## Evidence registration

`register_evidence` hashes the supplied bytes with SHA-256 and stores only
metadata, digest, and an optional storage reference. It never stores raw
evidence bytes in the database.

It validates optional task, attempt, and result relationships. Evidence from
Firefox extension, user interaction, imported, mock, or ChatGPT DOM sources is
explicitly marked `evidence.source_untrusted@1`; it cannot be promoted by the
digest-verification operation.

## Digest verification

`verify_evidence_digest` requires the caller to supply the bytes again. The
Host recomputes SHA-256 and compares three values:

- caller's expected digest;
- digest of the supplied bytes;
- immutable digest recorded at registration.

A mismatch is recorded as rejected. A match can move trusted-source evidence
to the digest-verified projection state. This is integrity of bytes only, not
proof that a command ran or that an observation came from an executor.

## Security boundaries

- Host generates result, evidence, event, and transaction identifiers.
- Result payload and evidence metadata are immutable.
- `execution_verified` is always false on registration.
- Digest verification never changes `execution_verified`.
- Untrusted evidence sources remain untrusted.
- No legacy `TaskStore` data is imported or upgraded.
- No Native Host execution route is enabled.

## Windows acceptance

Run the focused suite first:

```powershell
py -3.12 -m unittest tests.test_wp04_result_evidence_registration_service -v
```

Then run the complete Python suite:

```powershell
py -3.12 -m unittest discover -s tests -p "test_*.py" -v *> .\\artifacts\\unittest-wp04-pr04.log
Get-Content .\\artifacts\\unittest-wp04-pr04.log -Tail 30
```

Acceptance remains pending until the local Windows results and GitHub Actions
Windows job both pass.


## Native Host runtime integration

The current `NativeHostTaskIntakeRuntime` now composes the result/evidence
registration service over the same current-schema SQLite Unit of Work factory.
It exposes internal Host methods for:

- Host-originated result registration (source is fixed to `host_internal`).
- Evidence registration from bytes received by the Host (source is fixed to
  `native_host`; the Host computes the digest).
- Evidence byte-digest verification (the caller must provide the bytes again).

These are runtime integration methods, not newly negotiated Native Messaging
capabilities. No new wire message type is exposed to the Firefox extension in
this change. Existing task submit/query and legacy result-read behavior remain
unchanged. Every returned result explicitly keeps `execution_verified=false`
and `execution_enabled=false`; digest verification proves byte integrity only.
