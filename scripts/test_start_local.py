"""Run with backend/.venv/Scripts/python -m unittest scripts.test_start_local."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import start_local as launcher


class LauncherTests(TestCase):
    def test_missing_current_and_outdated_build(self):
        with TemporaryDirectory() as directory:
            frontend = Path(directory)
            self.assertTrue(launcher.needs_build(frontend))
            marker = frontend / ".next/BUILD_ID"
            marker.parent.mkdir()
            marker.touch()
            self.assertFalse(launcher.needs_build(frontend))
            page = frontend / "src/page.tsx"
            page.parent.mkdir()
            page.touch()
            launcher.os.utime(marker, (1000000000, 1000000000))
            self.assertTrue(launcher.needs_build(frontend))

    @patch.object(launcher, "ready", return_value=True)
    @patch.object(launcher, "listening", return_value=True)
    @patch.object(launcher.subprocess, "Popen")
    def test_reuses_existing_service(self, spawn, listening, ready):
        launcher.ensure(8000, "backend", [], [])
        ready.assert_called_once_with(8000)
        spawn.assert_not_called()

    @patch.object(launcher.time, "monotonic", side_effect=[0, 1, 30])
    @patch.object(launcher.time, "sleep")
    @patch.object(launcher, "ready", return_value=False)
    @patch.object(launcher, "listening", return_value=True)
    @patch.object(launcher.subprocess, "Popen")
    def test_unrelated_listener_blocks_start(self, spawn, *_):
        with self.assertRaisesRegex(RuntimeError, "unavailable on port 3000"):
            launcher.ensure(3000, "frontend", [], [])
        spawn.assert_not_called()
