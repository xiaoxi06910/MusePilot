import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest

from engine import atomic, encode
from plugin_smoke import ROOT, TOOLS
import server


class DistributionTests(unittest.TestCase):
    def test_no_standalone_dashboard(self):
        for pattern in ("demo.py", "docs/*.html", "screenshots/*.png", "MusePilot-*.mp4",
                        "plugins/musepilot/**/*.html", "plugins/musepilot/scripts/demo.py",
                        "plugins/musepilot/scripts/report.py"):
            with self.subTest(pattern=pattern):
                self.assertEqual(list(ROOT.glob(pattern)), [])


@unittest.skipUnless(os.name == "nt", "Windows named receiver lock")
class PluginTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.clients = []
        self.calls = []
        self.addCleanup(self.shutdown)
        self.first = self.client()

    def client(self):
        client = server.Receiver(self.root)

        def offline(req, *args):
            self.calls.append(req["id"])
            return {"answer": "Four", "question": "",
                    "files": [{"name": "rows.csv", "content": 'A,B\n2,4\n'}]}

        client.engine.run = offline
        self.clients.append(client)
        return client

    def shutdown(self):
        for client in self.clients:
            client.close()

    def until(self, predicate):
        deadline = time.monotonic() + 7
        while time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(.08)
        self.fail("timed out waiting for receiver")

    def send(self, key):
        msg = dict(id=key, project="sample", original="</script><img src=x>", prompt="make a CSV",
                   mode="task", origin="phone")
        atomic(self.root / "mail" / f"send-{key}.json", encode(msg))

    def check_delivery(self, client, key):
        # The file is published before the owner commits completion to the journal.
        path = self.root / "deliveries" / key / "rows.csv"
        self.until(lambda: path.is_file() and client.call("history", {"id": key})["status"] == "completed")
        self.assertEqual(path.read_text(encoding="utf-8-sig"), "A,B\n2,4\n")

    def test_two_sessions_and_handover(self):
        b = self.client()
        self.assertFalse(self.first.call("status", {})["enabled"])
        self.first.call("connect", {})
        b.call("connect", {})
        self.assertNotEqual(bool(self.first.lock), bool(b.lock))
        self.send("sample123")
        self.check_delivery(b, "sample123")
        self.assertEqual(self.calls, ["sample123"])
        owner = next(c for c in self.clients if c.lock)
        owner.close()
        self.clients.remove(owner)
        survivor, = self.clients
        self.until(lambda: survivor.lock)
        self.send("sample456")
        self.check_delivery(survivor, "sample456")
        self.assertEqual(self.calls, ["sample123", "sample456"])

    def test_removed_tool_cannot_create_a_page(self):
        tools = server.handle(self.first, {"method": "tools/list"})["tools"]
        self.assertCountEqual([tool["name"] for tool in tools], TOOLS)
        call = {"method": "tools/call", "params": {"name": "report", "arguments": {}}}
        self.assertTrue(server.handle(self.first, call)["isError"])
        self.assertFalse((self.root / "report.html").exists())

    def test_board_and_history_leave_existing_snapshot_untouched(self):
        old = self.root / "report.html"
        old.write_bytes(b"archived snapshot")
        self.first.call("connect", {})
        self.assertEqual(old.read_bytes(), b"archived snapshot")
        self.send("example1")
        reply = self.root / "mail" / "reply-example1.json"
        self.until(lambda: reply.exists() and json.loads(reply.read_text(encoding="utf-8"))["status"] == "completed")
        token = json.loads(reply.read_text(encoding="utf-8"))["token"]
        self.assertEqual(old.read_bytes(), b"archived snapshot")
        atomic(self.root / "mail" / "ack-example1.json",
               encode(dict(id="example1", token=token, receipt="accepted", review="Checked table")))
        self.until(lambda: self.first.call("board", {})["tasks"][0]["receipt"] == "accepted")
        summary, = self.first.call("board", {})["tasks"]
        self.assertEqual(summary["file_count"], 1)
        self.assertFalse(summary["text_result"])
        self.assertNotIn("original", summary)
        task = self.first.call("history", {"id": summary["id"]})
        self.assertEqual(task["original"], "</script><img src=x>")
        self.assertEqual(task["prompt"], "make a CSV")
        self.assertEqual(task["answer"], "Four")
        self.assertEqual(task["review"], "Checked table")
        self.assertNotIn("token", task)
        self.assertEqual(task["files"], ["rows.csv"])
        table = Path(task["delivery_folder"]) / "rows.csv"
        self.assertEqual(table.read_text(encoding="utf-8-sig"), "A,B\n2,4\n")
        self.assertEqual(old.read_bytes(), b"archived snapshot")

    def test_invalid_tool_input(self):
        for name, args in [("history", {"id": "../escape"}), ("pause", {"paused": 1}),
                           ("settings", {"admin": True}), ("settings", {"preferences": []}),
                           ("history", {"limit": 0}), ("history", {"limit": True}),
                           ("board", {"offset": -1}), ("board", {"limit": 101}),
                           ("connect", {"command": "no"})]:
            with self.subTest(name=name):
                response = server.handle(self.first, {"method": "tools/call", "params": {"name": name, "arguments": args}})
                self.assertTrue(response["isError"])
        self.assertFalse(self.calls)

    def test_board_and_receiver_version(self):
        self.first.call("connect", {})
        self.send("sample1")
        self.send("sample2")
        self.until(lambda: self.first.status()["completed_without_receipt"] == 2)
        a=self.first.call("board",{"limit":1})
        b=self.first.call("board",{"limit":1,"offset":a["next_offset"]})
        self.assertEqual(a["counts"]["files"],2)
        self.assertNotEqual(a["tasks"][0]["id"],b["tasks"][0]["id"])
        self.assertIsNone(b["next_offset"])
        self.assertEqual(self.first.status()["receiver_version"],server.VERSION)
        self.assertEqual(self.first.status()["task_access"],"isolated")

    def test_space_opt_in_is_seen_across_sessions_without_a_new_job(self):
        self.first.call("connect", {})
        second = self.client()
        self.assertFalse(second.call("status", {})["receiver_space_sync"])
        for enabled in (True, False):
            second.call("settings", {"space_sync": enabled})
            self.until(lambda: self.first.status()["receiver_space_sync"] is enabled)
            state = second.call("status", {})
            self.assertIs(state["space_sync"], enabled)
            self.assertIs(state["receiver_space_sync"], enabled)
            self.assertEqual(state["tasks"], 0)
        self.assertFalse(self.calls)

    def test_queue_and_cancel_from_second_session(self):
        self.first.call("connect", {})
        second = self.client()
        second.call("pause", {"paused": True})
        self.send("demo456")
        self.until(lambda: self.first.status()["queued"] == 1)
        result = second.call("cancel", {"id": "demo456"})
        self.assertFalse(result["confirmed"])
        self.until(lambda: second.call("history", {"id": "demo456"})["status"] == "cancelled")
        second.call("pause", {"paused": False})
        self.assertFalse(self.calls)
