"""No real chats, commands or accounts: test both native desktop routes."""
import json
import os
from pathlib import Path
from queue import Queue
import stat
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid

import codex_io
import desktop
import engine
from engine import Engine, atomic, encode, normalized


class DesktopTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.e = Engine(self.root)
        self.addCleanup(self.e.db.close)
        self.task = dict(id="sample123", project="项目A", mode="task", original="test", origin="phone")
        self.tid = str(uuid.uuid4())

    def plan(self, **changes):
        return desktop.plan(self.root, self.e.db, self.task | changes)

    def enable(self):
        atomic(self.root/"desktop.json", encode(dict(workspace=str(self.root/"workspace"), task_access="full")))

    def test_scope_and_project_resume(self):
        self.assertIsNone(self.plan())
        self.enable()
        a = self.plan()
        desktop.bind(self.e.db, "项目A", self.tid)
        self.assertEqual(self.plan(id="sample333")["thread_id"], self.tid)
        self.assertEqual(self.plan()["cwd"], a["cwd"])
        self.assertIsNone(self.plan(project="../../另一个项目")["thread_id"])
        self.assertTrue(self.plan(project="../../另一个项目")["cwd"].is_relative_to(self.root/"workspace"))
        with self.assertRaises(RuntimeError):
            desktop.bind(self.e.db, "项目A", str(uuid.uuid4()))
        with self.assertRaises(ValueError):
            normalized(self.task | {"_desktop":a})

    def test_no_privilege_from_unlabeled_or_discussion(self):
        self.enable()
        for route in [self.plan(mode="discuss"), self.plan(mode="review"),
                      self.plan(origin="computer"), self.plan(origin="unknown")]:
            p = desktop.params(route, {"mcp_servers":{"extra":{}}}, "")
            self.assertEqual(p["sandbox"], "read-only")
            self.assertFalse(p["config"]["mcp_servers.extra.enabled"])
            self.assertFalse(p["ephemeral"])
            self.assertEqual(desktop.turn(route,self.tid,"test")["environments"], [])
        route = self.plan()
        turn = desktop.turn(route,self.tid,"test")
        self.assertEqual(turn["toolOutput"]["kind"], "delegation")
        self.assertEqual(turn["input"], [])
        self.assertEqual(turn["environments"][0]["environmentId"], "local")
        self.assertTrue(route["execute"])
        self.assertEqual(desktop.params(route,{},"")["sandbox"], "danger-full-access")
        wrong = dict(thread={"ephemeral":True,"id":self.tid}, sandbox={"type":"dangerFullAccess"},
                     approvalPolicy="never",cwd=str(route["cwd"]))
        with self.assertRaises(RuntimeError):
            desktop.verify(route,wrong)

    def test_muse_group_preserves_distinct_chats_and_workspaces(self):
        self.enable()
        group=self.root/"muse"
        group.mkdir()
        pid=str(uuid.uuid4())
        atomic(self.root/"sidebar.json",encode({"projectId":pid,"root":str(group)}))
        a=self.plan()
        b=self.plan(project="项目B")
        self.assertEqual(a["cwd"],group)
        self.assertEqual(a["cwd"],b["cwd"])
        self.assertNotEqual(a["work"],b["work"])
        self.assertEqual((a["title"],b["title"]),("项目A","项目B"))
        for route in (a,b):
            opts=desktop.params(route,{},"")
            self.assertEqual((opts["projectId"],opts["cwd"]),(pid,str(group)))
            self.assertIn(str(route["work"]),desktop.turn(route,self.tid,"x")["additionalContext"]["musepilot_mode"]["value"])
        desktop.bind(self.e.db,"项目A",self.tid)
        again=self.plan()
        self.assertEqual(again["thread_id"],self.tid)
        self.assertIsNone(self.plan(project="项目B")["thread_id"])
        self.assertNotIn("projectId",desktop.params(again,{},""))
        reply=dict(thread={"ephemeral":False,"id":self.tid,"projectId":pid},
                   sandbox={"type":"dangerFullAccess"},approvalPolicy="never",cwd=str(group))
        desktop.verify(again,reply)
        reply["thread"]["projectId"]=str(uuid.uuid4())
        with self.assertRaises(RuntimeError):
            desktop.verify(again,reply)

    def test_mail_cannot_pick_sidebar_or_directory(self):
        self.enable()
        for key in ("projectId","root","cwd","sidebar","threadId"):
            with self.assertRaises(ValueError):
                normalized(self.task | {key:"not allowed"})
        atomic(self.root/"sidebar.json",encode({"projectId":str(uuid.uuid4()),"root":str(self.root)}))
        with self.assertRaises(ValueError):
            self.plan()

    def test_delivery_is_text_only(self):
        self.enable()
        route=self.plan()
        d=route["delivery"]
        d.mkdir()
        (d/"file.txt").write_text("hi", encoding="utf-8")
        (d/"readme.bin").write_bytes(b"\x00\x01")
        result = desktop.response(route,"已生成")
        self.assertEqual(result["files"], [{"name":"file.txt","content":"hi"}])
        self.assertEqual(result["local_files"], [])
        self.assertFalse(desktop.response(route,"【需要确认】请说明用途")["files"])

    def test_local_deliveries_are_metadata_only(self):
        self.enable()
        route = self.plan()
        d = route["delivery"]
        d.mkdir()
        names = ["a.PDF", "b.docx", "c.xlsx", "d.pptx", "e.WPS", "f.png", "g.m4a", "h.mp4"]
        for name in names:
            (d / name).write_bytes(b"\0\1\2")
        (d / "notes.md").write_bytes(b"A" * 50000)
        with patch.object(engine, "read_text", side_effect=AssertionError("Unexpected content read")):
            result = desktop.response(route, "完成")
        self.assertEqual(result["files"], [])
        self.assertEqual(result["local_files"], [dict(name=name, bytes=3) for name in names]
                         + [dict(name="notes.md", bytes=50000)])
        self.assertIn("仅在本机可用", result["answer"])
        self.assertNotIn(str(d), result["answer"])
        self.assertFalse(desktop.response(route, "【需要确认】请说明")["local_files"])
        self.assertFalse(desktop.response(route | {"execute": False}, "只读")["local_files"])

    def test_text_limits_leave_extra_files_local(self):
        self.enable()
        route = self.plan()
        d = route["delivery"]
        d.mkdir()
        (d / "a.csv").write_bytes(b"\xef\xbb\xbf" + b"1" * (48 * 1024))
        (d / "b.txt").write_bytes(b"2" * (48 * 1024))
        (d / "c.txt").write_bytes(b"3")
        (d / "d.txt").write_bytes(b"4" * (48 * 1024 + 1))
        result = desktop.response(route, "完成")
        self.assertEqual([f["name"] for f in result["files"]], ["a.csv", "b.txt"])
        self.assertEqual(result["local_files"], [dict(name="c.txt", bytes=1),
                                                  dict(name="d.txt", bytes=48 * 1024 + 1)])
        for i in "abcde":
            (d / (i + ".txt")).write_bytes(b"1")
        result = desktop.response(route, "完成")
        self.assertEqual(len(result["files"]), 4)
        self.assertEqual([f["name"] for f in result["local_files"]], ["d.txt", "e.txt"])

    def test_private_temp_linked_and_nested_outputs_are_not_disclosed(self):
        self.enable()
        route = self.plan()
        d = route["delivery"]
        d.mkdir()
        for name in (".hidden.pdf", "~$draft.xlsx", "token.json", "desktop.json", "settings.json",
                     "send-sample123.json", "space-sample123.json", "synced-sample123.json",
                     "synced.error-sample123.json", "temp-report.pdf", "x.tmp.png", "hidden.mp4", "tempfile.pdf",
                     "linked.png", "unknown.exe", "note.lnk", "credentials.backup.txt", "账号密码.xlsx"):
            (d / name).write_bytes(b"private")
        (d / "nested.pdf").mkdir()
        (d / "nested.pdf" / "document.pdf").write_bytes(b"private")
        outside = self.root / "external.pdf"
        outside.write_bytes(b"private")
        os.link(outside, d / "external.pdf")
        flags = {"hidden.mp4": stat.FILE_ATTRIBUTE_HIDDEN, "tempfile.pdf": stat.FILE_ATTRIBUTE_TEMPORARY,
                 "linked.png": stat.FILE_ATTRIBUTE_REPARSE_POINT}
        original = Path.lstat

        def attributes(path):
            info = original(path)
            if path.name in flags:
                return SimpleNamespace(st_mode=info.st_mode, st_nlink=1, st_file_attributes=flags[path.name])
            return info

        with patch.object(Path, "lstat", attributes), patch.object(engine, "read_text", side_effect=AssertionError):
            result = desktop.response(route, "完成")
        self.assertEqual((result["files"], result["local_files"]), ([], []))
        self.assertEqual(result["answer"], "完成")
        for name in ("CON.pdf", "LPT1.csv", "AUX .png", "x.pdf:foo.png", "C:\\file.pdf", "../file.pdf"):
            self.assertFalse(desktop._delivery_name(name), name)

    def test_queue_no_replay_or_raw_phone_text(self):
        self.enable()
        self.plan()
        desktop.bind(self.e.db, "项目A", self.tid)
        route=self.plan()
        inbox, sent, events = Queue(), [], []
        def write(id, method, params):
            sent.append(method)
            if method=="thread/read":
                result={"thread":{"id":self.tid,"cwd":str(route["cwd"]),"name":"现有标题","ephemeral":False}}
            elif method=="thread/queue/add":
                self.cid=params["clientUserMessageId"]
                self.assertIn(route["key"],params["input"][0]["text"])
                self.assertNotIn(self.task["original"],params["input"][0]["text"])
                result={"queuedSubmission":{"id":"q1","clientUserMessageId":self.cid}}
            elif method=="thread/turns/list":
                result={"data":[{"id":"unrelated","status":"completed","items":[
                    {"type":"userMessage","clientId":"different"},{"type":"agentMessage","text":"wrong"}]},
                    {"id":"wanted","status":"completed","items":[{"type":"userMessage","clientId":self.cid},
                    self.claim(route["key"]),
                    {"type":"agentMessage","phase":"commentary","text":"wait"},
                    {"type":"agentMessage","phase":"final_answer","text":"right"}]}]}
            else:
                self.fail(method)
            inbox.put(json.dumps({"id":id,"result":result}))
        def progress(event,**fields):
            events.append(event)
        result=desktop.queue_to_owner(route,inbox,write,threading.Event(),progress,time.monotonic()+4)
        self.assertEqual(sent.count("thread/queue/add"),1)
        self.assertEqual(result["answer"],"right")
        self.assertEqual(events,["thread","queued_in_app","turn"])

    def test_ambiguous_queue_reply(self):
        parts=[{"type":"userMessage","clientId":"job"},{"type":"userMessage","clientId":"other"},
               {"type":"agentMessage","text":"not owned"}]
        for order in (parts, [parts[1],parts[0],parts[2]]):
            with self.assertRaises(codex_io.Uncertain):
                desktop.queued_turn([{"id":"t","status":"completed","items":order}],"job","sample123",self.tid)
        self.assertIsNone(desktop.queued_turn([{"items":parts}],"none","sample123",self.tid))

    def claim(self, key):
        data=dict(id=key, status="running", origin="phone", desktop_url="codex://threads/"+self.tid)
        return dict(type="mcpToolCall", server="musepilot", tool="history", status="completed",
                    arguments={"id":key}, result={"content":[{"type":"text","text":json.dumps(data)}]})

    def test_unverified_queue_replies_held(self):
        claim=self.claim("sample123")
        for fetch in ([],[self.claim("wrongid")],[claim|{"status":"failed"}],[claim|{"result":None}],
                      [claim|{"server":"other"}],[claim|{"result":{"content":[{"text":"{}"}]}}]):
            parts=[{"type":"userMessage","clientId":"job"},*fetch,{"type":"agentMessage","text":"收到"}]
            with self.assertRaises(codex_io.Uncertain):
                desktop.queued_turn([{"id":"a","items":parts,"status":"completed"}],"job","sample123",self.tid)

    def test_no_read_only_fallback_or_inherited_network(self):
        self.enable()
        route=self.plan(mode="discuss")
        with self.assertRaisesRegex(RuntimeError,"只读"):
            desktop.queue_to_owner(route,Queue(),None,threading.Event(),None,0)
        r={"thread":{"id":self.tid,"ephemeral":False},"sandbox":{"type":"readOnly","networkAccess":True},
           "approvalPolicy":"never","cwd":str(route["cwd"])}
        with self.assertRaises(RuntimeError):
            desktop.verify(route,r)

    def test_reject_old_delivery_and_bad_config(self):
        self.enable()
        self.plan()["delivery"].mkdir()
        with self.assertRaisesRegex(ValueError,"交付目录"):
            self.plan()
        for invalid in (False, [], {"workspace":42,"task_access":"full"}, {"workspace":"","task_access":"full"}):
            atomic(self.root/"desktop.json",encode(invalid))
            with self.assertRaises(ValueError):
                self.plan()

    def test_read_only_desktop_text_task(self):
        atomic(self.root/"desktop.json",encode({"workspace":str(self.root/"workspace"), "task_access":"read-only"}))
        route=self.plan()
        self.assertTrue(route["text_task"])
        self.assertFalse(route["execute"])
        self.assertEqual(desktop.turn(route,self.tid,"test")["environments"],[])
