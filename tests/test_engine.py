"""Offline regression checks. No account, models or existing mailbox needed."""
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import codex_io
import engine


def answer(text="已复核", files=None):
    return dict(answer=text, question="", files=files or [])


class Mailbox(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.calls = []
        self.work = lambda req, cancel: answer()
        self.boot()

    def boot(self):
        def fake(req, cwd, cancel, progress):
            self.calls.append(req)
            progress("turn", thread_id="private", turn_id="private")
            return self.work(req, cancel)
        self.app = engine.Engine(self.root, fake)
        self.app.start()
        self.app.closing.set()
        self.app.loop.join()
        self.app.closing.clear()  # Advance ticks explicitly to test exact event ordering.
        self.mail = self.app.mail

    def tearDown(self):
        self.app.close()
        self.temp.cleanup()

    def event(self, kind, key, **kwargs):
        path = self.mail / f"{kind}-{key}.json"
        engine.atomic(path, engine.encode(dict(id=key, **kwargs)))
        os.utime(path, (1, 1))
        self.app.seen.pop(path.name, None)

    def send(self, key="sample1", project="甲", mode="discuss", **kwargs):
        self.event("send", key, project=project, mode=mode, original="请看一下", **kwargs)

    def reply(self, key="sample1"):
        return json.loads((self.mail / f"reply-{key}.json").read_text(encoding="utf-8"))

    def run_tasks(self):
        self.app._tick()
        with self.app.guard:
            threads = list(self.app.active.values())
        for _, worker, _ in threads:
            worker.join(2)
            self.assertFalse(worker.is_alive())
        self.app._tick()

    def test_duplicate_and_changed_payload_survive_reboot(self):
        self.send()
        self.run_tasks()
        self.assertNotIn("thread_id", self.reply())
        self.send()
        self.run_tasks()
        self.send(project="乙")
        self.run_tasks()
        self.assertTrue((self.mail / "error-sample1.json").exists())
        self.app.close()
        self.boot()
        self.run_tasks()
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.reply()["project"], "甲")

    def test_early_cancel_before_task_and_reboot(self):
        self.event("cancel", "sample1")
        self.app._tick()
        (self.mail / "cancel-sample1.json").unlink()
        self.app.close()
        self.boot()
        self.send()
        self.run_tasks()
        self.assertEqual(self.reply()["status"], "cancelled")
        self.assertFalse(self.calls)

    def test_origin_filter_is_persistent_and_never_replays(self):
        self.app.configure(phone_only=True)
        for key, origin in (("sample1", "computer"), ("sample2", "unknown"), ("sample3", "phone")):
            self.send(key, origin=origin)
        self.run_tasks()
        self.assertEqual([r["id"] for r in self.calls], ["sample3"])
        self.assertEqual(self.reply("sample3")["origin"], "phone")
        self.assertEqual(self.reply("sample1")["status"], "cancelled")
        self.assertEqual(self.reply("sample2")["status"], "cancelled")
        self.app.close()
        self.boot()
        self.assertTrue(self.app.settings["phone_only"])
        self.app.configure(phone_only=False)
        self.run_tasks()
        self.assertEqual(len(self.calls), 1)

    def test_new_filter_applies_to_queue_and_invalid_label(self):
        self.app.pause()
        self.send(origin="computer")
        self.send("sample2", origin="self-approved")
        self.run_tasks()
        self.app.configure(phone_only=True)
        self.app.resume()
        self.run_tasks()
        self.assertFalse(self.calls)
        self.assertTrue((self.mail / "error-sample2.json").exists())
        self.assertEqual(self.reply()["status"], "cancelled")

    def test_log_and_attachment_preview(self):
        self.work = lambda *_: answer(files=[dict(name="对照.csv", content="名称,件数\nA,4")])
        self.send(mode="task", prompt="保留一份表格")
        self.run_tasks()
        self.event("ack", "sample1", token=self.reply()["token"], receipt="accepted", review="核验通过")
        self.run_tasks()
        task, = self.app.snapshot()
        self.assertEqual(task["prompt"], "保留一份表格")
        self.assertNotIn("token", task)
        self.assertEqual([e["code"] for e in task["events"]],
                         ["queued", "connecting", "turn", "completed", "accepted"])
        self.assertEqual(self.app.preview("sample1", "对照.csv"), "名称,件数\nA,4")
        with self.assertRaises(ValueError):
            self.app.preview("sample1", "../../settings.json")
        self.app.close()
        self.boot()
        self.assertEqual(self.app.snapshot(), [task])

    def test_language_and_preferences(self):
        self.app.configure(language="en", muse="Rain", codex="Builder", preferences="short answers")
        text = (self.mail / "START.txt").read_text(encoding="utf-8")
        self.assertTrue(all(word in text for word in ("Rain", "Builder", str(self.mail))))
        self.assertNotIn("short answers", text)
        self.assertNotIn("{{", text)
        self.send()
        self.run_tasks()
        self.assertEqual(self.calls[0]["language"], "en")
        self.assertEqual(self.calls[0]["preferences"], "short answers")
        with self.assertRaises(ValueError):
            self.app.configure(muse="two\nlines")
        self.assertEqual(self.app.settings["muse"], "Rain")

    def test_duplicate_progress_is_collapsed(self):
        def fake(req, cwd, cancel, progress):
            for _ in range(20):
                progress("working")
            return answer()
        self.app.run = fake
        self.send()
        self.run_tasks()
        self.assertEqual(sum(e["code"] == "working" for e in self.reply()["events"]), 1)


    def test_cancel_same_batch(self):
        self.send()
        self.event("cancel", "sample1")
        self.run_tasks()
        self.assertEqual(self.reply()["status"], "cancelled")
        self.assertFalse(self.calls)

    def test_conflicting_finish_does_not_write_files(self):
        def late(req, stop):
            self.app.cancel(req["id"])
            return answer(files=[dict(name="草稿.md", content="不要写入")])
        self.work = late
        self.send(mode="task")
        self.run_tasks()
        self.assertEqual(self.reply()["status"], "cancelled")
        self.assertFalse(list(self.app.deliveries.iterdir()))

    def test_history_is_opt_in_and_scoped_to_project(self):
        self.work = lambda req, _: dict(answer="还缺数据", question="数量？", files=[])
        self.send()
        self.run_tasks()
        self.assertEqual(self.reply()["status"], "question")
        self.send("sample2", project="乙", parent="sample1")
        self.send("sample3", parent="sample1")
        self.run_tasks()
        self.assertTrue((self.mail / "error-sample2.json").exists())
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(self.calls[-1]["history"][0]["question"], "数量？")

    def test_stale_ack_and_file_delivery(self):
        files = [dict(name="核对.md", content="46－39＝7")]
        self.work = lambda req, _: answer(files=files)
        self.send(mode="task")
        self.run_tasks()
        self.assertEqual((self.app.deliveries / "sample1/核对.md").read_text(encoding="utf-8"), "46－39＝7")
        self.event("ack", "sample1", token="wrong", receipt="accepted", review="错")
        self.app._tick()
        self.assertTrue((self.mail / "ack-error-sample1.json").exists())
        self.assertEqual(self.reply()["receipt"], "")
        self.event("ack", "sample1", token=self.reply()["token"], receipt="accepted", review="验收通过")
        self.app._tick()
        self.assertEqual(self.reply()["receipt"], "accepted")
        self.assertFalse((self.mail / "ack-error-sample1.json").exists())

    def test_pause_and_pending_recovery(self):
        self.app.pause()
        self.send()
        self.run_tasks()
        self.assertEqual(self.reply()["status"], "queued")
        self.app.close()
        self.boot()
        self.assertTrue(self.app.paused.is_set())
        self.app.resume()
        self.run_tasks()
        self.assertEqual(self.reply()["status"], "completed")
        self.assertEqual(len(self.calls), 1)

    def test_crash_not_replayed(self):
        self.app.pause()
        self.send()
        self.app._tick()
        self.app._save("sample1", "running")
        self.app.close()
        self.boot()
        self.run_tasks()
        self.assertEqual(self.reply()["status"], "uncertain")
        self.assertFalse(self.calls)

    def test_unclear_disconnect(self):
        def lost(*_):
            raise codex_io.Uncertain("中途断开")
        self.work = lost
        self.send()
        self.run_tasks()
        self.run_tasks()
        self.assertEqual(self.reply()["status"], "uncertain")
        self.assertEqual(len(self.calls), 1)

    def test_bad_files_and_invalid_json_are_not_run(self):
        self.send(files=[dict(name="../over.txt", content="X")])
        p = self.mail / "send-sample2.json"
        p.write_text('{"id":"sample2","id":"sample2"}', encoding="utf-8")
        os.utime(p, (1, 1))
        self.run_tasks()
        self.assertFalse(self.calls)
        self.assertEqual(len(list(self.mail.glob("error-*.json"))), 2)

    def test_serial_per_project_parallel_across_projects(self):
        release = threading.Event()
        self.work = lambda req, _: (release.wait(2), answer())[1]
        self.send()
        self.send("sample2")
        self.send("sample3", project="乙")
        self.app._tick()
        try:
            self.assertEqual(set(self.app.active), {"sample1", "sample3"})
            self.assertEqual(self.reply("sample2")["status"], "queued")
        finally:
            release.set()
        self.run_tasks()
        self.run_tasks()
        self.assertEqual(len(self.calls), 3)

    def test_occupied_file_does_not_block_other_project(self):
        self.send()
        self.send("sample2", project="乙")
        read = engine.read_text
        def locked(path, n):
            if path.name == "send-sample1.json":
                raise PermissionError
            return read(path, n)
        with patch.object(engine, "read_text", locked):
            self.run_tasks()
            self.assertEqual([t["id"] for t in self.calls], ["sample2"])
        self.run_tasks()
        self.assertEqual(len(self.calls), 2)

    def test_revisions_limited_even_after_followup(self):
        self.send()
        self.run_tasks()
        for key, parent, fix in [("sample2", "sample1", True), ("sample3", "sample2", False),
                                 ("sample4", "sample3", True), ("sample5", "sample4", True)]:
            if fix:
                self.event("ack", parent, token=self.reply(parent)["token"], receipt="changes", review="待修改")
            self.send(key, parent=parent, revision=fix)
            self.run_tasks()
        self.assertEqual(len(self.calls), 4)
        self.assertTrue((self.mail / "error-sample5.json").exists())
