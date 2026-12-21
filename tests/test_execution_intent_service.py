"""Integration tests for Host-persisted explicit execution-intent requests."""
from __future__ import annotations

import hashlib
import json
from contextlib import closing
import sqlite3
import tempfile
import unittest
from pathlib import Path

from host.clea_host.native_host_task_intake import NativeHostTaskIntakeRuntime
from host.clea_host.application.execution_intent_service import ExecutionIntentError


class ExecutionIntentServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "clea.sqlite3"
        self.runtime = NativeHostTaskIntakeRuntime(self.database)
        self.script = "Get-Host | Select-Object Name, Version\n"
        self.task = {
            "protocol": "CLEA", "version": "1.0",
            "task_id": "clea-intent-task-001", "task_type": "command",
            "title": "Inspect PowerShell host", "executor": "powershell",
            "action": "run_script", "parameters": {"script": self.script},
            "confirmation": "required", "result_mode": "draft",
            "metadata": {"source_kind": "powershell_code_block"},
        }
        self.task_receipt = self.runtime.submit(self.task)
        self.script_sha256 = hashlib.sha256(self.script.encode("utf-8")).hexdigest()
        self.reviewer_id = "extension-user-asserted"
        self.review = self.runtime.record_extension_review_approval(
            task_id=self.task["task_id"], request_revision=1,
            task_digest=self.task_receipt["task_digest"],
            script_sha256=self.script_sha256, reviewer_id=self.reviewer_id,
            reviewed_at_utc="2026-12-21T12:00:00.000Z",
        )

    def request(self, **overrides):
        args = {
            "task_id": self.task["task_id"], "request_revision": 1,
            "task_digest": self.task_receipt["task_digest"],
            "script_sha256": self.script_sha256,
            "review_authorization_record_id": self.review["authorization_record_id"],
            "reviewer_id": self.reviewer_id,
            "requested_at_utc": "2026-12-21T12:01:00.000Z",
        }
        args.update(overrides)
        return self.runtime.request_execution_intent(**args)

    def query(self, sql, params=()):
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            return db.execute(sql, params).fetchall()

    def test_records_explicit_intent_but_does_not_authorize_or_start_execution(self):
        result = self.request()
        self.assertTrue(result["recorded"])
        self.assertEqual(result["task_id"], self.task["task_id"])
        self.assertEqual(result["request_revision"], 1)
        self.assertEqual(result["task_digest"], self.task_receipt["task_digest"])
        self.assertEqual(result["script_sha256"], self.script_sha256)
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["execution_started"])
        self.assertFalse(result["execution_enabled"])
        rows = self.query(
            """SELECT event_type, actor_type, actor_id, source, task_id,
                      request_revision, authorization_request_id, payload_json
               FROM audit_events WHERE event_type='authorization.execution_intent_recorded'"""
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["actor_type"], "extension")
        self.assertEqual(rows[0]["source"], "firefox_extension")
        self.assertEqual(rows[0]["task_id"], self.task["task_id"])
        self.assertEqual(rows[0]["request_revision"], 1)
        self.assertIsNone(rows[0]["authorization_request_id"])
        payload = json.loads(rows[0]["payload_json"])
        self.assertEqual(payload["execution_intent_id"], result["execution_intent_id"])
        self.assertFalse(payload["execution_authorized"])
        self.assertEqual(self.query("SELECT * FROM authorization_requests"), [])
        self.assertEqual(self.query("SELECT * FROM capability_tokens"), [])
        self.assertEqual(self.query("SELECT * FROM execution_attempts"), [])

    def test_duplicate_request_returns_original_host_receipt(self):
        first = self.request()
        second = self.request(requested_at_utc="2026-12-21T12:02:00.000Z")
        self.assertEqual(second["execution_intent_id"], first["execution_intent_id"])
        self.assertEqual(second["requested_at_utc"], first["requested_at_utc"])
        self.assertEqual(len(self.query(
            "SELECT * FROM audit_events WHERE event_type='authorization.execution_intent_recorded'"
        )), 1)

    def test_rejects_request_without_host_review_receipt(self):
        other_task = dict(self.task)
        other_task["task_id"] = "clea-intent-no-review-01"
        receipt = self.runtime.submit(other_task)
        with self.assertRaises(ExecutionIntentError) as raised:
            self.runtime.request_execution_intent(
                task_id=other_task["task_id"], request_revision=1,
                task_digest=receipt["task_digest"], script_sha256=self.script_sha256,
                review_authorization_record_id=self.review["authorization_record_id"],
                reviewer_id=self.reviewer_id,
                requested_at_utc="2026-12-21T12:01:00.000Z",
            )
        self.assertEqual(raised.exception.code, "HOST_REVIEW_RECEIPT_NOT_FOUND")

    def test_rejects_wrong_review_receipt(self):
        with self.assertRaises(ExecutionIntentError) as raised:
            self.request(review_authorization_record_id="wrong-review-record-id")
        self.assertEqual(raised.exception.code, "HOST_REVIEW_RECEIPT_MISMATCH")

    def test_rejects_stale_revision_and_digest_mismatch(self):
        with self.assertRaises(ExecutionIntentError) as stale:
            self.request(request_revision=2)
        self.assertEqual(stale.exception.code, "TASK_REVISION_STALE")
        with self.assertRaises(ExecutionIntentError) as mismatch:
            self.request(task_digest="0" * 64)
        self.assertEqual(mismatch.exception.code, "TASK_DIGEST_MISMATCH")
        self.assertEqual(self.query(
            "SELECT * FROM audit_events WHERE event_type='authorization.execution_intent_recorded'"
        ), [])

    def test_database_failure_rolls_back_intent_event(self):
        with closing(sqlite3.connect(self.database)) as db:
            db.execute(
                """CREATE TRIGGER reject_execution_intent
                   BEFORE INSERT ON audit_events
                   WHEN NEW.event_type='authorization.execution_intent_recorded'
                   BEGIN SELECT RAISE(ABORT, 'injected failure'); END"""
            )
        with self.assertRaises(Exception):
            self.request()
        self.assertEqual(self.query(
            "SELECT * FROM audit_events WHERE event_type='authorization.execution_intent_recorded'"
        ), [])
        self.assertEqual(self.query("SELECT * FROM capability_tokens"), [])
        self.assertEqual(self.query("SELECT * FROM execution_attempts"), [])


if __name__ == "__main__":
    unittest.main()
