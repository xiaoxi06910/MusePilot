"""Private Space packets and simulated read-backs. No Muse client, model or real mailbox."""
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest

from engine import Engine, atomic, encode


class SpaceSyncTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.calls = []
        self.result = dict(answer="果园周日九点开放 🌿\n", question="", files=[])
        self.started, self.release = threading.Event(), threading.Event()
        self.release.set()
        self.boot()

    def boot(self):
        def run(req, cwd, cancel, progress):
            self.calls.append(req["id"])
            progress("turn", thread_id="internal-thread", turn_id="internal-turn")
            progress("working", activity="fileChange")
            self.started.set()
            self.release.wait(5)
            return self.result

        self.app = Engine(self.root, run)
        self.app.start()
        self.app.closing.set()
        self.app.loop.join()
        self.app.closing.clear()  # Drive each receiver tick explicitly.
        self.mail = self.app.mail

    def tearDown(self):
        self.release.set()
        self.app.close()

    def read(self, name):
        return json.loads((self.mail / (name + ".json")).read_text(encoding="utf-8"))

    def settle(self):
        with self.app.guard:
            workers = [v[1] for v in self.app.active.values()]
        for worker in workers:
            worker.join(2)
            self.assertFalse(worker.is_alive())
        self.app._tick()

    def put(self, name, obj):
        path = self.mail / (name + ".json")
        atomic(path, encode(obj))
        os.utime(path, (1, 1))  # File is complete, including deliberately invalid reports.
        self.app.seen.pop(path.name, None)
        self.app._tick()
        if self.release.is_set():
            self.settle()

    def send(self, key="sample1", **options):
        self.put("send-" + key, dict(id=key, original="  果园通知\n", prompt="保留完整提示词",
                                     project="果园", mode="task", origin="phone") | options)

    def synced(self, packet, **changes):
        data = dict(id=packet["id"], version=packet["version"], stage=packet["status"],
                    prompt_chars=len(packet["prompt"]), answer_chars=len(packet["answer"]),
                    files=[f["name"] for f in packet["files"] if "content" in f])
        self.put("synced-sample1", data | changes)
        return self.read("reply-sample1")["space"]["state"]

    def test_opt_in_only_applies_to_new_phone_jobs(self):
        self.send("before1")
        self.assertFalse(self.read("index")["space_sync"])
        self.assertFalse(list(self.mail.glob("space-*.json")))
        self.app.configure(space_sync=True)
        self.send("private1", no_space=True)
        self.send("nonphone", origin="computer")
        self.send("unknown1", origin="unknown")
        self.send("normal1")
        self.app.close()
        self.boot()
        self.app._tick()
        self.assertTrue(self.read("index")["space_sync"])
        self.assertEqual(list(self.mail.glob("space-*.json")), [self.mail / "space-normal1.json"])
        self.assertEqual(self.calls, ["before1", "private1", "nonphone", "unknown1", "normal1"])
        self.assertEqual(self.read("space-normal1")["answer"], self.result["answer"])
        self.assertEqual(self.read("board")["counts"]["text_results"], 5)

    def test_stages_use_accepted_prompt_and_real_text_output(self):
        self.app.configure(space_sync=True, preferences="private-preferences")
        self.app.pause()
        suffix = "\n保留末尾空格  "
        prompt = "  原样 🌿\n".ljust(12000 - len(suffix), "长") + suffix
        content = "开放时间\n09:00 🌿\n"
        self.result["files"] = [dict(name="通知.txt", content=content)]
        self.send(prompt=prompt, files=[dict(name="input.txt", content="private-input")])
        first = self.read("space-sample1")
        self.assertEqual((first["version"], first["status"], first["original"], first["prompt"]),
                         (1, "queued", "  果园通知\n", prompt))
        self.assertEqual(self.synced(first), "reported")
        self.release.clear()
        self.app.resume()
        self.app._tick()
        self.assertTrue(self.started.wait(2))
        self.app._tick()
        running = self.read("space-sample1")
        self.assertEqual(running["status"], "running")
        self.assertIn("working", [ev["code"] for ev in running["events"]])
        self.assertEqual(self.read("reply-sample1")["space"]["state"], "pending")
        self.assertEqual(self.synced(running), "reported")
        when = self.read("reply-sample1")["space"]["running_observed_at"]
        self.release.set()
        self.settle()
        final = self.read("space-sample1")
        self.assertEqual(final["status"], "completed")
        self.assertEqual(self.read("reply-sample1")["space"]["running_observed_at"], when)
        self.assertEqual(self.read("index")["recent"][0]["space_state"], "pending")
        self.assertGreater(final["version"], running["version"])
        self.assertEqual([e["seq"] for e in final["events"]], list(range(1, final["version"] + 1)))
        self.assertEqual(final["events"][:running["version"]], running["events"])
        self.assertEqual(final["answer"], self.result["answer"])
        self.assertEqual(final["files"], [dict(name="通知.txt", content=content, bytes=len(content.encode()))])
        for value in ("private-input", "private-preferences", "internal-thread", "internal-turn",
                      self.read("reply-sample1")["token"]):
            self.assertNotIn(value, encode(final))
        self.send(prompt="changed after acceptance")
        (self.mail / "space-sample1.json").unlink()
        self.app._beat = 0
        self.app._tick()
        self.assertEqual(self.read("space-sample1"), final)
        self.assertEqual(self.calls, ["sample1"])

    def test_sensitive_values_are_not_in_space_packet(self):
        self.app.configure(space_sync=True)
        self.result.update(answer="密码：PRIVATE_VALUE",
                           files=[dict(name="note.txt", content="api_key=DO_NOT_COPY"),
                                  dict(name="settings.json", content="PRIVATE_CONFIG")])
        self.send(original="C:\\Private\\example.txt", prompt="Bearer NON_PUBLIC_ARGUMENT")
        packet = self.read("space-sample1")
        for key in ("original", "prompt", "answer", "file:note.txt", "file"):
            self.assertIn(key, packet["withheld"])
        for value in ("Private", "NON_PUBLIC_ARGUMENT", "PRIVATE_VALUE", "DO_NOT_COPY", "PRIVATE_CONFIG"):
            self.assertNotIn(value, encode(packet))
        self.assertTrue(packet["files"][0]["withheld"])
        self.assertEqual(self.synced(packet), "partial")

    def test_public_link_text_and_disabled_export(self):
        self.app.configure(space_sync=True)
        prompt = "请核实 https://example.org/notice 信息。"
        self.send(prompt=prompt)
        packet = self.read("space-sample1")
        self.assertEqual(packet["prompt"], prompt)
        self.app.configure(space_sync=False)
        self.send("sample2")
        self.assertFalse(self.read("index")["space_sync"])
        self.assertFalse((self.mail / "space-sample2.json").exists())
        self.assertEqual(packet, self.read("space-sample1"))

    def test_local_metadata_cannot_be_claimed_as_uploaded_content(self):
        self.app.configure(space_sync=True)
        self.result["local_files"] = [dict(name="查阅.pdf", bytes=45)]
        self.send()
        packet = self.read("space-sample1")
        self.assertEqual(packet["files"], [dict(name="查阅.pdf", bytes=45, local_only=True)])
        self.assertEqual(self.read("board")["counts"]["text_results"], 0)
        self.assertEqual(self.synced(packet), "partial")
        self.assertEqual(self.synced(packet, files=["查阅.pdf"]), "partial")
        self.assertTrue((self.mail / "synced-error-sample1.json").exists())

    def test_readback_is_versioned_separate_from_acceptance_and_idempotent(self):
        self.app.configure(space_sync=True)
        self.result["files"] = [dict(name="notice.txt", content="09:00")]
        self.send()
        packet = self.read("space-sample1")
        error = self.mail / "synced-error-sample1.json"
        path = self.mail / "space-sample1.json"
        os.utime(path, (1, 1))
        stamp = path.stat().st_mtime_ns
        self.assertEqual(self.synced(packet, version=packet["version"] - 1), "pending")
        self.assertFalse(error.exists())
        for bad in (dict(id="sample2"), dict(version=packet["version"] + 1), dict(stage="running"),
                    dict(prompt_chars=0), dict(answer_chars=True), dict(files=["wrong.txt"]),
                    dict(files=["notice.txt", "notice.txt"]), dict(token="fake")):
            with self.subTest(bad=bad):
                self.assertEqual(self.synced(packet, **bad), "pending")
                self.assertTrue(error.exists())
        self.assertEqual(self.synced(packet, files=[]), "partial")
        self.assertFalse(error.exists())
        self.assertEqual(self.synced(packet), "reported")
        reply = self.read("reply-sample1")
        self.assertEqual(reply["receipt"], "")
        self.assertEqual(self.synced(packet), "reported")
        self.assertEqual(self.read("space-sample1"), packet)
        self.assertEqual(path.stat().st_mtime_ns, stamp)  # Read-back must not wake a file watcher.
        self.put("ack-sample1", dict(id="sample1", receipt="accepted", token=reply["token"], review="Checked"))
        accepted = self.read("space-sample1")
        self.assertEqual(accepted["receipt"], "accepted")
        self.assertEqual(accepted["version"], packet["version"] + 1)
        self.assertEqual(self.synced(packet), "pending")
        self.assertEqual(self.synced(accepted), "reported")
        self.assertEqual(self.read("space-sample1"), accepted)
        self.assertEqual(self.calls, ["sample1"])
