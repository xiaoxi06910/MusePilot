"""Exercise the mailbox in isolation and mock all external programs."""

from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import diagnostics as d


def result(text, code=0):
    return subprocess.CompletedProcess([], code, text.encode("ascii"))


class DiagnosticsTests(unittest.TestCase):
    def test_local_protocol_without_model(self):
        with TemporaryDirectory() as tmp, patch.object(d.subprocess, "Popen") as popen:
            self.assertTrue(d._loopback(Path(tmp)))
            popen.assert_not_called()

    def test_versions_and_login_never_expose_paths_or_login_output(self):
        responses = [result("7.19.0.0 Ok"), result("codex-cli 0.180.0-alpha.5.1"), result("private")]
        with patch.dict(d.os.environ, {"SystemRoot": "private"}), \
                patch.object(d.codex_io, "_exe", return_value="private"), \
                patch.object(d, "_command", side_effect=responses) as command, \
                patch.object(d.codex_io, "probe") as probe, patch.object(d, "_loopback", return_value=True):
            rows = d.check("en")
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(level == "ok" for _, level, _ in rows))
        self.assertNotIn("private", str(rows))
        self.assertIn("No live Muse", str(rows))
        command.assert_called_with("private", "login", "status", capture=False)
        probe.assert_called_once()

    def test_missing_programs_and_unsafe_output(self):
        for version in ("codex-cli 1.2.3 private", "private"):
            with patch.dict(d.os.environ, {"SystemRoot": "private"}), \
                    patch.object(d.codex_io, "_exe", return_value="private"), \
                    patch.object(d, "_command", side_effect=[result("private"), result(version)]), \
                    patch.object(d.codex_io, "probe") as probe, \
                    patch.object(d, "_loopback", side_effect=OSError("private")):
                rows = d.check()
                self.assertNotIn("private", str(rows))
                self.assertEqual([level for _, level, _ in rows], ["warn", "error", "error"])
                probe.assert_not_called()

    def test_probe_failure_is_actionable_but_local_simulation_still_runs(self):
        with patch.object(d, "_muse_version", return_value=None), \
                patch.object(d.codex_io, "_exe", return_value="private"), \
                patch.object(d, "_command", side_effect=[result("codex-cli 1.2.3"), result("private", 1)]), \
                patch.object(d.codex_io, "probe", side_effect=RuntimeError("private")), \
                patch.object(d, "_loopback", return_value=True):
            rows = d.check()
        self.assertNotIn("private", str(rows))
        self.assertEqual([level for _, level, _ in rows], ["warn", "ok", "warn", "error", "ok"])
