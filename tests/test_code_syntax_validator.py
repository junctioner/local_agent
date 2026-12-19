import json
import shutil
import unittest
from unittest.mock import patch

from host.clea_host.code_syntax_validator import (
    MAX_SOURCE_CHARS,
    validate_code_syntax,
    validate_javascript,
    validate_powershell,
    validate_python,
)


class PythonAstValidationTests(unittest.TestCase):
    def test_valid_python_source_reports_ast_structure(self):
        result = validate_python(
            "import os\n"
            "class Worker:\n"
            "    async def run(self):\n"
            "        return os.getcwd()\n"
            "def helper():\n"
            "    return 1\n"
        )
        self.assertTrue(result["available"])
        self.assertTrue(result["syntax_valid"])
        self.assertEqual(result["parser"], "python_ast")
        self.assertEqual(result["structure"], {
            "imports": 1, "functions": 2, "classes": 1,
        })
        self.assertFalse(result["execution_performed"])

    def test_invalid_python_source_returns_location_without_execution(self):
        result = validate_python("def broken(:\n    pass\n")
        self.assertFalse(result["syntax_valid"])
        self.assertEqual(result["error_count"], 1)
        self.assertIsNotNone(result["errors"][0]["line"])
        self.assertFalse(result["execution_performed"])

    def test_python_source_is_parsed_but_never_executed(self):
        marker = "CLEA_VALIDATOR_SHOULD_NOT_RUN"
        result = validate_python(
            "raise RuntimeError('" + marker + "')\n"
            "open('should-not-be-created.txt', 'w').write('bad')\n"
        )
        self.assertTrue(result["syntax_valid"])
        self.assertFalse(result["execution_performed"])

    def test_source_size_limit_is_enforced(self):
        result = validate_python("x" * (MAX_SOURCE_CHARS + 1))
        self.assertEqual(result["error"], "SOURCE_TOO_LARGE")
        self.assertFalse(result["execution_performed"])

    def test_dispatch_rejects_unsupported_languages(self):
        result = validate_code_syntax("ruby", "puts 1")
        self.assertFalse(result["available"])
        self.assertIsNone(result["syntax_valid"])
        self.assertEqual(result["error"], "LANGUAGE_NOT_SUPPORTED")


class PowerShellParserValidationTests(unittest.TestCase):
    def test_parser_unavailable_is_not_reported_as_syntax_success(self):
        with patch("host.clea_host.code_syntax_validator.shutil.which", return_value=None):
            result = validate_powershell("Get-Location")
        self.assertFalse(result["available"])
        self.assertIsNone(result["syntax_valid"])
        self.assertEqual(result["error"], "POWERSHELL_PARSER_UNAVAILABLE")
        self.assertFalse(result["execution_performed"])

    def test_fixed_parser_receives_source_on_stdin_and_reports_errors(self):
        fake_output = {
            "syntax_valid": False,
            "error_count": 1,
            "token_count": 4,
            "errors": [{"message": "Unexpected token", "line": 2, "column": 3}],
        }
        class Completed:
            returncode = 0
            stdout = json.dumps(fake_output).encode("utf-8")
            stderr = b""

        with patch("host.clea_host.code_syntax_validator.shutil.which", return_value="pwsh"), \
             patch("host.clea_host.code_syntax_validator.subprocess.run", return_value=Completed()) as run:
            result = validate_powershell("Write-Output 'hello'")

        self.assertFalse(result["syntax_valid"])
        self.assertEqual(result["error_count"], 1)
        self.assertEqual(result["errors"][0]["line"], 2)
        self.assertFalse(result["execution_performed"])
        args, kwargs = run.call_args
        self.assertIn("-EncodedCommand", args[0])
        self.assertEqual(kwargs["input"], b"Write-Output 'hello'")

    def test_parser_timeout_is_reported_as_unknown(self):
        import subprocess
        with patch("host.clea_host.code_syntax_validator.shutil.which", return_value="pwsh"), \
             patch("host.clea_host.code_syntax_validator.subprocess.run",
                   side_effect=subprocess.TimeoutExpired("pwsh", 5)):
            result = validate_powershell("Get-Location")
        self.assertIsNone(result["syntax_valid"])
        self.assertEqual(result["error"], "PARSER_TIMEOUT")
        self.assertFalse(result["execution_performed"])


    @unittest.skipUnless(
        shutil.which("pwsh") or shutil.which("powershell.exe") or shutil.which("powershell"),
        "PowerShell parser is not installed on this runner",
    )
    def test_real_powershell_parser_accepts_and_rejects_source_without_execution(self):
        valid = validate_powershell("function Get-Thing { param($Name) Get-Item $Name }")
        invalid = validate_powershell("function {")
        self.assertTrue(valid["available"])
        self.assertTrue(valid["syntax_valid"])
        self.assertFalse(valid["execution_performed"])
        self.assertTrue(invalid["available"])
        self.assertFalse(invalid["syntax_valid"])
        self.assertGreater(invalid["error_count"], 0)
        self.assertFalse(invalid["execution_performed"])


class JavaScriptSyntaxValidationTests(unittest.TestCase):
    def test_node_parser_unavailable_is_unknown(self):
        with patch("host.clea_host.code_syntax_validator.shutil.which", return_value=None):
            result = validate_javascript("const value = 1;")
        self.assertFalse(result["available"])
        self.assertIsNone(result["syntax_valid"])
        self.assertEqual(result["error"], "NODE_PARSER_UNAVAILABLE")
        self.assertFalse(result["execution_performed"])

    def test_valid_javascript_uses_node_check_and_stdin(self):
        class Completed:
            returncode = 0
            stdout = b""
            stderr = b""

        source = "export const answer = await Promise.resolve(42);"
        with (
            patch("host.clea_host.code_syntax_validator.shutil.which", return_value="node"),
            patch("host.clea_host.code_syntax_validator.subprocess.run", return_value=Completed()) as run,
        ):
            result = validate_javascript(source)

        self.assertTrue(result["available"])
        self.assertTrue(result["syntax_valid"])
        self.assertEqual(result["parser"], "node_check")
        self.assertFalse(result["execution_performed"])
        args, kwargs = run.call_args
        self.assertIn("--check", args[0])
        self.assertIn("--input-type=module", args[0])
        self.assertEqual(kwargs["input"], source.encode("utf-8"))
        self.assertNotIn("NODE_OPTIONS", kwargs["env"])
        self.assertNotIn("NODE_PATH", kwargs["env"])

    def test_invalid_javascript_returns_parser_diagnostic(self):
        class Completed:
            returncode = 1
            stdout = b""
        with (
            patch("host.clea_host.code_syntax_validator.shutil.which", return_value="node"),
            patch("host.clea_host.code_syntax_validator.subprocess.run", return_value=Completed()),
        ):
        with patch("host.clea_host.code_syntax_validator.shutil.which", return_value="node"), \\
             patch("host.clea_host.code_syntax_validator.subprocess.run", return_value=Completed()):
            result = validate_javascript("const = ;")

        self.assertFalse(result["syntax_valid"])
        self.assertEqual(result["error_count"], 1)
        self.assertIn("SyntaxError", result["diagnostic"])
        with (
            patch("host.clea_host.code_syntax_validator.shutil.which", return_value="node"),
            patch("host.clea_host.code_syntax_validator.subprocess.run",
                  side_effect=subprocess.TimeoutExpired("node", 5)),
        ):
        import subprocess
        with patch("host.clea_host.code_syntax_validator.shutil.which", return_value="node"), \\
             patch("host.clea_host.code_syntax_validator.subprocess.run",
                   side_effect=subprocess.TimeoutExpired("node", 5)):
            result = validate_javascript("const value = 1;")
        self.assertIsNone(result["syntax_valid"])
        self.assertEqual(result["error"], "PARSER_TIMEOUT")
        self.assertFalse(result["execution_performed"])

    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed on this runner")
    def test_real_node_parser_checks_without_running_source(self):
        valid = validate_javascript("export const value = await Promise.resolve(1);")
        invalid = validate_javascript("const value = ;")
        self.assertTrue(valid["syntax_valid"])
        self.assertFalse(valid["execution_performed"])
        self.assertFalse(invalid["syntax_valid"])
        self.assertFalse(invalid["execution_performed"])


if __name__ == "__main__":
    unittest.main()
