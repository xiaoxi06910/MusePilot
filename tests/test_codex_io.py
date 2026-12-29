"""离线测试。只使用仿真的 stdin/stdout，不启动 Codex。"""

import io
import json
from pathlib import Path
import threading
import unittest
from unittest.mock import patch

import codex_io as c


THREAD = {"thread": {"id": "T", "ephemeral": True}, "approvalPolicy": "never",
          "sandbox": {"type": "readOnly"}, "isolatedDynamicTools": True}
INPUT = {"mode": "task", "original": "只生成一份清单", "secret": "不要转发"}
OUTPUT = {"answer": "清单如下", "question": "", "files": [{"name": "项目.txt", "content": "甲"}]}


def item(text, phase="final_answer", thread="T", turn="A"):
    return {"method": "item/completed", "params": {
        "threadId": thread, "turnId": turn,
        "item": {"type": "agentMessage", "phase": phase, "text": text},
    }}


def done(status="completed", turn="A"):
    return {"method": "turn/completed", "params": {
        "threadId": "T", "turn": {"id": turn, "status": status},
    }}


class CodexTests(unittest.TestCase):
    def simulate(self, *events, thread=THREAD, stop=False, timeout=5, payload=INPUT, early=()):
        events = [{"id": 1, "result": {}}, {"id": 2, "result": thread},
                  *early, {"id": 3, "result": {"turn": {"id": "A"}}}, *events]
        cancel = threading.Event()
        self.progress, self.sent = [], []

        def progress(event, **fields):
            self.progress.append((event, fields))
            if stop and event == "turn":
                cancel.set()

        with patch.object(c, "_exe", return_value="codex.exe"), patch.object(c.subprocess, "Popen") as start:
            proc = start.return_value
            proc.stdout = io.BytesIO(b"".join(json.dumps(e).encode() + b"\n" for e in events))
            proc.stdin.write.side_effect = lambda b: self.sent.append(json.loads(b))
            try:
                return c.run(payload, Path.cwd(), cancel, progress, timeout=timeout)
            finally:
                self.assertFalse(start.call_args.kwargs.get("shell"))
                proc.stdin.close.assert_called_once()
                proc.wait.assert_called_once()

    def test_round_trip_and_isolation(self):
        result = self.simulate(
            {"id": 7, "method": "item/tool/call", "params": {}},
            {"method": "error", "params": {"threadId": "T", "willRetry": True}},
            item(json.dumps(OUTPUT)), item("wrong", thread="X"), item("wrong", turn="B"),
            item("进度", "commentary"), done("interrupted", "B"), done())
        self.assertEqual(result, OUTPUT)
        opts = self.sent[2]["params"]
        self.assertTrue(opts["ephemeral"] and opts["isolatedDynamicTools"])
        self.assertEqual((opts["dynamicTools"], opts["environments"]), ([], []))
        params = self.sent[3]["params"]
        self.assertEqual(params["input"], [])
        self.assertEqual(json.loads(params["toolOutput"]["output"]),
                         {"mode": "task", "original": INPUT["original"]})
        self.assertEqual(self.sent[-1]["error"]["code"], -32601)
        self.assertNotIn(INPUT["original"], str(self.progress))

    def test_no_payload_until_confirmed(self):
        for changes in ({"isolatedDynamicTools": False}, {"approvalPolicy": "on-request"},
                        {"thread": {"id": "T", "ephemeral": False}},
                        {"sandbox": {"type": "workspaceWrite"}},
                        {"sandbox": {"type": "readOnly", "networkAccess": True}}):
            with self.subTest(changes), self.assertRaisesRegex(RuntimeError, "隔离"):
                self.simulate(thread=THREAD | changes)
            self.assertNotIn("turn/start", str(self.sent))

    def test_early_events_and_english_default(self):
        result = self.simulate(early=(item(json.dumps(OUTPUT)), done()), payload=INPUT | {"language": "en"})
        self.assertEqual(result, OUTPUT)
        self.assertIn("English", self.sent[2]["params"]["developerInstructions"])
        self.assertNotIn("language", self.sent[3]["params"]["toolOutput"]["output"])

    def test_probe_never_invokes_a_model(self):
        with patch.object(c, "_exe", return_value="codex.exe"), patch.object(c.subprocess, "Popen") as start:
            for valid in (True, False):
                proc = start.return_value
                proc.stdout = io.BytesIO(b"".join(json.dumps(e).encode() + b"\n" for e in [
                    {"id": 1, "result": {}}, {"id": 2, "result": THREAD | {"isolatedDynamicTools": valid}},
                ]))
                if valid:
                    c.probe(Path.cwd())
                else:
                    with self.assertRaisesRegex(RuntimeError, "隔离"):
                        c.probe(Path.cwd())
                methods = [json.loads(call.args[0])["method"] for call in proc.stdin.write.call_args_list]
                self.assertEqual(methods, ["initialize", "initialized", "thread/start"])
                proc.stdin.write.reset_mock()

    def test_cancel_confirmation_and_disconnect(self):
        ack = {"id": 4, "result": {}}
        with self.assertRaises(c.Cancelled):
            self.simulate(ack, done("interrupted"), stop=True)
        self.assertEqual(self.sent[-1], {"id": 4, "method": "turn/interrupt",
                                         "params": {"threadId": "T", "turnId": "A"}})
        with self.assertRaises(c.Uncertain):
            self.simulate(ack, stop=True)
        with self.assertRaises(c.Uncertain):
            self.simulate(timeout=0)
        self.assertEqual(self.simulate(item(json.dumps(OUTPUT), None), done(), stop=True), OUTPUT)

    def test_decline_wrong_content(self):
        with self.assertRaisesRegex(RuntimeError, "失败"):
            self.simulate(done("failed"))
        for event in (item("invalid"), item("{}", "commentary"), item(json.dumps(OUTPUT))):
            with self.assertRaisesRegex(RuntimeError, "附件"):
                self.simulate(event, done(), payload=INPUT | {"mode": "review"})

    def test_windows_names_and_utf8_limits(self):
        file = {"name": "报告.MD", "content": "啊" * 16384}
        self.assertEqual(c.validate_files([file]), [file])
        for name in ("CON.txt", "aUx.md", "LPT¹.csv", "a:b.txt", "a.txt ", "a.txt.",
                     "../a.txt", r"..\a.txt", "a\x1f.txt", "a.cmd", "a\u202e.md"):
            with self.subTest(name), self.assertRaises(ValueError):
                c.validate_files([file | {"name": name}])
        for files in ([file, file | {"name": "报告.md"}], [file | {"content": file["content"] + "a"}],
                      [file | {"name": f"{i}.md"} for i in range(3)], [None], {}, None):
            with self.assertRaises(ValueError):
                c.validate_files(files)
