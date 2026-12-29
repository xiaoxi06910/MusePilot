import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import time
import unittest

from engine import atomic, encode
import server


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

    def test_two_sessions_and_handover(self):
        b = self.client()
        self.assertFalse(self.first.call("status", {})["enabled"])
        self.first.call("connect", {})
        b.call("connect", {})
        self.assertNotEqual(bool(self.first.lock), bool(b.lock))
        self.send("sample123")
        self.until(lambda: (self.root / "deliveries/sample123/rows.csv").exists())
        self.assertEqual(self.calls, ["sample123"])
        self.assertEqual(b.call("history", {"id": "sample123"})["status"], "completed")
        owner = next(c for c in self.clients if c.lock)
        owner.close()
        self.clients.remove(owner)
        survivor, = self.clients
        self.until(lambda: survivor.lock)
        self.send("sample456")
        self.until(lambda: (self.root / "deliveries/sample456/rows.csv").exists())
        self.assertEqual(self.calls, ["sample123", "sample456"])

    def test_report_escaped_and_live_updates(self):
        self.first.call("connect", {})
        path = Path(self.first.call("report", {})["file"])
        self.send("example1")
        def rendered():
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("</script><img src=x>", text)
            return "rows.csv" in text
        self.until(rendered)
        text = path.read_text(encoding="utf-8")
        payload = json.loads(re.search(r'id="records">(.*?)</script>', text).group(1))
        self.assertFalse(payload["demo"])
        self.assertEqual(payload["tasks"][0]["original"], "</script><img src=x>")
        self.assertNotIn("token", payload["tasks"][0])
        self.assertEqual(payload["tasks"][0]["previews"]["rows.csv"], "A,B\n2,4\n")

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
