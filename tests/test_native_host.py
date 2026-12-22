import io
import json
import sqlite3
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from host.clea_native_host import (
    MAX_FRAME_BYTES,
    ProtocolError,
    Session,
    handle_message,
    read_frame,
    serve,
    write_frame,
    TaskStore,
    validate_task,
)


def envelope(message_type, request_id, payload, **extra):
    result = {
        "protocol": "CLEA-NM",
        "version": 1,
        "message_type": message_type,
        "request_id": request_id,
        "payload": payload,
    }
    result.update(extra)
    return result


def frame(message):
    raw = json.dumps(message, separators=(",", ":")).encode("utf-8")
    return struct.pack("<I", len(raw)) + raw


class NativeHostProtocolTests(unittest.TestCase):
    def hello(self, request_id="hello-1"):
        return envelope("hello", request_id, {
            "supported_versions": [1],
            "extension_build": "test",
            "requested_capabilities": ["health_check"],
        })

    def test_valid_hello_negotiates_health_check_only(self):
        session = Session()
        response = handle_message(self.hello(), session)
        self.assertEqual(response["message_type"], "hello_ack")
        self.assertEqual(response["payload"]["capabilities"], ["health_check"])
        self.assertFalse(response["payload"]["execution_enabled"])
        self.assertTrue(session.ready)

    def test_ping_requires_handshake(self):
        response = handle_message(
            envelope("ping", "ping-1", {}), Session()
        )
        self.assertEqual(response["message_type"], "host_error")
        self.assertEqual(response["payload"]["code"], "HANDSHAKE_REQUIRED")

    def test_ping_after_handshake_returns_pong(self):
        session = Session()
        handle_message(self.hello(), session)
        response = handle_message(envelope("ping", "ping-2", {}), session)
        self.assertEqual(response["message_type"], "pong")
        self.assertFalse(response["payload"]["execution_enabled"])

    def test_unsupported_version_fails_closed(self):
        with self.assertRaises(ProtocolError) as caught:
            from host.clea_native_host import _validate_envelope
            _validate_envelope(envelope("hello", "x", {}, version=99))
        self.assertEqual(caught.exception.code, "UNSUPPORTED_VERSION")

    def test_unknown_message_type_is_rejected(self):
        response = handle_message(envelope("run_task", "task-1", {}), Session())
        self.assertEqual(response["payload"]["code"], "MESSAGE_TYPE_NOT_ALLOWED")

    def test_unknown_envelope_field_is_rejected(self):
        with self.assertRaises(ProtocolError):
            from host.clea_native_host import _validate_envelope
            _validate_envelope(envelope("hello", "x", {}, extra="no"))

    def test_duplicate_request_id_is_rejected(self):
        session = Session()
        handle_message(self.hello(), session)
        response = handle_message(self.hello("hello-1"), session)
        self.assertEqual(response["payload"]["code"], "REQUEST_ID_INVALID")

    def test_frame_round_trip_and_little_endian_length(self):
        source = io.BytesIO()
        message = self.hello()
        write_frame(source, message)
        data = source.getvalue()
        self.assertEqual(struct.unpack("<I", data[:4])[0], len(data) - 4)
        self.assertEqual(read_frame(io.BytesIO(data)), message)

    def test_clean_eof_between_frames(self):
        self.assertIsNone(read_frame(io.BytesIO(b"")))

    def test_partial_header_is_rejected(self):
        with self.assertRaises(ProtocolError):
            read_frame(io.BytesIO(b"\x01\x00"))

    def test_oversized_frame_is_rejected_before_reading_body(self):
        data = struct.pack("<I", MAX_FRAME_BYTES + 1)
        with self.assertRaises(ProtocolError) as caught:
            read_frame(io.BytesIO(data))
        self.assertEqual(caught.exception.code, "MESSAGE_TOO_LARGE")

    def test_truncated_payload_is_not_treated_as_clean_eof(self):
        data = struct.pack("<I", 12) + b'{"x":'
        with self.assertRaises(ProtocolError) as caught:
            read_frame(io.BytesIO(data))
        self.assertEqual(caught.exception.code, "INVALID_FRAME")

    def test_invalid_utf8_or_json_is_rejected(self):
        raw = b"\xff"
        data = struct.pack("<I", len(raw)) + raw
        with self.assertRaises(ProtocolError):
            read_frame(io.BytesIO(data))

    def test_serve_handles_hello_then_ping(self):
        incoming = frame(self.hello()) + frame(envelope("ping", "ping-2", {}))
        stdout = io.BytesIO()
        stderr = io.StringIO()
        result = serve(io.BytesIO(incoming), stdout, stderr)
        self.assertEqual(result, 0)
        output = io.BytesIO(stdout.getvalue())
        first = read_frame(output)
        second = read_frame(output)
        self.assertEqual(first["message_type"], "hello_ack")
        self.assertEqual(second["message_type"], "pong")
        self.assertEqual(stderr.getvalue(), "")

    def test_idle_short_lived_host_does_not_spawn_an_unused_powershell_process(self):
        with patch(
            "host.clea_host.application.powershell_session_manager.PowerShellSessionManager"
        ) as factory:
            result = serve(io.BytesIO(), io.BytesIO(), io.StringIO())

        self.assertEqual(result, 0)
        factory.assert_not_called()

    def test_no_task_execution_capability_is_advertised(self):
        session = Session()
        response = handle_message(self.hello(), session)
        self.assertNotIn("task_submit", response["payload"]["capabilities"])
        self.assertFalse(response["payload"]["execution_enabled"])


    def valid_task(self, task_id="clea-task-0001"):
        return {
            "protocol": "CLEA",
            "version": "1.0",
            "task_id": task_id,
            "task_type": "git",
            "title": "Inspect repository",
            "executor": "git",
            "action": "status",
            "parameters": {"working_directory": "D:\\\\workspace\\\\repo"},
            "confirmation": "required",
            "result_mode": "draft",
        }

    def task_hello(self, request_id="hello-task"):
        return envelope("hello", request_id, {
            "supported_versions": [1],
            "extension_build": "test",
            "requested_capabilities": ["health_check", "task_submit"],
        })

    def query_hello(self, request_id="hello-query"):
        return envelope("hello", request_id, {
            "supported_versions": [1],
            "extension_build": "test",
            "requested_capabilities": ["task_query"],
        })

    def test_task_get_requires_negotiated_capability(self):
        session = Session()
        handle_message(self.hello(), session)
        response = handle_message(
            envelope("task_get", "get-no-cap", {"task_id": "clea-task-0001"}), session
        )
        self.assertEqual(response["payload"]["code"], "CAPABILITY_NOT_NEGOTIATED")

    def test_task_get_returns_metadata_without_task_payload(self):
        with tempfile.TemporaryDirectory() as directory:
            store = TaskStore(f"{directory}/state.sqlite3")
            store.submit(self.valid_task())
            session = Session(task_store=store)
            hello = handle_message(self.query_hello(), session)
            self.assertEqual(hello["payload"]["capabilities"], ["task_query"])
            response = handle_message(
                envelope("task_get", "get-existing", {"task_id": "clea-task-0001"}), session
            )
            self.assertEqual(response["message_type"], "task_query_ack")
            self.assertTrue(response["payload"]["found"])
            self.assertEqual(response["payload"]["status"], "received")
            self.assertIsNone(response["payload"]["result"])
            self.assertNotIn("payload_json", response["payload"])
            self.assertFalse(response["payload"]["execution_enabled"])

    def test_task_get_returns_not_found_for_unknown_task(self):
        with tempfile.TemporaryDirectory() as directory:
            store = TaskStore(f"{directory}/state.sqlite3")
            response = handle_message(
                envelope("task_get", "get-missing", {"task_id": "clea-task-9999"}),
                Session(ready=True, capabilities={"task_query"}, task_store=store),
            )
            self.assertEqual(response["message_type"], "task_query_ack")
            self.assertFalse(response["payload"]["found"])
            self.assertFalse(response["payload"]["execution_enabled"])

    def test_task_get_rejects_invalid_payload_and_task_id(self):
        session = Session(ready=True, capabilities={"task_query"})
        extra = handle_message(
            envelope("task_get", "get-extra", {"task_id": "clea-task-0001", "path": "C:\\\\secret"}),
            session,
        )
        self.assertEqual(extra["payload"]["code"], "INVALID_ENVELOPE")
        invalid = handle_message(
            envelope("task_get", "get-invalid", {"task_id": "bad id"}), session
        )
        self.assertEqual(invalid["payload"]["code"], "TASK_ID_INVALID")

    def test_task_get_does_not_create_missing_database(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "missing.sqlite3"
            with patch("host.clea_native_host.default_database_path", return_value=database):
                response = handle_message(
                    envelope("task_get", "get-no-db", {"task_id": "clea-task-0001"}),
                    Session(ready=True, capabilities={"task_query"}, create_task_store=True),
                )
            self.assertEqual(response["message_type"], "task_query_ack")
            self.assertFalse(response["payload"]["found"])
            self.assertFalse(database.exists())

    def test_task_submit_requires_negotiated_capability(self):
        session = Session()
        handle_message(self.hello(), session)
        response = handle_message(
            envelope("task_submit", "submit-no-cap", {"task": self.valid_task()}), session
        )
        self.assertEqual(response["payload"]["code"], "CAPABILITY_NOT_NEGOTIATED")

    def test_valid_task_is_registered_without_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            store = TaskStore(f"{directory}/state.sqlite3")
            session = Session(task_store=store)
            hello = handle_message(self.task_hello(), session)
            self.assertEqual(hello["payload"]["capabilities"], ["health_check", "task_submit"])
            response = handle_message(
                envelope("task_submit", "submit-1", {"task": self.valid_task()}), session
            )
            self.assertEqual(response["message_type"], "task_ack")
            self.assertTrue(response["payload"]["accepted"])
            self.assertEqual(response["payload"]["status"], "received")
            self.assertFalse(response["payload"]["execution_enabled"])

    def test_identical_task_submission_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            store = TaskStore(f"{directory}/state.sqlite3")
            store.submit(self.valid_task())
            result = store.submit(self.valid_task())
            self.assertTrue(result["accepted"])
            self.assertTrue(result["duplicate"])
            self.assertEqual(result["status"], "received")

    def test_task_id_with_different_payload_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            store = TaskStore(f"{directory}/state.sqlite3")
            store.submit(self.valid_task())
            changed = self.valid_task()
            changed["title"] = "Different payload"
            result = store.submit(changed)
            self.assertFalse(result["accepted"])
            self.assertEqual(result["code"], "TASK_ID_CONFLICT")

    def test_unknown_task_field_is_rejected(self):
        task = self.valid_task()
        task["run_now"] = True
        valid, code, _ = validate_task(task)
        self.assertFalse(valid)
        self.assertEqual(code, "TASK_FIELDS_INVALID")

    def test_task_payload_limit_is_enforced(self):
        task = self.valid_task()
        task["parameters"] = {"payload": "x" * 65535}
        valid, code, _ = validate_task(task)
        self.assertFalse(valid)
        self.assertEqual(code, "TASK_TOO_LARGE")

    def test_git_task_executor_mismatch_is_rejected(self):
        task = self.valid_task()
        task["executor"] = "python"
        valid, code, _ = validate_task(task)
        self.assertFalse(valid)
        self.assertEqual(code, "TASK_EXECUTOR_MISMATCH")

    def test_boolean_timeout_is_not_accepted_as_integer(self):
        task = self.valid_task()
        task["timeout_seconds"] = True
        valid, code, _ = validate_task(task)
        self.assertFalse(valid)
        self.assertEqual(code, "TASK_TIMEOUT_INVALID")

    def test_task_store_persists_across_instances(self):
        with tempfile.TemporaryDirectory() as directory:
            path = f"{directory}/state.sqlite3"
            TaskStore(path).submit(self.valid_task())
            result = TaskStore(path).submit(self.valid_task())
            self.assertTrue(result["duplicate"])
            self.assertEqual(result["status"], "received")

    def test_task_store_closes_write_connection_after_operation(self):
        with tempfile.TemporaryDirectory() as directory:
            store = TaskStore(f"{directory}/state.sqlite3")
            connection = store._connect()
            with patch.object(store, "_connect", return_value=connection):
                store.submit(self.valid_task())
            with self.assertRaises(sqlite3.ProgrammingError):
                connection.execute("SELECT 1")

    def test_task_submit_over_native_messaging_frames(self):
        with tempfile.TemporaryDirectory() as directory:
            store = TaskStore(f"{directory}/state.sqlite3")
            incoming = (
                frame(self.task_hello())
                + frame(envelope("task_submit", "submit-frame-1", {"task": self.valid_task()}))
            )
            stdout = io.BytesIO()
            stderr = io.StringIO()
            result = serve(io.BytesIO(incoming), stdout, stderr, task_store=store)
            self.assertEqual(result, 0)
            output = io.BytesIO(stdout.getvalue())
            self.assertEqual(read_frame(output)["message_type"], "hello_ack")
            ack = read_frame(output)
            self.assertEqual(ack["message_type"], "task_ack")
            self.assertEqual(ack["payload"]["status"], "received")
            self.assertFalse(ack["payload"]["execution_enabled"])
            self.assertEqual(stderr.getvalue(), "")


    def test_unhashable_task_type_is_rejected_without_crashing(self):
        task = self.valid_task()
        task["task_type"] = []
        valid, code, _ = validate_task(task)
        self.assertFalse(valid)
        self.assertEqual(code, "TASK_TYPE_INVALID")

    def test_unhashable_executor_is_rejected_without_crashing(self):
        task = self.valid_task()
        task["executor"] = {}
        valid, code, _ = validate_task(task)
        self.assertFalse(valid)
        self.assertEqual(code, "TASK_EXECUTOR_INVALID")

    def test_unhashable_confirmation_is_rejected_without_crashing(self):
        task = self.valid_task()
        task["confirmation"] = []
        valid, code, _ = validate_task(task)
        self.assertFalse(valid)
        self.assertEqual(code, "TASK_CONFIRMATION_INVALID")

    def test_task_submission_without_store_fails_closed(self):
        session = Session()
        handle_message(self.task_hello(), session)
        response = handle_message(
            envelope("task_submit", "submit-no-store", {"task": self.valid_task()}), session
        )
        self.assertEqual(response["payload"]["code"], "TASK_STORE_UNAVAILABLE")

    def test_task_registry_rejects_when_full(self):
        with tempfile.TemporaryDirectory() as directory:
            store = TaskStore(f"{directory}/state.sqlite3")
            import host.clea_native_host as native_host
            previous_limit = native_host.MAX_STORED_TASKS
            native_host.MAX_STORED_TASKS = 1
            try:
                first = store.submit(self.valid_task("clea-task-0001"))
                second = store.submit(self.valid_task("clea-task-0002"))
            finally:
                native_host.MAX_STORED_TASKS = previous_limit
            self.assertTrue(first["accepted"])
            self.assertFalse(second["accepted"])
            self.assertEqual(second["code"], "TASK_QUEUE_FULL")


    def test_health_check_does_not_create_task_database(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "CLEA" / "state.sqlite3"
            incoming = frame(self.hello()) + frame(envelope("ping", "ping-no-db", {}))
            stdout = io.BytesIO()
            stderr = io.StringIO()
            with patch("host.clea_native_host.default_database_path", return_value=database):
                result = serve(io.BytesIO(incoming), stdout, stderr)
            self.assertEqual(result, 0)
            self.assertFalse(database.exists())
            self.assertEqual(stderr.getvalue(), "")

    def test_production_native_host_routes_submit_and_query_through_task_intake(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "CLEA" / "state-v2.sqlite3"
            incoming = (
                frame(envelope("hello", "hello-current-runtime", {
                    "supported_versions": [1],
                    "extension_build": "test",
                    "requested_capabilities": ["health_check", "task_submit", "task_query"],
                }))
                + frame(envelope("task_submit", "submit-current-runtime", {"task": self.valid_task()}))
                + frame(envelope("task_get", "query-current-runtime", {"task_id": "clea-task-0001"}))
            )
            stdout = io.BytesIO()
            stderr = io.StringIO()
            with patch("host.clea_native_host.default_database_path", return_value=database):
                result = serve(io.BytesIO(incoming), stdout, stderr)
            self.assertEqual(result, 0)
            self.assertEqual(stderr.getvalue(), "")
            output = io.BytesIO(stdout.getvalue())
            self.assertEqual(read_frame(output)["message_type"], "hello_ack")
            submitted = read_frame(output)
            self.assertEqual(submitted["message_type"], "task_ack")
            self.assertTrue(submitted["payload"]["accepted"])
            self.assertEqual(submitted["payload"]["status"], "received")
            self.assertIn("task_digest", submitted["payload"])
            queried = read_frame(output)
            self.assertEqual(queried["message_type"], "task_query_ack")
            self.assertTrue(queried["payload"]["found"])
            self.assertEqual(queried["payload"]["status"], "received")
            self.assertNotIn("payload_json", queried["payload"])
            self.assertFalse(queried["payload"]["execution_enabled"])

            from host.clea_host.infrastructure.sqlite.unit_of_work import SQLiteReadOnlyUnitOfWorkFactory
            with SQLiteReadOnlyUnitOfWorkFactory(database)() as uow:
                events = uow.connection.execute(
                    "SELECT event_type FROM audit_events ORDER BY sequence_no"
                ).fetchall()
            self.assertEqual(
                [row["event_type"] for row in events],
                ["task.received", "task.schema_validated"],
            )

    def test_production_serve_lazily_creates_database_on_task_submit(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "CLEA" / "state.sqlite3"
            incoming = (
                frame(self.task_hello())
                + frame(envelope("task_submit", "submit-lazy-db", {"task": self.valid_task()}))
            )
            stdout = io.BytesIO()
            stderr = io.StringIO()
            with patch("host.clea_native_host.default_database_path", return_value=database):
                result = serve(io.BytesIO(incoming), stdout, stderr)
            self.assertEqual(result, 0)
            self.assertTrue(database.exists())
            output = io.BytesIO(stdout.getvalue())
            self.assertEqual(read_frame(output)["message_type"], "hello_ack")
            self.assertEqual(read_frame(output)["message_type"], "task_ack")
            self.assertEqual(stderr.getvalue(), "")



    def result_query_hello(self, request_id="hello-result-query"):
        return envelope("hello", request_id, {
            "supported_versions": [1],
            "extension_build": "test",
            "requested_capabilities": ["task_result_query"],
        })

    def valid_result(self, task_id="clea-task-0001"):
        return {
            "task_id": task_id,
            "result_id": "clea-result-0001",
            "outcome": "completed",
            "summary": "Synthetic result record for storage tests",
            "output": "No command was executed.",
            "error": "",
        }

    def test_result_record_is_immutable_idempotent_and_unverified(self):
        with tempfile.TemporaryDirectory() as directory:
            store = TaskStore(f"{directory}/state.sqlite3")
            store.submit(self.valid_task())
            first = store.record_result(self.valid_result())
            duplicate = store.record_result(self.valid_result())
            changed = self.valid_result()
            changed["summary"] = "Changed"
            conflict = store.record_result(changed)
            self.assertTrue(first["accepted"])
            self.assertFalse(first["duplicate"])
            self.assertTrue(duplicate["duplicate"])
            self.assertEqual(conflict["code"], "RESULT_CONFLICT")
            self.assertFalse(first["execution_verified"])
            found = store.get_result("clea-task-0001")
            self.assertTrue(found["found"])
            self.assertEqual(found["result"]["source"], "host_internal")
            self.assertFalse(found["result"]["execution_verified"])
            self.assertFalse(found["execution_enabled"])

    def test_result_id_cannot_be_reused_for_another_task(self):
        with tempfile.TemporaryDirectory() as directory:
            store = TaskStore(f"{directory}/state.sqlite3")
            store.submit(self.valid_task("clea-task-0001"))
            store.submit(self.valid_task("clea-task-0002"))
            first = store.record_result(self.valid_result("clea-task-0001"))
            reused = self.valid_result("clea-task-0002")
            result = store.record_result(reused)
            self.assertTrue(first["accepted"])
            self.assertEqual(result["code"], "RESULT_ID_CONFLICT")

    def test_result_record_requires_existing_task_and_bounded_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            store = TaskStore(f"{directory}/state.sqlite3")
            missing = store.record_result(self.valid_result())
            self.assertEqual(missing["code"], "TASK_NOT_FOUND")
            store.submit(self.valid_task())
            oversized = self.valid_result()
            oversized["output"] = "x" * 32769
            self.assertEqual(store.record_result(oversized)["code"], "RESULT_OUTPUT_INVALID")
            unknown = self.valid_result()
            unknown["shell"] = "run"
            self.assertEqual(store.record_result(unknown)["code"], "RESULT_FIELDS_INVALID")

    def test_task_result_query_requires_capability_and_returns_bounded_report(self):
        with tempfile.TemporaryDirectory() as directory:
            store = TaskStore(f"{directory}/state.sqlite3")
            store.submit(self.valid_task())
            store.record_result(self.valid_result())
            denied = handle_message(
                envelope("task_result_get", "result-no-cap", {"task_id": "clea-task-0001"}),
                Session(ready=True, capabilities={"task_query"}, task_store=store),
            )
            self.assertEqual(denied["payload"]["code"], "CAPABILITY_NOT_NEGOTIATED")
            session = Session(task_store=store)
            hello = handle_message(self.result_query_hello(), session)
            self.assertEqual(hello["payload"]["capabilities"], ["task_result_query"])
            response = handle_message(
                envelope("task_result_get", "result-get-1", {"task_id": "clea-task-0001"}), session
            )
            self.assertEqual(response["message_type"], "task_result_query_ack")
            self.assertTrue(response["payload"]["found"])
            self.assertEqual(response["payload"]["result"]["result_id"], "clea-result-0001")
            self.assertFalse(response["payload"]["execution_verified"])
            self.assertFalse(response["payload"]["execution_enabled"])

    def test_task_result_query_missing_result_does_not_create_result_table(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "legacy.sqlite3"
            store = TaskStore(database)
            with store._connection() as connection:
                connection.execute("DROP TABLE task_results")
            result = store.get_result("clea-task-0001")
            self.assertFalse(result["found"])
            self.assertFalse(result["execution_enabled"])


    def test_native_messaging_review_flow_persists_through_real_host_runtime(self):
        from host.clea_host.native_host_task_intake import NativeHostTaskIntakeRuntime
        import hashlib

        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "CLEA" / "state-v2.sqlite3"
            runtime = NativeHostTaskIntakeRuntime(database)
            script = "Get-Host | Select-Object Name, Version"
            task = {
                "protocol": "CLEA",
                "version": "1.0",
                "task_id": "clea-review-native-001",
                "task_type": "command",
                "title": "Inspect PowerShell host",
                "executor": "powershell",
                "action": "run_script",
                "parameters": {"script": script},
                "confirmation": "required",
                "result_mode": "draft",
                "metadata": {"source_kind": "powershell_code_block"},
            }
            session = Session(task_intake_runtime=runtime)
            hello = handle_message(
                envelope("hello", "review-e2e-hello", {
                    "supported_versions": [1],
                    "extension_build": "integration-test",
                    "requested_capabilities": ["task_submit", "extension_review_record"],
                }),
                session,
            )
            self.assertEqual(
                hello["payload"]["capabilities"],
                ["task_submit", "extension_review_record"],
            )

            submitted = handle_message(
                envelope("task_submit", "review-e2e-submit", {"task": task}),
                session,
            )
            self.assertEqual(submitted["message_type"], "task_ack")
            self.assertTrue(submitted["payload"]["accepted"])
            self.assertEqual(submitted["payload"]["request_revision"], 1)

            reviewed_at = "2026-12-21T12:00:00.000Z"
            approved = handle_message(
                envelope("extension_review_approve", "review-e2e-approve", {
                    "task_id": task["task_id"],
                    "request_revision": submitted["payload"]["request_revision"],
                    "task_digest": submitted["payload"]["task_digest"],
                    "script_sha256": hashlib.sha256(script.encode("utf-8")).hexdigest(),
                    "reviewer_id": "native-messaging-integration-reviewer",
                    "reviewed_at_utc": reviewed_at,
                }),
                session,
            )
            self.assertEqual(approved["message_type"], "extension_review_ack")
            self.assertTrue(approved["payload"]["recorded"])
            self.assertEqual(approved["payload"]["task_id"], task["task_id"])
            self.assertFalse(approved["payload"]["execution_enabled"])
            self.assertFalse(approved["payload"]["execution_started"])

            # sqlite3.Connection's context manager commits/rolls back but does
            # not close the handle. Close explicitly so Windows can remove the
            # TemporaryDirectory after the end-to-end database assertions.
            db = sqlite3.connect(database)
            try:
                events = db.execute(
                    """SELECT event_type, actor_type, source, task_id
                       FROM audit_events
                       WHERE event_type='authorization.extension_review_recorded'"""
                ).fetchall()
                self.assertEqual(len(events), 1)
                self.assertEqual(events[0], (
                    "authorization.extension_review_recorded",
                    "extension",
                    "firefox_extension",
                    task["task_id"],
                ))
                self.assertEqual(db.execute("SELECT COUNT(*) FROM capability_tokens").fetchone()[0], 0)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM execution_attempts").fetchone()[0], 0)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM authorization_requests").fetchone()[0], 0)
            finally:
                db.close()

    def test_extension_review_approval_requires_negotiated_capability(self):
        payload = {
            "task_id": "clea-task-0001", "request_revision": 1,
            "task_digest": "a" * 64, "script_sha256": "b" * 64,
            "reviewer_id": "reviewer-test",
            "reviewed_at_utc": "2026-12-21T01:02:03.004Z",
        }
        response = handle_message(
            envelope("extension_review_approve", "review-no-cap", payload),
            Session(ready=True, capabilities={"task_submit"}),
        )
        self.assertEqual(response["payload"]["code"], "CAPABILITY_NOT_NEGOTIATED")

    def test_extension_review_approval_routes_to_host_intake_runtime(self):
        class Runtime:
            def __init__(self):
                self.calls = []
            def record_extension_review_approval(self, **payload):
                self.calls.append(payload)
                return {
                    "recorded": True, "authorization_record_id": "clea-auth-0001",
                    "task_id": payload["task_id"], "request_revision": payload["request_revision"],
                    "task_digest": payload["task_digest"], "script_sha256": payload["script_sha256"],
                    "reviewed_at_utc": payload["reviewed_at_utc"],
                    "execution_started": False, "execution_enabled": False,
                }
        runtime = Runtime()
        session = Session(ready=True, capabilities={"extension_review_record"},
                          task_intake_runtime=runtime)
        hello = handle_message(envelope("hello", "hello-review-cap", {
            "supported_versions": [1], "extension_build": "test",
            "requested_capabilities": ["extension_review_record"],
        }), Session())
        self.assertEqual(hello["payload"]["capabilities"], ["extension_review_record"])
        payload = {
            "task_id": "clea-task-0001", "request_revision": 1,
            "task_digest": "a" * 64, "script_sha256": "b" * 64,
            "reviewer_id": "reviewer-test",
            "reviewed_at_utc": "2026-12-21T01:02:03.004Z",
        }
        response = handle_message(
            envelope("extension_review_approve", "review-route-1", payload), session
        )
        self.assertEqual(response["message_type"], "extension_review_ack")
        self.assertTrue(response["payload"]["recorded"])
        self.assertFalse(response["payload"]["execution_enabled"])
        self.assertEqual(runtime.calls, [payload])

    def test_extension_review_approval_rejects_unknown_payload_fields(self):
        session = Session(ready=True, capabilities={"extension_review_record"},
                          task_intake_runtime=object())
        response = handle_message(
            envelope("extension_review_approve", "review-extra", {
                "task_id": "clea-task-0001", "request_revision": 1,
                "task_digest": "a" * 64, "script_sha256": "b" * 64,
                "reviewer_id": "reviewer-test",
                "reviewed_at_utc": "2026-12-21T01:02:03.004Z",
                "execution_enabled": True,
            }), session
        )
        self.assertEqual(response["payload"]["code"], "INVALID_ENVELOPE")


    def test_execution_intent_native_message_requires_negotiated_capability(self):
        response = handle_message(
            envelope("execution_intent_request", "intent-no-cap", {
                "task_id": "clea-task-0001", "request_revision": 1,
                "task_digest": "a" * 64, "script_sha256": "b" * 64,
                "review_authorization_record_id": "review-record-0000001",
                "reviewer_id": "reviewer-test",
                "requested_at_utc": "2026-12-21T01:02:03.004Z",
            }),
            Session(ready=True, capabilities={"task_submit"}),
        )
        self.assertEqual(response["payload"]["code"], "CAPABILITY_NOT_NEGOTIATED")

    def test_execution_intent_lazily_initializes_task_registry(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "clea.sqlite3"
            session = Session(
                ready=True,
                capabilities={"execution_intent_record"},
                create_task_intake_runtime=True,
            )
            payload = {
                "task_id": "clea-task-0001",
                "request_revision": 1,
                "task_digest": "a" * 64,
                "script_sha256": "b" * 64,
                "review_authorization_record_id": "review-record-0000001",
                "reviewer_id": "reviewer-test",
                "requested_at_utc": "2026-12-21T01:02:03.004Z",
            }
            with patch("host.clea_native_host.default_database_path", return_value=database_path):
                response = handle_message(
                    envelope("execution_intent_request", "intent-lazy-init", payload),
                    session,
                )

            self.assertIsNotNone(session.task_intake_runtime)
            self.assertTrue(database_path.is_file())
            self.assertNotEqual(response["payload"].get("code"), "TASK_STORE_UNAVAILABLE")

    def test_execution_intent_native_message_routes_to_host_runtime(self):
        class Runtime:
            def __init__(self):
                self.calls = []
            def request_execution_intent(self, **payload):
                self.calls.append(payload)
                return {
                    "recorded": True, "execution_intent_id": "intent-record-0000001",
                    "task_id": payload["task_id"], "request_revision": payload["request_revision"],
                    "task_digest": payload["task_digest"], "script_sha256": payload["script_sha256"],
                    "review_authorization_record_id": payload["review_authorization_record_id"],
                    "requested_at_utc": payload["requested_at_utc"],
                    "host_recorded_at_utc": "2026-12-21T01:02:04.004Z",
                    "execution_authorized": False, "execution_started": False,
                    "execution_enabled": False,
                }
        runtime = Runtime()
        session = Session(ready=True, capabilities={"execution_intent_record"},
                          task_intake_runtime=runtime)
        payload = {
            "task_id": "clea-task-0001", "request_revision": 1,
            "task_digest": "a" * 64, "script_sha256": "b" * 64,
            "review_authorization_record_id": "review-record-0000001",
            "reviewer_id": "reviewer-test",
            "requested_at_utc": "2026-12-21T01:02:03.004Z",
        }
        response = handle_message(
            envelope("execution_intent_request", "intent-route-1", payload), session
        )
        self.assertEqual(response["message_type"], "execution_intent_ack")
        self.assertTrue(response["payload"]["recorded"])
        self.assertFalse(response["payload"]["execution_authorized"])
        self.assertFalse(response["payload"]["execution_started"])
        self.assertFalse(response["payload"]["execution_enabled"])
        self.assertEqual(runtime.calls, [payload])

    def test_execution_intent_native_message_rejects_unknown_fields(self):
        session = Session(ready=True, capabilities={"execution_intent_record"},
                          task_intake_runtime=object())
        response = handle_message(
            envelope("execution_intent_request", "intent-extra", {
                "task_id": "clea-task-0001", "request_revision": 1,
                "task_digest": "a" * 64, "script_sha256": "b" * 64,
                "review_authorization_record_id": "review-record-0000001",
                "reviewer_id": "reviewer-test",
                "requested_at_utc": "2026-12-21T01:02:03.004Z",
                "execution_enabled": True,
            }), session
        )
        self.assertEqual(response["payload"]["code"], "INVALID_ENVELOPE")

    def test_native_messaging_execution_intent_flow_persists_host_receipt_without_execution(self):
        from host.clea_host.native_host_task_intake import NativeHostTaskIntakeRuntime
        import hashlib

        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "CLEA" / "state-v2.sqlite3"
            runtime = NativeHostTaskIntakeRuntime(database)
            script = "Get-Host | Select-Object Name, Version"
            task = {
                "protocol": "CLEA", "version": "1.0",
                "task_id": "clea-intent-native-001", "task_type": "command",
                "title": "Inspect PowerShell host", "executor": "powershell",
                "action": "run_script", "parameters": {"script": script},
                "confirmation": "required", "result_mode": "draft",
                "metadata": {"source_kind": "powershell_code_block"},
            }
            session = Session(task_intake_runtime=runtime)
            hello = handle_message(
                envelope("hello", "intent-e2e-hello", {
                    "supported_versions": [1], "extension_build": "integration-test",
                    "requested_capabilities": ["task_submit", "extension_review_record", "execution_intent_record"],
                }), session
            )
            self.assertEqual(hello["payload"]["capabilities"],
                             ["task_submit", "extension_review_record", "execution_intent_record"])
            submitted = handle_message(
                envelope("task_submit", "intent-e2e-submit", {"task": task}), session
            )
            self.assertEqual(submitted["message_type"], "task_ack")
            reviewed_at = "2026-12-21T12:00:00.000Z"
            script_hash = hashlib.sha256(script.encode("utf-8")).hexdigest()
            approved = handle_message(
                envelope("extension_review_approve", "intent-e2e-review", {
                    "task_id": task["task_id"], "request_revision": 1,
                    "task_digest": submitted["payload"]["task_digest"],
                    "script_sha256": script_hash, "reviewer_id": "intent-e2e-reviewer",
                    "reviewed_at_utc": reviewed_at,
                }), session
            )
            self.assertTrue(approved["payload"]["recorded"])
            intent = handle_message(
                envelope("execution_intent_request", "intent-e2e-request", {
                    "task_id": task["task_id"], "request_revision": 1,
                    "task_digest": submitted["payload"]["task_digest"],
                    "script_sha256": script_hash,
                    "review_authorization_record_id": approved["payload"]["authorization_record_id"],
                    "reviewer_id": "intent-e2e-reviewer",
                    "requested_at_utc": "2026-12-21T12:01:00.000Z",
                }), session
            )
            self.assertEqual(intent["message_type"], "execution_intent_ack")
            self.assertTrue(intent["payload"]["recorded"])
            self.assertFalse(intent["payload"]["execution_authorized"])
            self.assertFalse(intent["payload"]["execution_started"])
            self.assertFalse(intent["payload"]["execution_enabled"])
            db = sqlite3.connect(database)
            try:
                event = db.execute(
                    "SELECT event_type, task_id, request_revision FROM audit_events "
                    "WHERE event_type='authorization.execution_intent_recorded'"
                ).fetchall()
                self.assertEqual(event, [("authorization.execution_intent_recorded", task["task_id"], 1)])
                self.assertEqual(db.execute("SELECT COUNT(*) FROM authorization_requests").fetchone()[0], 0)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM capability_tokens").fetchone()[0], 0)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM execution_attempts").fetchone()[0], 0)
            finally:
                db.close()

    def test_execution_host_prewarms_one_manager_before_creating_execution_runtime(self):
        from unittest.mock import call
        manager = MagicMock()
        runtime = MagicMock()
        runtime.execute_development_powershell.return_value = {
            "task_id": "clea-exec-native-0001", "status": "completed",
        }
        session = Session(
            ready=True,
            capabilities={"powershell_execution"},
            create_task_intake_runtime=True,
        )
        payload = {
            "task_id": "clea-exec-native-0001",
            "request_revision": 1,
            "task_digest": "a" * 64,
            "script_sha256": "b" * 64,
            "review_authorization_record_id": "review-record-0001",
            "execution_intent_id": "intent-record-0001",
            "timeout_seconds": 30,
        }
        with patch(
            "host.clea_host.application.powershell_session_manager.PowerShellSessionManager",
            return_value=manager,
        ) as manager_factory, patch(
            "host.clea_host.native_host_task_intake.NativeHostTaskIntakeRuntime",
            return_value=runtime,
        ) as runtime_factory, patch(
            "host.clea_native_host.default_database_path",
            return_value=Path("C:/temp/clea-state.sqlite3"),
        ):
            response = handle_message(
                envelope("powershell_execution_request", "execution-prewarm", payload),
                session,
            )

        self.assertEqual(response["message_type"], "powershell_execution_result")
        manager_factory.assert_called_once_with()
        runtime_factory.assert_called_once_with(
            Path("C:/temp/clea-state.sqlite3"),
            powershell_session_manager=manager,
        )
        runtime.execute_development_powershell.assert_called_once_with(**payload)

    def test_powerShell_session_close_requires_capability_and_validates_payload(self):
        denied = handle_message(
            envelope("powershell_session_close", "close-no-cap", {
                "task_group_id": "clea-ps-group-response-12345678",
                "reason": "task_group_completed",
            }),
            Session(ready=True, capabilities={"powershell_execution"}),
        )
        self.assertEqual(denied["payload"]["code"], "CAPABILITY_NOT_NEGOTIATED")

        invalid = handle_message(
            envelope("powershell_session_close", "close-invalid", {
                "task_group_id": "not-a-group", "reason": "task_group_completed",
            }),
            Session(ready=True, capabilities={"powershell_session_close"},
                    task_intake_runtime=object()),
        )
        self.assertEqual(invalid["payload"]["code"], "SESSION_GROUP_ID_INVALID")

    def test_powerShell_session_close_routes_to_runtime_and_returns_ack(self):
        class Runtime:
            def __init__(self): self.calls = []
            def close_powershell_group_session(self, task_group_id, reason):
                self.calls.append((task_group_id, reason))
                return {"closed": True, "task_group_id": task_group_id, "reason": reason}
        runtime = Runtime()
        group_id = "clea-ps-group-response-12345678"
        response = handle_message(
            envelope("powershell_session_close", "close-route", {
                "task_group_id": group_id, "reason": "task_group_completed",
            }),
            Session(ready=True, capabilities={"powershell_session_close"},
                    task_intake_runtime=runtime),
        )
        self.assertEqual(response["message_type"], "powershell_session_close_ack")
        self.assertTrue(response["payload"]["closed"])
        self.assertFalse(response["payload"]["execution_enabled"])
        self.assertEqual(runtime.calls, [(group_id, "task_group_completed")])

if __name__ == "__main__":
    unittest.main()
