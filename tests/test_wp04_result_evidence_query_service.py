import tempfile
import unittest
from pathlib import Path
from host.clea_host.application.result_evidence_query_service import ResultEvidenceQueryError, ResultEvidenceQueryService
from host.clea_host.application.result_evidence_registration_service import ResultEvidenceRegistrationService
from host.clea_host.application.task_intake_service import TaskIntakeService
from host.clea_host.application.task_request_factory import DefaultTaskPayloadCanonicalizer, TaskRequestFactory
from host.clea_host.infrastructure.clock import SystemClock
from host.clea_host.infrastructure.id_generator import SecureIdGenerator
from host.clea_host.infrastructure.jcs_canonicalizer import Rfc8785Canonicalizer, Sha256DigestProvider
from host.clea_host.infrastructure.sqlite.bootstrap import SQLiteFreshInstallBootstrap
from host.clea_host.infrastructure.sqlite.unit_of_work import SQLiteReadOnlyUnitOfWorkFactory, SQLiteUnitOfWorkFactory

class ResultEvidenceQueryServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "state.sqlite3"
        SQLiteFreshInstallBootstrap().initialize(self.database)
        self.ids = SecureIdGenerator()
        self.clock = SystemClock(self.ids.new_host_session_id())
        write_factory = SQLiteUnitOfWorkFactory(self.database)
        task_factory = TaskRequestFactory(DefaultTaskPayloadCanonicalizer(Rfc8785Canonicalizer(), Sha256DigestProvider()))
        self.intake = TaskIntakeService(uow_factory=write_factory, task_request_factory=task_factory,
                                        id_generator=self.ids, clock=self.clock)
        self.task_id = "query-task-0001"
        self.intake.submit({"protocol":"CLEA","version":"1.0","task_id":self.task_id,
                            "task_type":"git","title":"Inspect repository","executor":"git",
                            "action":"status","parameters":{}})
        self.registration = ResultEvidenceRegistrationService(uow_factory=write_factory,
                                                               id_generator=self.ids, clock=self.clock)
        self.query = ResultEvidenceQueryService(uow_factory=SQLiteReadOnlyUnitOfWorkFactory(self.database))

    def audit_count(self):
        with SQLiteReadOnlyUnitOfWorkFactory(self.database)() as uow:
            return uow.connection.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]

    def test_result_query_returns_payload_and_never_claims_execution_verification(self):
        result = self.registration.register_result(task_id=self.task_id, payload={"exit_code":0}, result_kind="git_status")
        before = self.audit_count()
        found = self.query.get_result(result_id=result.record_id)
        missing = self.query.get_result(result_id="missing-result-0001")
        self.assertTrue(found["found"])
        self.assertEqual(found["payload"], {"exit_code":0})
        self.assertEqual(found["payload_digest"], result.digest)
        self.assertFalse(found["execution_verified"])
        self.assertFalse(found["execution_enabled"])
        self.assertFalse(missing["found"])
        self.assertEqual(self.audit_count(), before)

    def test_evidence_query_checks_task_result_and_attempt_scope(self):
        result = self.registration.register_result(task_id=self.task_id, payload={"observation":"host"}, result_kind="observation")
        evidence = self.registration.register_evidence(content=b"evidence-bytes", evidence_type="result",
            source_type="native_host", task_id=self.task_id, result_id=result.record_id)
        before = self.audit_count()
        found = self.query.get_evidence(evidence_id=evidence.record_id, task_id=self.task_id, result_id=result.record_id)
        self.assertTrue(found["found"])
        self.assertEqual(found["content_digest"], evidence.digest)
        self.assertEqual(found["verification_state"], "unverified")
        self.assertNotIn("content", found)
        self.assertNotIn("storage_ref", found)
        self.assertFalse(found["execution_verified"])
        self.assertFalse(found["execution_enabled"])
        self.assertEqual(self.audit_count(), before)
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_evidence(evidence_id=evidence.record_id, task_id="other-task-0001")
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_evidence(evidence_id=evidence.record_id, result_id="other-result-0001")
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_evidence(evidence_id=evidence.record_id, execution_attempt_id="other-attempt-0001")
        self.assertEqual(self.audit_count(), before)

    def test_missing_evidence_is_not_found_without_audit_write(self):
        before = self.audit_count()
        self.assertFalse(self.query.get_evidence(evidence_id="missing-evidence-0001")["found"])
        self.assertEqual(self.audit_count(), before)

    def test_query_connection_rejects_mutation(self):
        with self.assertRaises(Exception):
            with SQLiteReadOnlyUnitOfWorkFactory(self.database)() as uow:
                uow.connection.execute("CREATE TABLE should_not_exist(value TEXT)")
