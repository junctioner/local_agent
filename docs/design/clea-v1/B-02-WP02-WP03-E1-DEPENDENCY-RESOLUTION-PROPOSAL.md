# WP02 / WP03 E1 Dependency Resolution Proposal

- Status: `ADOPTED / WP02_E1_FRESH_PROFILE_ONLY / NO_STAGE_GATE_BYPASS`
- Date: 2026-12-15
- Scope: resolve the dependency cycle between WP02 legacy semantic import and the WP03 EventStore implementation gate.

## 1. The cycle

Two current requirements cannot both be satisfied if WP02 E1 is interpreted as requiring a fully runnable legacy profile:

1. WP02 legacy semantic import must append `task.received` events and `RECEIVED` task-state Projections through the WP03 EventStore/TransactionCoordinator in the v5 migration UoW.
2. The WP03 implementation stage gate says WP03 code implementation cannot start until WP00 E1, WP01 E1 and WP02 E1 pass.

The exact legacy schema-only v1→v6 path passes, but the semantic event/Projection path cannot be implemented before WP03. This is a sequencing dependency, not an unresolved SQL DDL issue.

## 2. Recommended phase split

Define two explicit acceptance scopes without weakening either safety contract:

### WP02 E1 — Fresh-profile migration readiness

WP02 E1 covers:
- exact WP02 fresh-profile Manifest v2 and source fingerprint selection;
- v1→v6 Fresh Init in one UoW;
- file-backed upgrade MigrationRunner, one version per transaction;
- exact SQLite 3.37.0 + JSON1 / CPython 3.10.12 validation;
- 22-table/29-trigger final inventory, schema fingerprint and Genesis/hash vectors;
- FK/integrity/quick checks;
- whole Fresh Init rollback at every version and upgrade rollback at every v2–v6 version;
- protected B-01 baseline remains unchanged and `execution_enabled=false`.

Evidence already available:
- [Exact run 49465432126](https://github.com/junctioner/local_agent/actions/runs/49465432126): 301 B-01 tests and 99 WP02 tests passed.
- The legacy schema-only v1→v6 path also passes, but it is not a runnable source profile.

Under this split, WP02 E1 does **not** claim legacy semantic migration readiness. The legacy profile remains absent from the runnable Manifest.

### WP03 E1 — EventStore/Reducer minimum implementation

After WP00 E1, WP01 E1 and WP02 E1 pass, WP03 implements the EventStore/TransactionCoordinator/Reducer contracts, including canonical hash-chain append, transaction grouping, and task-state Projection rules.

### WP02 legacy semantic integration — post-WP03

After WP03 EventStore/Reducer is available:
- close LEG-01 strict payload schema conflict;
- freeze LEG-03 actor_id, LEG-05 occurrence-time cardinality, and LEG-07 Projection timestamp source;
- implement v5 legacy task.received batch and RECEIVED Projection through the active EventStore UoW;
- implement source/target digest, row-count and primary-key reconciliation;
- add the legacy profile to Manifest v2 only after exact-runtime file-backed semantic import tests pass.

## 3. Explicit safeguards

- Do not add the legacy source profile to the runnable Manifest yet.
- Do not use SQL-only Audit Event INSERTs or bypass EventStore.
- Do not fabricate historical authorization, execution, result or side-effect events.
- Do not add undeclared `task.received@1` payload fields. LEG-01 requires a versioned schema amendment or an explicit authoritative correction.
- Do not change the WP03 stage gate or begin WP03 code implementation early.
- Do not change B-01 migration code, database fingerprints, or `execution_enabled=false`.

## 4. Alternative if legacy support is mandatory before WP03

If the first deliverable must already migrate legacy TaskStore v0 databases, then this phase split is not acceptable. The project must explicitly revise the WP03 stage gate to authorize only the minimum EventStore/Reducer implementation needed by WP02 v5 legacy import. That would be a deliberate gate change, not an implicit exception.

## 5. Recommendation

Adopt the phase split: declare WP02 E1 as fresh-profile migration readiness, keep legacy migration visibly unsupported until WP03 E1, then complete legacy semantic integration. This is the only path that preserves the current stage gate, avoids speculative SQL/event payloads, and allows the already verified fresh migration work to become a completed phase.


## 6. Adoption and current disposition (2026-12-15)

The phase split is adopted as the WP02/WP03 sequencing baseline. WP02 E1 is evaluated against the fresh/empty source profile only. The legacy TaskStore v0 profile remains explicitly unsupported in the runnable Manifest until after WP03 EventStore/Reducer implementation and exact-runtime semantic import verification.

The former LEG-01/03/05/07 design ambiguities are no longer open: M2.9.6 §3.2.2 and M2.10.8 §12.1 define `task.received@2`, the conditional `legacy_created_at_utc`, Host actor/source, batch occurrence time, and deterministic Projection timestamp. This closes contract design, not implementation.

The WP02 v2 digest/row/PK reconciliation helper is now implemented and wired into the Runner's legacy v2 path, but its exact SQLite 3.37.0 suite is still pending. This is pre-EventStore data reconciliation only; it does not create Audit Events or Projections and does not make the legacy profile runnable.

### Current phase boundaries

1. **WP02 E1 fresh-profile acceptance:** complete the exact-runtime gate for the fresh Manifest, Fresh Init, upgrade Runner, six-version rollback, schema/Genesis fingerprints and safety invariants.
2. **WP03 E1:** only after WP00 E1, WP01 E1 and WP02 E1 pass, implement EventStore/TransactionCoordinator/Reducer.
3. **Post-WP03 legacy integration:** wire `task.received@2` and `RECEIVED` Projection into the active v5 migration UoW; verify reconciliation and transaction/hash integrity; only then publish the legacy profile.

No WP03 stage-gate exception is granted. B-01 remains protected and `execution_enabled=false`.


## 7. Upstream gate status after WP02 E1 acceptance (2026-12-15)

- **WP00 E1: PASS / CLOSED.** The controlling record is `docs/WP00-E1-FINAL-ENGINEERING-ACCEPTANCE.md` (2026-12-11). It records Windows 10 Enterprise 22H2 x64, Python 3.12.7 local verification, 49 Python tests, JavaScript/extension checks, Firefox 162 smoke, and required cross-platform CI. The superseded Windows 11 historical record is not the current target.
- **WP01 E1: NOT PASSED.** `docs/WP01-PR01-REMAINING-TECHNICAL-CLOSURE-QUEUE.md` remains DESIGN CLOSURE IN PROGRESS / NO IMPLEMENTATION AUTHORIZATION. C-01/C-02/C-03 candidate designs exist on the WP01 branch, but cross-document adoption and remaining C05/F04/F06/F10–F20 technical closures are not complete.
- **WP02 E1: PASS — fresh/empty profile only.** See `B-02-WP02-E1-FRESH-PROFILE-EXIT-REVIEW.md` and exact run [49467229590](https://github.com/junctioner/local_agent/actions/runs/49467229590).
- **WP03: BLOCKED.** WP00 and WP02 are passed, but WP01 E1 remains open. Do not start WP03 code until WP01 E1 passes.

The user's project direction is to finish the technical design without unnecessary multi-person approval ceremony. That changes the design-work approach, not the evidence boundary: do not claim WP01 E1 passed while its technical closure queue remains open, and do not begin WP03 implementation before its prerequisite gate is satisfied.
