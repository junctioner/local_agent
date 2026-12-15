"""Static inventory guard; not a trigger-behavior test."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
DDL = ROOT / "docs/design/clea-v1/database/v0001.sql"
BASELINE = ROOT / "docs/design/clea-v1/database/SQLITE-AUTHORITATIVE-BASELINE.md"
EXPECTED = (
    "trg_schema_migrations_no_update",
    "trg_schema_migrations_no_delete",
    "trg_schema_migrations_contiguous_insert",
    "trg_events_no_update",
    "trg_events_no_delete",
    "trg_events_sequence_and_chain",
    "trg_authorization_no_update",
    "trg_authorization_no_delete",
    "trg_confirmations_state_transition",
    "trg_confirmations_identity_immutable",
    "trg_confirmations_no_delete",
    "trg_results_no_update",
    "trg_results_no_delete",
    "trg_recovery_observations_no_update",
    "trg_recovery_observations_no_delete",
    "trg_installation_identity_immutable",
    "trg_installation_metadata_no_delete",
    "trg_metadata_insert_requires_genesis",
    "trg_events_no_second_genesis",
    "trg_events_checkpoint_precondition",
    "trg_events_update_checkpoints",
    "trg_installation_checkpoint_valid",
    "trg_task_checkpoint_valid",
    "trg_attempt_checkpoint_valid",
    "trg_recovery_checkpoint_valid",
    "trg_tasks_initial_state",
    "trg_attempts_initial_state",
    "trg_confirmations_initial_state",
    "trg_capabilities_initial_state",
    "trg_artifacts_initial_state",
    "trg_deliveries_initial_state",
    "trg_recovery_sessions_initial_state",
    "trg_idempotency_initial_state",
    "trg_tasks_identity_immutable",
    "trg_tasks_state_transition",
    "trg_tasks_terminal_invariants",
    "trg_attempts_identity_immutable",
    "trg_attempts_state_transition",
    "trg_attempts_start_requires_capability",
    "trg_attempts_confirmation_gate",
    "trg_attempts_timestamp_invariants",
    "trg_capabilities_identity_immutable",
    "trg_capabilities_state_transition",
    "trg_capability_consume_requires_starting",
    "trg_artifacts_identity_immutable",
    "trg_artifacts_state_transition",
    "trg_artifacts_lifecycle_timestamps",
    "trg_deliveries_identity_immutable",
    "trg_deliveries_attempt_count_monotonic",
    "trg_deliveries_state_transition",
    "trg_recovery_identity_immutable",
    "trg_recovery_state_transition",
    "trg_observations_only_during_recovery",
    "trg_observations_increment_count",
    "trg_recovery_observation_count_guard",
    "trg_idempotency_identity_immutable",
    "trg_idempotency_state_transition",
    "trg_confirmation_matches_authorization",
    "trg_confirmation_terminal_immutable",
    "trg_capability_issue_binding",
    "trg_attempt_start_capability_exact_binding",
    "trg_task_timestamp_invariants",
    "trg_delivery_sending_increments_attempt",
    "trg_delivery_terminal_receipt",
    "trg_idempotency_terminal_fields",
)

class TriggerInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ddl = DDL.read_text(encoding="utf-8")
        cls.baseline = BASELINE.read_text(encoding="utf-8")

    def test_expected_inventory_has_65_unique_names(self):
        self.assertEqual(len(EXPECTED), 65)
        self.assertEqual(len(set(EXPECTED)), 65)

    def test_ddl_defines_exact_expected_trigger_set(self):
        actual = re.findall(r"CREATE\s+TRIGGER\s+([A-Za-z_][A-Za-z0-9_]*)", self.ddl, re.I)
        self.assertEqual(len(actual), 65)
        self.assertEqual(len(set(actual)), 65)
        self.assertEqual(set(actual), set(EXPECTED))

    def test_authoritative_catalog_lists_exact_expected_set(self):
        section = self.baseline.split("### 6.2 触发器目录", 1)[1].split("## 7.", 1)[0]
        actual = re.findall(r"trg_[a-z0-9_]+", section)
        self.assertEqual(len(actual), 65)
        self.assertEqual(len(set(actual)), 65)
        self.assertEqual(set(actual), set(EXPECTED))

    def test_every_expected_trigger_has_a_complete_definition(self):
        for name in EXPECTED:
            with self.subTest(trigger=name):
                pattern = r"CREATE\s+TRIGGER\s+" + re.escape(name) + r"\b[\s\S]*?\bBEGIN\b[\s\S]*?\bEND\s*;"
                self.assertRegex(self.ddl, re.compile(pattern, re.I))


    def test_every_utc_timestamp_column_has_fixed_width_shape_check(self):
        table_blocks = re.findall(
            r"CREATE\\s+TABLE\\s+[A-Za-z_][A-Za-z0-9_]*\\s*\\([\\s\\S]*?\\)\\s*STRICT\\s*;",
            self.ddl,
            re.I,
        )
        timestamp_columns = 0
        for block in table_blocks:
            columns = re.findall(
                r"^\\s*([A-Za-z_][A-Za-z0-9_]*_at_utc)\\s+TEXT\\b",
                block,
                re.I | re.M,
            )
            for column in columns:
                timestamp_columns += 1
                with self.subTest(column=column):
                    self.assertRegex(
                        block,
                        re.compile(r"length\\(\\s*" + re.escape(column) + r"\\s*\\)\\s*=\\s*24", re.I),
                    )
                    self.assertIn("GLOB", block)
                    self.assertIn(column + " GLOB", block)
        self.assertEqual(timestamp_columns, 40)

if __name__ == "__main__":
    unittest.main()
