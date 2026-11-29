from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class WindowsLauncherTests(unittest.TestCase):
    def test_vbs_launcher_runs_the_bootstrap_hidden(self):
        source = (PROJECT_ROOT / "START CHERNOZEM FORGE.vbs").read_text(encoding="ascii")
        self.assertIn("shell.Run", source)
        self.assertIn(", 0, True)", source)
        self.assertIn("run_windows_silent.bat", source)

    def test_silent_bootstrap_uses_pythonw_and_sets_source_path(self):
        source = (PROJECT_ROOT / "run_windows_silent.bat").read_text(encoding="ascii")
        self.assertIn("py -3 -m venv .venv", source)
        self.assertIn("sys.version_info >= (3, 11)", source)
        self.assertIn("pip install --disable-pip-version-check -r requirements.txt", source)
        self.assertIn("set \"PYTHONPATH=%~dp0src\"", source)
        self.assertIn("pythonw.exe", source)

    def test_packaged_executable_is_windowed(self):
        source = (PROJECT_ROOT / "CHERNOZEM FORGE.spec").read_text(encoding="utf-8")
        self.assertIn("console=False", source)


    def test_application_icon_is_resolved_for_frozen_layouts_and_fallbacks(self):
        app_source = (PROJECT_ROOT / "src" / "chernozem_forge" / "app.py").read_text(encoding="utf-8")
        spec_source = (PROJECT_ROOT / "CHERNOZEM FORGE.spec").read_text(encoding="utf-8")
        icon = PROJECT_ROOT / "src" / "chernozem_forge" / "resources" / "app_icon.ico"
        self.assertTrue(icon.is_file())
        self.assertIn("def _resolve_application_icon() -> QIcon", app_source)
        self.assertIn('executable_dir / "CHERNOZEM FORGE.ico"', app_source)
        self.assertIn('root / "chernozem_forge" / "resources" / "app_icon.ico"', app_source)
        self.assertIn("app.setWindowIcon(application_icon)", app_source)
        self.assertIn("window.setWindowIcon(application_icon)", app_source)
        self.assertIn("icon=str(app_icon.resolve())", spec_source)

    def test_instructions_document_no_console_startup(self):
        readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
        guide = (PROJECT_ROOT / "docs" / "USER_GUIDE_RU.md").read_text(encoding="utf-8")
        self.assertIn("START CHERNOZEM FORGE.vbs", readme)
        self.assertIn("START CHERNOZEM FORGE.vbs", guide)
        self.assertIn("33 locale variants", readme)


if __name__ == "__main__":
    unittest.main()
