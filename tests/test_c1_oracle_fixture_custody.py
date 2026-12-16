from __future__ import annotations

import hashlib
import os
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.migrations.c1_independent_oracle import inspect_ordinal3_database
from test_c1_three_stage_independent_oracle_acceptance import (
    ThreeStageIndependentOracleAcceptanceTests,
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@unittest.skipUnless(
    sqlite3.sqlite_version_info == (3, 37, 0),
    "C1 fixture custody acceptance requires exact SQLite 3.37.0",
)
class C1OracleFixtureCustodyTests(unittest.TestCase):
    def _candidate(self, directory: str):
        source, _ordinal3, expected = (
            ThreeStageIndependentOracleAcceptanceTests()._replay_and_expected(directory)
        )
        candidate = Path(directory) / "ordinal3-post-custody-candidate.sqlite"
        shutil.copyfile(source, candidate)
        return candidate, expected

    def test_read_only_oracle_preserves_frozen_candidate_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            candidate, expected = self._candidate(directory)
            original_hash = sha256_file(candidate)
            original_size = candidate.stat().st_size
            os.chmod(candidate, 0o444)

            try:
                evidence = inspect_ordinal3_database(candidate, expected)
            finally:
                os.chmod(candidate, 0o600)

            self.assertTrue(evidence["read_only"])
            self.assertTrue(evidence["transaction_snapshot"])
            self.assertEqual(original_hash, evidence["database_file_sha256_before"])
            self.assertEqual(original_hash, evidence["database_file_sha256_after"])
            self.assertEqual(original_hash, sha256_file(candidate))
            self.assertEqual(original_size, candidate.stat().st_size)

    def test_schema_object_injection_is_rejected_on_mutation_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            candidate, expected = self._candidate(directory)
            frozen_hash = sha256_file(candidate)
            mutated = Path(directory) / "mutated-extra-schema.sqlite"
            shutil.copyfile(candidate, mutated)

            connection = sqlite3.connect(mutated)
            try:
                connection.execute("CREATE TABLE unauthorized_fixture_mutation (id INTEGER)")
                connection.commit()
            finally:
                connection.close()

            with self.assertRaises((RuntimeError, ValueError)):
                inspect_ordinal3_database(mutated, expected)

            self.assertEqual(frozen_hash, sha256_file(candidate))

    def test_physical_ledger_identity_mutation_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            candidate, expected = self._candidate(directory)
            frozen_hash = sha256_file(candidate)
            mutated = Path(directory) / "mutated-ledger.sqlite"
            shutil.copyfile(candidate, mutated)

            connection = sqlite3.connect(mutated)
            try:
                # The production ledger is append-only. Remove only its guard
                # from this disposable attack copy so the Oracle, rather than
                # the trigger, is what rejects the altered physical identity.
                connection.execute("DROP TRIGGER c1_migration_ledger_no_update")
                connection.execute(
                    "UPDATE c1_migration_ledger SET artifact_id=? WHERE ordinal=3",
                    ("unauthorized-artifact-identity",),
                )
                connection.commit()
            finally:
                connection.close()

            with self.assertRaises((RuntimeError, ValueError)):
                inspect_ordinal3_database(mutated, expected)

            self.assertEqual(frozen_hash, sha256_file(candidate))

    def test_user_version_mutation_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            candidate, expected = self._candidate(directory)
            frozen_hash = sha256_file(candidate)
            mutated = Path(directory) / "mutated-user-version.sqlite"
            shutil.copyfile(candidate, mutated)

            connection = sqlite3.connect(mutated)
            try:
                connection.execute("PRAGMA user_version=2")
                connection.commit()
            finally:
                connection.close()

            with self.assertRaises((RuntimeError, ValueError)):
                inspect_ordinal3_database(mutated, expected)

            self.assertEqual(frozen_hash, sha256_file(candidate))


    def test_application_id_mutation_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            candidate, expected = self._candidate(directory)
            frozen_hash = sha256_file(candidate)
            mutated = Path(directory) / "mutated-application-id.sqlite"
            shutil.copyfile(candidate, mutated)
            connection = sqlite3.connect(mutated)
            try:
                connection.execute("PRAGMA application_id=1129270850")
                connection.commit()
            finally:
                connection.close()
            with self.assertRaisesRegex(RuntimeError, "application_id mismatch"):
                inspect_ordinal3_database(mutated, expected)
            self.assertEqual(frozen_hash, sha256_file(candidate))

    def test_unexpected_view_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            candidate, expected = self._candidate(directory)
            frozen_hash = sha256_file(candidate)
            mutated = Path(directory) / "mutated-extra-view.sqlite"
            shutil.copyfile(candidate, mutated)
            connection = sqlite3.connect(mutated)
            try:
                connection.execute("CREATE VIEW unauthorized_fixture_view AS SELECT 1 AS value")
                connection.commit()
            finally:
                connection.close()
            with self.assertRaisesRegex(RuntimeError, "application table inventory mismatch|views are not admitted"):
                inspect_ordinal3_database(mutated, expected)
            self.assertEqual(frozen_hash, sha256_file(candidate))

    def test_unexpected_explicit_index_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            candidate, expected = self._candidate(directory)
            frozen_hash = sha256_file(candidate)
            mutated = Path(directory) / "mutated-extra-index.sqlite"
            shutil.copyfile(candidate, mutated)
            connection = sqlite3.connect(mutated)
            try:
                connection.execute(
                    "CREATE INDEX unauthorized_fixture_index ON process_creation_observations(task_id)"
                )
                connection.commit()
            finally:
                connection.close()
            with self.assertRaisesRegex(RuntimeError, "explicit index inventory mismatch"):
                inspect_ordinal3_database(mutated, expected)
            self.assertEqual(frozen_hash, sha256_file(candidate))

    def test_unexpected_trigger_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            candidate, expected = self._candidate(directory)
            frozen_hash = sha256_file(candidate)
            mutated = Path(directory) / "mutated-extra-trigger.sqlite"
            shutil.copyfile(candidate, mutated)
            connection = sqlite3.connect(mutated)
            try:
                connection.execute(
                    "CREATE TRIGGER unauthorized_fixture_trigger "
                    "AFTER INSERT ON process_creation_observations BEGIN SELECT 1; END"
                )
                connection.commit()
            finally:
                connection.close()
            with self.assertRaisesRegex(RuntimeError, "trigger inventory mismatch"):
                inspect_ordinal3_database(mutated, expected)
            self.assertEqual(frozen_hash, sha256_file(candidate))


    def test_process_creation_sequence_state_mutation_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            candidate, expected = self._candidate(directory)
            frozen_hash = sha256_file(candidate)
            mutated = Path(directory) / "mutated-sequence-state.sqlite"
            shutil.copyfile(candidate, mutated)
            connection = sqlite3.connect(mutated)
            try:
                connection.execute(
                    "UPDATE process_creation_observation_state SET last_sequence=1 WHERE singleton=1"
                )
                connection.commit()
            finally:
                connection.close()
            with self.assertRaisesRegex(RuntimeError, "sequence state must be exactly singleton"):
                inspect_ordinal3_database(mutated, expected)
            self.assertEqual(frozen_hash, sha256_file(candidate))


if __name__ == "__main__":
    unittest.main()
