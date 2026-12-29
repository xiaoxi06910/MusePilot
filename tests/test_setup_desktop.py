"""No Codex executable, real project, or non-temporary writes."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
import uuid

import setup_desktop as setup


class DesktopSetupTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.project = dict(name="MUSE", id=str(uuid.uuid4()), roots=[])
        self.prefs = self.root / "settings.json"
        self.sidebar = self.root / "sidebar.json"
        self.desktop = self.root / "desktop.json"

    def configure(self, *projects, language="en"):
        rpc = Mock(return_value={"data": list(projects)})
        setup.configure(self.root, rpc, language)
        rpc.assert_called_once_with("project/list", limit=100, cursor=None)

    def test_create_and_repeat(self):
        rpc = Mock(side_effect=[{"data": []}, {"project": self.project | {
            "roots": [{"path": str(self.root / "MUSE")}]}}])
        setup.configure(self.root, rpc, "zh-CN")
        self.assertEqual([c.args[0] for c in rpc.call_args_list], ["project/list", "project/create"])
        settings = json.loads(self.prefs.read_text("utf-8"))
        self.assertTrue(settings["phone_only"])
        self.assertEqual(settings["language"], "zh-CN")
        policy = json.loads(self.desktop.read_text("utf-8"))
        self.assertEqual(policy, dict(workspace=str(self.root / "projects"), task_access="read-only"))
        self.assertFalse((self.root / "connected").exists())
        original = self.desktop.read_bytes(), self.sidebar.read_bytes()
        self.configure(self.project, language="en")
        self.assertEqual(original, (self.desktop.read_bytes(), self.sidebar.read_bytes()))
        self.assertEqual(json.loads(self.prefs.read_text("utf-8"))["language"], "en")

    def test_reuse_existing_root_and_settings(self):
        root = self.root / "another" / "Muse"
        root.mkdir(parents=True)
        project = self.project | dict(name="Muse", roots=[{"path": str(root)}])
        rpc = Mock(side_effect=[{"data": [], "nextCursor": "2"}, {"data": [project]}])
        saved = dict(language="zh-CN", muse="Editor", codex="Writer", preferences="short", phone_only=False)
        self.prefs.write_text(json.dumps(saved), encoding="utf-8")
        setup.configure(self.root, rpc)
        self.assertEqual(rpc.call_args.kwargs["cursor"], "2")
        self.assertEqual(json.loads(self.sidebar.read_text("utf-8"))["root"], str(root))
        self.assertEqual(json.loads(self.prefs.read_text("utf-8")), saved | {"phone_only": True})
        self.assertFalse((self.root / "MUSE").exists())

    def test_duplicate_or_incompatible_project(self):
        for projects in ([self.project, self.project | {"name": "Muse"}],
                         [self.project | {"roots": [{"path": str(self.root)}]}],
                         [self.project | {"roots": [{"path": "MUSE"}, {"path": "MUSE"}]}]):
            with self.assertRaises(ValueError):
                self.configure(*projects)
            self.assertFalse(self.desktop.exists() or self.sidebar.exists() or self.prefs.exists())

    def test_partial_or_full_access_never_overwritten(self):
        full = json.dumps(dict(workspace=str(self.root / "projects"), task_access="full"))
        self.desktop.write_text(full, encoding="utf-8")
        rpc = Mock()
        with self.assertRaisesRegex(ValueError, "Partial"):
            setup.configure(self.root, rpc)
        self.sidebar.write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Different desktop"):
            setup.configure(self.root, rpc)
        rpc.assert_not_called()
        self.assertEqual(self.desktop.read_text("utf-8"), full)
        self.assertEqual(self.sidebar.read_text("utf-8"), "{}")
        self.assertFalse(self.prefs.exists())

    def test_conflicting_binding(self):
        self.configure(self.project)
        before = self.sidebar.read_bytes()
        with self.assertRaisesRegex(ValueError, "Different sidebar"):
            self.configure(self.project | dict(id=str(uuid.uuid4())))
        self.assertEqual(before, self.sidebar.read_bytes())

    def test_no_discovery_of_unrelated_files(self):
        folder = self.root / "MUSE"
        folder.mkdir()
        (folder / "old.txt").write_text("keep", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "not empty"):
            self.configure()
        self.assertFalse(self.desktop.exists() or self.sidebar.exists())

    @unittest.skipUnless(os.name == "nt", "Windows receiver lock")
    def test_refuse_while_receiver_active(self):
        import msvcrt
        pilot = self.root / "MusePilot"
        pilot.mkdir()
        with patch.dict(os.environ, LOCALAPPDATA=str(self.root)), patch.object(setup, "app_server") as rpc:
            with (pilot / "session.lock").open("a+b") as f:
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                with self.assertRaisesRegex(ValueError, "receivers"):
                    setup.setup()
            rpc.assert_not_called()
            self.assertEqual([p.name for p in pilot.iterdir()], ["session.lock"])
