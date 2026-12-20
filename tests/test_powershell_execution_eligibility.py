import hashlib
import json
import unittest

from host.clea_host.application.powershell_execution_eligibility import (
    MAX_POWERSHELL_SCRIPT_BYTES,
    inspect_powershell_execution_eligibility,
)


class PowerShellExecutionEligibilityTests(unittest.TestCase):
    def setUp(self):
        self.script = 'Get-Host | Select-Object Name, Version\n'
        self.payload = {
            'protocol': 'CLEA',
            'version': '1.0',
            'task_id': 'clea-ps-test-0001',
            'task_type': 'command',
            'title': 'Inspect PowerShell host',
            'executor': 'powershell',
            'action': 'run_script',
            'parameters': {'script': self.script},
            'metadata': {'source_kind': 'powershell_code_block'},
        }
        self.canonical = json.dumps(
            self.payload, ensure_ascii=False, sort_keys=True, separators=(',', ':')
        )
        self.task_digest = 'a' * 64
        self.script_digest = hashlib.sha256(self.script.encode('utf-8')).hexdigest()

    def inspect(self, **overrides):
        arguments = {
            'canonical_payload_json': self.canonical,
            'stored_task_digest': self.task_digest,
            'expected_task_digest': self.task_digest,
            'source_type': 'extension_request',
            'expected_script_sha256': self.script_digest,
        }
        arguments.update(overrides)
        return inspect_powershell_execution_eligibility(**arguments)

    def replace_payload(self, **changes):
        payload = {**self.payload, **changes}
        self.canonical = json.dumps(
            payload, ensure_ascii=False, sort_keys=True, separators=(',', ':')
        )

    def test_accepts_matching_persisted_powershell_code_block(self):
        result = self.inspect()
        self.assertTrue(result.eligible)
        self.assertEqual(result.code, 'POWERSHELL_CODE_BLOCK_ELIGIBLE')
        self.assertEqual(result.task_digest, self.task_digest)
        self.assertEqual(result.script_sha256, self.script_digest)
        self.assertFalse(hasattr(result, 'script'))

    def test_rejects_non_extension_task_source(self):
        result = self.inspect(source_type='host_import')
        self.assertFalse(result.eligible)
        self.assertEqual(result.code, 'TASK_SOURCE_NOT_ALLOWED')

    def test_rejects_task_digest_mismatch(self):
        result = self.inspect(expected_task_digest='b' * 64)
        self.assertEqual(result.code, 'TASK_DIGEST_MISMATCH')

    def test_rejects_malformed_task_digest(self):
        result = self.inspect(expected_task_digest='not-a-digest')
        self.assertEqual(result.code, 'TASK_DIGEST_INVALID')

    def test_rejects_script_digest_mismatch(self):
        result = self.inspect(expected_script_sha256='b' * 64)
        self.assertEqual(result.code, 'SCRIPT_DIGEST_MISMATCH')

    def test_rejects_non_command_task(self):
        self.replace_payload(task_type='git')
        self.assertEqual(self.inspect().code, 'TASK_TYPE_NOT_ALLOWED')

    def test_rejects_non_powershell_executor(self):
        self.replace_payload(executor='python')
        self.assertEqual(self.inspect().code, 'TASK_EXECUTOR_NOT_ALLOWED')

    def test_rejects_wrong_action(self):
        self.replace_payload(action='run_script_file')
        self.assertEqual(self.inspect().code, 'TASK_ACTION_NOT_ALLOWED')

    def test_rejects_attachment_and_other_source_kinds(self):
        self.replace_payload(metadata={'source_kind': 'powershell_file_attachment'})
        self.assertEqual(self.inspect().code, 'TASK_SOURCE_KIND_NOT_ALLOWED')

    def test_rejects_missing_source_metadata(self):
        self.replace_payload(metadata={})
        self.assertEqual(self.inspect().code, 'TASK_SOURCE_KIND_NOT_ALLOWED')

    def test_rejects_empty_script(self):
        self.replace_payload(parameters={'script': '  \n'})
        self.assertEqual(self.inspect().code, 'SCRIPT_INVALID')

    def test_rejects_script_over_64_kib(self):
        oversized = 'x' * (MAX_POWERSHELL_SCRIPT_BYTES + 1)
        self.replace_payload(parameters={'script': oversized})
        digest = hashlib.sha256(oversized.encode('utf-8')).hexdigest()
        self.assertEqual(self.inspect(expected_script_sha256=digest).code, 'SCRIPT_TOO_LARGE')

    def test_rejects_invalid_json_payload(self):
        result = self.inspect(canonical_payload_json='{invalid')
        self.assertEqual(result.code, 'TASK_PAYLOAD_INVALID')

    def test_rejects_non_object_payload(self):
        result = self.inspect(canonical_payload_json='[]')
        self.assertEqual(result.code, 'TASK_PAYLOAD_INVALID')

class NativeHostPowerShellEligibilityIntegrationTests(unittest.TestCase):
    def test_runtime_checks_the_persisted_current_task_revision(self):
        import tempfile
        from pathlib import Path
        from host.clea_host.native_host_task_intake import NativeHostTaskIntakeRuntime

        script = 'Get-Host | Select-Object Name, Version\n'
        task = {
            'protocol': 'CLEA',
            'version': '1.0',
            'task_id': 'clea-ps-host-0001',
            'task_type': 'command',
            'title': 'Inspect PowerShell host',
            'executor': 'powershell',
            'action': 'run_script',
            'parameters': {'script': script},
            'confirmation': 'required',
            'result_mode': 'draft',
            'metadata': {'source_kind': 'powershell_code_block'},
        }
        with tempfile.TemporaryDirectory() as directory:
            runtime = NativeHostTaskIntakeRuntime(Path(directory) / 'state.sqlite3')
            receipt = runtime.submit(task)
            self.assertTrue(receipt['accepted'])
            script_digest = hashlib.sha256(script.encode('utf-8')).hexdigest()
            result = runtime.inspect_powershell_execution_eligibility(
                task_id=task['task_id'],
                expected_task_digest=receipt['task_digest'],
                expected_script_sha256=script_digest,
            )
            self.assertTrue(result['found'])
            self.assertTrue(result['eligible'])
            self.assertEqual(result['request_revision'], 1)
            self.assertFalse(result['execution_enabled'])
            self.assertFalse(result['execution_started'])

    def test_runtime_rejects_missing_task_without_bootstrapping_new_database(self):
        import tempfile
        from pathlib import Path
        from host.clea_host.native_host_task_intake import NativeHostTaskIntakeRuntime

        with tempfile.TemporaryDirectory() as directory:
            runtime = NativeHostTaskIntakeRuntime(Path(directory) / 'state.sqlite3')
            result = runtime.inspect_powershell_execution_eligibility(
                task_id='clea-ps-host-missing',
                expected_task_digest='a' * 64,
                expected_script_sha256='b' * 64,
            )
            self.assertFalse(result['found'])
            self.assertEqual(result['code'], 'TASK_NOT_FOUND')


if __name__ == '__main__':
    unittest.main()