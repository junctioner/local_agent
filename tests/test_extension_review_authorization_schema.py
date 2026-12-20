"""Contract tests for the extension-reported PowerShell review audit event."""
from __future__ import annotations

import unittest

from host.clea_host.contracts.catalog import build_default_event_schema_registry


class ExtensionReviewAuthorizationSchemaTests(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = build_default_event_schema_registry()
        self.payload = {
            "authorization_record_id": "authrec_0123456789abcdef",
            "review_decision": "approve",
            "reviewer_id": "extension-user-asserted",
            "reviewed_at_utc": "2026-12-21T12:00:00.000Z",
            "authorization_received_at_utc": "2026-12-21T12:00:01.000Z",
            "review_evidence_source": "firefox_extension",
            "interaction_verification": "unverified_extension_assertion",
            "source_kind": "powershell_code_block",
            "script_sha256": "a" * 64,
            "task_digest": "b" * 64,
            "execution_started": False,
            "execution_enabled": False,
        }

    def test_default_registry_loads_and_accepts_valid_extension_review(self) -> None:
        self.registry.validate_payload(
            "authorization.extension_review_recorded", 1, self.payload, for_write=True
        )

    def test_rejects_claim_that_host_verified_user_interaction(self) -> None:
        invalid = dict(self.payload)
        invalid["interaction_verification"] = "verified_user_gesture"
        with self.assertRaises(Exception):
            self.registry.validate_payload(
                "authorization.extension_review_recorded", 1, invalid, for_write=True
            )

    def test_rejects_execution_enabled_or_started(self) -> None:
        for field in ("execution_enabled", "execution_started"):
            invalid = dict(self.payload)
            invalid[field] = True
            with self.subTest(field=field), self.assertRaises(Exception):
                self.registry.validate_payload(
                    "authorization.extension_review_recorded", 1, invalid, for_write=True
                )

    def test_rejects_unknown_payload_fields(self) -> None:
        invalid = dict(self.payload, capability_token="must-not-exist")
        with self.assertRaises(Exception):
            self.registry.validate_payload(
                "authorization.extension_review_recorded", 1, invalid, for_write=True
            )


if __name__ == "__main__":
    unittest.main()
