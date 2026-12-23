import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class NativeHostPython312InstallerTests(unittest.TestCase):
    def setUp(self):
        self.installer = (ROOT / "host" / "install_native_host.ps1").read_text(encoding="utf-8")
        self.launcher = (ROOT / "host" / "clea_native_host.cmd").read_text(encoding="utf-8")
        self.documentation = (
            ROOT / "docs" / "M2.4.3-NATIVE-MESSAGING-INTEGRATION.md"
        ).read_text(encoding="utf-8")

    def test_runtime_launcher_is_pinned_to_python_312(self):
        self.assertIn("py -3.12", self.launcher)
        self.assertNotIn("py -3 ", self.launcher)

    def test_installer_invokes_python_312_and_checks_exit_code_and_version(self):
        self.assertIn("$pythonLauncher.Source -3.12 --version", self.installer)
        self.assertIn("$pythonVersionExitCode -ne 0", self.installer)
        self.assertIn(r"^Python 3\.12(?:\.\d+)?(?:\s|$)", self.installer)

    def test_python_validation_precedes_every_installation_write(self):
        validation = self.installer.index("if ($pythonVersionExitCode -ne 0")
        writes = [
            self.installer.index("Set-Content -LiteralPath $launcher"),
            self.installer.index("[System.IO.File]::WriteAllText"),
            self.installer.index('New-Item -Path $registryPath'),
            self.installer.index('Set-Item -Path $registryPath'),
        ]
        self.assertTrue(all(validation < write for write in writes))

    def test_generated_launcher_is_also_pinned_to_python_312(self):
        self.assertIn("py -3.12", self.installer)
        self.assertNotIn("py -3 ", self.installer)

    def test_documentation_states_the_exact_runtime_requirement(self):
        self.assertIn("Python 3.12", self.documentation)
        self.assertIn("py -3.12 --version", self.documentation)
        self.assertIn("不会生成启动器", self.documentation)


if __name__ == "__main__":
    unittest.main()
