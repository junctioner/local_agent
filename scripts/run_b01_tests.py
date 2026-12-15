#!/usr/bin/env python3
"""Run the complete CLEA v1 B-01 SQLite verification suite.

This is a test orchestrator only. Every test module uses isolated fixtures;
this runner does not open, initialize, migrate, or modify a user database.
"""
from __future__ import annotations

import argparse
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"

# Keep this list explicit: adding or removing a B-01 suite must be deliberate
# and reviewable. The order follows the B-01 verification layers.
TEST_MODULES = (
    "test_schema_fingerprint.py",
    "test_migration_manifest.py",
    "test_event_hash.py",
    "test_wp01_identifiers_value_objects.py",
    "test_secure_request_id_generation.py",
    "test_migration_atomicity.py",
    "test_connection_pragmas.py",
    "test_sqlite_connection_factory.py",
    "test_sqlite_fresh_init_runner.py",
    "test_sqlite_migration_runner.py",
    "test_database_lifecycle.py",
    "test_database_lifecycle_integration.py",
    "test_sqlite_backup_service.py",
    "test_online_backup_restore.py",
    "test_trigger_inventory.py",
    "test_trigger_behavior.py",
    "test_task_lifecycle_triggers.py",
    "test_attempt_lifecycle_triggers.py",
    "test_authorization_confirmation_triggers.py",
    "test_artifact_delivery_recovery_idempotency_triggers.py",
    "test_result_immutability_triggers.py",
    "test_aggregate_checkpoint_triggers.py",
    "test_task_attempt_terminal_interactions.py",
)


def build_suite() -> unittest.TestSuite:
    missing = [name for name in TEST_MODULES if not (TESTS / name).is_file()]
    if missing:
        raise FileNotFoundError(
            "Required B-01 test module(s) missing: " + ", ".join(missing)
        )

    # Test modules import project packages from the repository root.
    sys.path.insert(0, str(ROOT))
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for filename in TEST_MODULES:
        suite.addTests(
            loader.discover(
                start_dir=str(TESTS),
                pattern=filename,
                top_level_dir=str(TESTS),
            )
        )
    return suite


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run every registered CLEA v1 B-01 SQLite test suite."
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="list the registered test modules without executing them",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="use compact unittest output",
    )
    parser.add_argument(
        "--failfast",
        action="store_true",
        help="stop after the first failing test",
    )
    args = parser.parse_args()

    if args.list:
        print("CLEA v1 B-01 test modules:")
        for index, filename in enumerate(TEST_MODULES, start=1):
            status = "OK" if (TESTS / filename).is_file() else "MISSING"
            print(f"{index:02d}. [{status}] {filename}")
        return 0 if all((TESTS / name).is_file() for name in TEST_MODULES) else 2

    print(f"Repository: {ROOT}")
    print(f"Registered B-01 modules: {len(TEST_MODULES)}")
    print("Scope: isolated tests only; no production/user database is accessed.")
    try:
        suite = build_suite()
    except Exception as exc:
        print(f"Unable to build B-01 test suite: {exc}", file=sys.stderr)
        return 2

    verbosity = 1 if args.quiet else 2
    result = unittest.TextTestRunner(
        verbosity=verbosity,
        failfast=args.failfast,
    ).run(suite)

    print("\nB-01 test summary")
    print(f"  modules: {len(TEST_MODULES)}")
    print(f"  tests:   {result.testsRun}")
    print(f"  failures:{len(result.failures)}")
    print(f"  errors:  {len(result.errors)}")
    print(f"  skipped: {len(result.skipped)}")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
