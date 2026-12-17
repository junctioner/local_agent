import unittest

from host.clea_host.application.task_request_factory import (
    DefaultTaskPayloadCanonicalizer,
    TASK_REVISION_DIGEST_PROFILE,
    TASK_REVISION_DOMAIN_SEPARATOR,
    TASK_REVISION_SCHEMA_VERSION,
    TaskRequestFactory,
)
from host.clea_host.infrastructure.jcs_canonicalizer import (
    Rfc8785Canonicalizer,
    Sha256DigestProvider,
)


class TaskRevisionDigestV1Tests(unittest.TestCase):
    def setUp(self):
        canonicalizer = DefaultTaskPayloadCanonicalizer(
            Rfc8785Canonicalizer(), Sha256DigestProvider()
        )
        self.factory = TaskRequestFactory(canonicalizer)

    def test_task_revision_digest_uses_version_bound_domain_separated_envelope(self):
        task = self.factory.from_untrusted_json({
            "protocol": "CLEA",
            "version": "1.0",
            "task_id": "task-1234",
            "task_type": "git",
            "title": "Inspect repository",
            "executor": "git",
            "action": "status",
            "parameters": {},
        })
        self.assertEqual(task.schema_version, TASK_REVISION_SCHEMA_VERSION)
        self.assertEqual(task.canonicalization_version, "rfc8785/1")
        self.assertEqual(
            task.payload_digest.value,
            "b032712165c5dad303c9316a439bfe88c82d8884161d6a4fdc2d7cb51eaf0dc3",
        )
        self.assertEqual(
            task.task_digest.value.value,
            "1aa514477af8595073f0215aecfff7ccbaceae41f040ea2807e6e04eaef993cf",
        )
        self.assertNotEqual(task.payload_digest, task.task_digest.value)
        self.assertEqual(
            TASK_REVISION_DOMAIN_SEPARATOR,
            b"CLEA-TASK-REVISION-DIGEST\\x00v1\\x00",
        )
        self.assertEqual(
            TASK_REVISION_DIGEST_PROFILE,
            "clea-task-revision-jcs-sha256-v1",
        )

    def test_task_revision_digest_changes_when_payload_changes(self):
        base = {
            "protocol": "CLEA", "version": "1.0", "task_id": "task-1234",
            "task_type": "git", "title": "Inspect repository", "executor": "git",
            "action": "status", "parameters": {},
        }
        first = self.factory.from_untrusted_json(base)
        changed = dict(base, title="Inspect another repository")
        second = self.factory.from_untrusted_json(changed)
        self.assertNotEqual(first.task_digest, second.task_digest)
        self.assertNotEqual(first.payload_digest, second.payload_digest)

    def test_task_digest_is_not_the_legacy_payload_digest(self):
        task = self.factory.from_untrusted_json({
            "protocol": "CLEA", "version": "1.0", "task_id": "task-1234",
            "task_type": "git", "title": "Inspect repository", "executor": "git",
            "action": "status", "parameters": {},
        })
        self.assertNotEqual(task.task_digest.value, task.payload_digest)


if __name__ == "__main__":
    unittest.main()
