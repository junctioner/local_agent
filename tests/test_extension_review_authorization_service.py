"""Integration tests for Host-persisted extension review approvals."""
from __future__ import annotations

import hashlib
from contextlib import closing
import sqlite3
import tempfile
import unittest
from pathlib import Path

from host.clea_host.native_host_task_intake import NativeHostTaskIntakeRuntime
from host.clea_host.application.extension_review_authorization_service import (
    ExtensionReviewAuthorizationError,
)


class ExtensionReviewAuthorizationServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "clea.sqlite3"
        self.runtime = NativeHostTaskIntakeRuntime(self.database)
        self.script = "Get-Host | Select-Object Name, Version\n"
        self.task = {
            "protocol": "CLEA",
            "version": "1.0",
            "task_id": "clea-review-task-001",
            "task_type": "command",
            "title": "Inspect PowerShell host",
            "executor": "powershell",
            "action": "run_script",
            "parameters": {"script": self.script},
            "confirmation": "required",
            "result_mode": "draft",
            "metadata": {"source_kind": "powershell_code_block"},
        }
        self.receipt = self.runtime.submit(self.task)
        self.assertTrue(self.receipt["accepted"])
        self.script_sha256 = hashlib.sha256(self.script.encode("utf-8")).hexdigest()

    def approve(self, **overrides):
        args = {
            "task_id": self.task["task_id"],
            "request_revision": 1,
            "task_digest": self.receipt["task_digest"],
            "script_sha256": self.script_sha256,
            "reviewer_id": "extension-user-asserted",
            "reviewed_at_utc": "2026-12-21T12:00:00.000Z",
        }
        args.update(overrides)
        return self.runtime.record_extension_review_approval(**args)

    def query(self, sql, params=()):
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            return db.execute(sql, params).fetchall()

    def test_records_host_revalidated_approval_without_enabling_execution(self):
        result = self.approve()
        self.assertTrue(result["recorded"])
        self.assertEqual(result["task_id"], self.task["task_id"])
        self.assertEqual(result["request_revision"], 1)
        self.assertEqual(result["task_digest"], self.receipt["task_digest"])
        self.assertEqual(result["script_sha256"], self.script_sha256)
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["execution_started"])
        event = self.query(
            """SELECT event_type, actor_type, actor_id, source, task_id,
                      request_revision, authorization_request_id, payload_json
               FROM audit_events
               WHERE event_type='authorization.extension_review_recorded'"""
        )
        self.assertEqual(len(event), 1)
        self.assertEqual(event[0]["actor_type"], "extension")
        self.assertEqual(event[0]["source"], "firefox_extension")
        self.assertEqual(event[0]["task_id"], self.task["task_id"])
        self.assertEqual(event[0]["request_revision"], 1)
        self.assertIsNone(event[0]["authorization_request_id"])
        payload = __import__("json").loads(event[0]["payload_json"])
        self.assertEqual(payload["authorization_record_id"], result["authorization_record_id"])
        self.assertEqual(self.query("SELECT * FROM capability_tokens"), [])
        self.assertEqual(self.query("SELECT * FROM execution_attempts"), [])
        # An extension review receipt is not a formal authorization. It must
        # never create either the authoritative request or its state projection.
        self.assertEqual(self.query("SELECT * FROM authorization_requests"), [])
        self.assertEqual(self.query("SELECT * FROM authorization_state_projection"), [])
        transaction = self.query(
            """SELECT purpose, expected_event_count FROM audit_transactions
               WHERE purpose='authorization_extension_review'"""
        )
        self.assertEqual(len(transaction), 1)
        self.assertEqual(transaction[0]["expected_event_count"], 1)
        # The task-intake transaction is expected to exist independently.
        # No formal authorization transaction may be created by this review.
        self.assertEqual(self.query(
            """SELECT * FROM audit_transactions
               WHERE purpose IN ('authorization_confirmation',
                                 'authorization_confirmed',
                                 'capability_token_issue')"""
        ), [])

    def test_duplicate_approval_retry_returns_the_original_host_receipt(self):
        first = self.approve()
        retried = self.approve(reviewed_at_utc="2026-12-21T12:01:00.000Z")
        self.assertEqual(retried["authorization_record_id"], first["authorization_record_id"])
        self.assertEqual(retried["reviewed_at_utc"], first["reviewed_at_utc"])
        self.assertEqual(len(self.query(
            "SELECT * FROM audit_events WHERE event_type='authorization.extension_review_recorded'"
        )), 1)

    def test_duplicate_approval_from_a_different_reviewer_is_rejected(self):
        self.approve()
        with self.assertRaises(ExtensionReviewAuthorizationError) as raised:
            self.approve(reviewer_id="another-reviewer")
        self.assertEqual(raised.exception.code, "REVIEW_ALREADY_RECORDED")

    def test_rejects_stale_revision(self):
        with self.assertRaises(ExtensionReviewAuthorizationError) as raised:
            self.approve(request_revision=2)
        self.assertEqual(raised.exception.code, "TASK_REVISION_STALE")
        self.assertEqual(self.query(
            "SELECT * FROM audit_events WHERE event_type='authorization.extension_review_recorded'"
        ), [])

    def test_rejects_task_digest_mismatch(self):
        with self.assertRaises(ExtensionReviewAuthorizationError) as raised:
            self.approve(task_digest="0" * 64)
        self.assertEqual(raised.exception.code, "TASK_DIGEST_MISMATCH")

    def test_rejects_script_digest_mismatch(self):
        with self.assertRaises(ExtensionReviewAuthorizationError) as raised:
            self.approve(script_sha256="0" * 64)
        self.assertEqual(raised.exception.code, "SCRIPT_DIGEST_MISMATCH")

    def test_rejects_non_code_block_attachment_source(self):
        attachment = dict(self.task)
        attachment["task_id"] = "clea-review-attach-01"
        attachment["metadata"] = {"source_kind": "powershell_file_attachment"}
        receipt = self.runtime.submit(attachment)
        self.assertTrue(receipt["accepted"])
        with self.assertRaises(ExtensionReviewAuthorizationError) as raised:
            self.runtime.record_extension_review_approval(
                task_id=attachment["task_id"],
                request_revision=1,
                task_digest=receipt["task_digest"],
                script_sha256=self.script_sha256,
                reviewer_id="extension-user-asserted",
                reviewed_at_utc="2026-12-21T12:00:00.000Z",
            )
        self.assertEqual(raised.exception.code, "TASK_SOURCE_KIND_NOT_ALLOWED")

    def test_database_failure_rolls_back_audit_transaction(self):
        with closing(sqlite3.connect(self.database)) as db:
            db.execute(
                """CREATE TRIGGER reject_extension_review
                   BEFORE INSERT ON audit_events
                   WHEN NEW.event_type='authorization.extension_review_recorded'
                   BEGIN SELECT RAISE(ABORT, 'injected database failure'); END"""
            )
        with self.assertRaises(Exception):
            self.approve()
        self.assertEqual(self.query(
            "SELECT * FROM audit_events WHERE event_type='authorization.extension_review_recorded'"
        ), [])
        self.assertEqual(self.query(
            "SELECT * FROM audit_transactions WHERE purpose='authorization_extension_review'"
        ), [])
        self.assertEqual(self.query("SELECT * FROM capability_tokens"), [])
        self.assertEqual(self.query("SELECT * FROM execution_attempts"), [])


if __name__ == "__main__":
    unittest.main()
