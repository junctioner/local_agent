# CLEA v1 B-01 unified test entry

Run the complete B-01 isolated SQLite verification suite from the repository root:

```powershell
py -3.12 scripts/run_b01_tests.py
```

Equivalent command when Python is already selected:

```powershell
python scripts/run_b01_tests.py
```

List the registered suites without running them:

```powershell
py -3.12 scripts/run_b01_tests.py --list
```

Compact output / stop at first failure:

```powershell
py -3.12 scripts/run_b01_tests.py --quiet
py -3.12 scripts/run_b01_tests.py --failfast
```

## Scope

The runner executes the 22 explicitly registered B-01 test modules (currently 284 tests), in dependency/verification order:

1. Schema fingerprint
2. Migration Manifest validation
3. Event payload and hash profile
4. ID generator and value-object regression
5. Migration atomicity harness
6. Connection PRAGMA test harness
7. Production SQLite ConnectionFactory
8. Production Fresh Init Runner
9. Production MigrationRunner
10. Database lifecycle bootstrapper
11. End-to-end Fresh Init → Migration → Backup → Restore lifecycle
12. Production online backup service
13. Online backup/restore regression
14. Trigger inventory
15. Foundational trigger behavior
16. Task lifecycle
17. Attempt and capability lifecycle
18. Authorization and confirmation
19. Artifact, delivery, recovery, and idempotency
20. Result immutability
21. Aggregate checkpoints
22. Task/Attempt terminal interactions

The registry is deliberately explicit. When a B-01 test module is added or removed, update `TEST_MODULES` in `scripts/run_b01_tests.py` and this document in the same change.

## Dependencies

The B-01 suites use Python's standard library and the pinned canonical JSON dependency declared in `requirements-canonicalization.txt`.

Install the pinned dependency when needed:

```powershell
py -3.12 -m pip install --require-hashes --only-binary=:all: -r requirements-canonicalization.txt
```

## Safety boundary

This is a test orchestrator, not a production database tool. Current B-01 tests use in-memory or per-test temporary databases. They do not implement the production ConnectionFactory, MigrationRunner, or Fresh Init Runner, and must not be interpreted as validating those production components.


CI invokes this same unified entry on Ubuntu and Windows; a passing workflow is the execution evidence for the exact commit shown by GitHub Actions.
