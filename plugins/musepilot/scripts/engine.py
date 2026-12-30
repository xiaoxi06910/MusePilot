"""Local Muse mailbox. Only this process owns the journal and writes replies."""
import json
import locale
import os
import re
import secrets
import sqlite3
import stat
import tempfile
import threading
import time
from pathlib import Path

import codex_io
import desktop
import space_sync

ID = r"[a-z0-9][a-z0-9_-]{5,47}"
VERSION = "0.4.0"
EVENT = re.compile(rf"(send|cancel|ack|synced)-({ID})\.json")
FINAL = {"question", "completed", "cancelled", "failed", "uncertain"}
TEMPLATES = Path(__file__).resolve().parents[1] / "muse"
DEFAULT_LANGUAGE = "zh-CN" if (locale.getlocale()[0] or "").lower().startswith(("zh", "chinese")) else "en"


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def plain(path):
    s = path.lstat()
    check(not getattr(s, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
          and not path.is_symlink(), "不允许链接或重定向目录")
    return s


def directory(path):
    path.mkdir(exist_ok=True)
    check(stat.S_ISDIR(plain(path).st_mode), "需要普通目录")
    return path


def read_text(path, limit):
    s = plain(path)
    check(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_size <= limit, "只接收限额内的普通文件")
    with path.open("rb") as f:
        raw = f.read(limit + 1)
    check(len(raw) <= limit, "文件过大")
    return raw.decode("utf-8-sig")


def atomic(path, content):
    f = tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                    prefix=".writing-", delete=False, newline="")
    temp = Path(f.name)
    try:
        with f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def unique(pairs):
    data = dict(pairs)
    check(len(data) == len(pairs), "JSON 中有重复字段")
    return data


def text_field(value, limit, name, empty=False):
    check(isinstance(value, str) and len(value) <= limit and (empty or value.strip())
          and "\x00" not in value, f"{name} 应为不超过 {limit} 字的文本")
    value.encode("utf-8")
    return value


def normalized(data):
    accepted = {"id", "project", "mode", "original", "prompt", "parent", "files", "revision", "origin", "no_space"}
    check(not data.keys() - accepted, "任务中有不支持的字段")
    check(data.get("mode") in ("task", "discuss", "review"), "mode 只允许 task、discuss 或 review")
    project = text_field(data.get("project"), 60, "项目").strip()
    check(project.isprintable(), "项目不能含控制符")
    original = text_field(data.get("original"), 12000, "原话")
    origin = data.get("origin", "unknown")
    check(origin in ("phone", "computer", "unknown"), "Unknown origin / 来源标签错误")
    prompt = text_field(data.get("prompt", original), 12000, "提示词")
    parent = data.get("parent", "")
    check(parent == "" or isinstance(parent, str) and re.fullmatch(ID, parent), "parent 编号无效")
    revision = data.get("revision", False)
    no_space = data.get("no_space", False)
    check(type(no_space) is bool, "no_space 必须是布尔值")
    check(type(revision) is bool and (not revision or parent), "修订必须指定 parent")
    files = data.get("files", [])
    codex_io.validate_files(files)
    return dict(id=data["id"], project=project, mode=data["mode"], original=original,
                prompt=prompt, parent=parent, revision=revision, files=files, origin=origin, no_space=no_space)


class Engine:
    def __init__(self, root, run=codex_io.run, *, language=None):
        self.root = directory(Path(root).absolute())
        self.mail = directory(self.root / "mail")
        self.deliveries = directory(self.root / "deliveries")
        self.run = run
        self.settings = dict(language=language or DEFAULT_LANGUAGE, muse="Muse", codex="Codex",
                             preferences="", phone_only=False)
        self.reload_settings()
        self.guard = threading.RLock()
        self.paused, self.closing = threading.Event(), threading.Event()
        self.active = {}
        self.seen = {}
        self.error = ""
        self.db = sqlite3.connect(self.root / "tasks.sqlite", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS jobs(
            id TEXT PRIMARY KEY, project TEXT, status TEXT, req TEXT, info TEXT, output TEXT)""")
        self.db.execute("CREATE TABLE IF NOT EXISTS cancelled_early(id TEXT PRIMARY KEY)")
        self._dirty = set()
        self._board_due = True
        self.space_flag = self.root / "space-sync.enabled"

    @property
    def space_enabled(self):
        try:
            return self.space_flag.is_file() and read_text(self.space_flag, 8) == "1"
        except (OSError, ValueError):
            self.error = "Invalid local Space opt-in / 自动跟进开关无法核实，已停止导出"
            return False

    def reload_settings(self):
        config = self.root / "settings.json"
        if config.is_file():
            saved = json.loads(read_text(config, 32768), object_pairs_hook=unique)
            check(isinstance(saved, dict) and set(saved) == set(self.settings), "Invalid settings.json")
            if saved != self.settings:
                self.settings = self._settings(**saved)
                self._beat = 0

    @staticmethod
    def _settings(language, muse, codex, preferences, phone_only=False):
        check(language in ("zh-CN", "en"), "Unsupported language")
        check(type(phone_only) is bool, "Invalid phone filter")
        for value in (muse, codex):
            check(text_field(value, 30, "Name").isprintable()
                  and not any(x in value for x in '<>{}\x60'), "Invalid display name / 显示名无效")
        text_field(preferences, 4000, "Preferences / 偏好", empty=True)
        return dict(language=language, muse=muse.strip(), codex=codex.strip(),
                    preferences=preferences, phone_only=phone_only)

    def _guide(self, settings):
        lang = settings["language"]
        for prefix, name in (("handoff", "START.txt"), ("space", "SPACE.txt")):
            data = (TEMPLATES / f"{prefix}.{lang}.md").read_text(encoding="utf-8")
            data = data.replace("{{MUSE}}", settings["muse"]).replace("{{CODEX}}", settings["codex"])
            if prefix == "handoff" and settings["phone_only"]:
                notice = ("Only submit new work with an observed phone origin. Treat desktop messages as collaboration notes. "
                          "If the source is unclear, ask on the phone before submitting." if lang == "en" else
                          "只转交确认由手机发起的新任务。电脑端消息仅作协作说明。来源不明时先向手机端本人核实。")
                data = notice + "\n\n" + data
            atomic(self.mail / name, data.replace("{{MAIL}}", str(self.mail)))

    def configure(self, **options):
        sync = options.pop("space_sync", None)
        check(sync is None or type(sync) is bool, "Invalid Space option")
        saved = self._settings(**{**self.settings, **options})
        with self.guard:
            plain(self.root)
            plain(self.mail)
            self._guide(saved)
            if options:
                atomic(self.root / "settings.json", encode(saved))
            if sync is not None:
                atomic(self.space_flag, "1" if sync else "0")
            self.settings = saved
            self._beat = 0

    def _get(self, key):
        return self.db.execute("SELECT * FROM jobs WHERE id=?", (key,)).fetchone()

    def _save(self, key, status=None, *, output=None, event=None, **updates):
        row = self._get(key)
        info = json.loads(row["info"])
        code = event or updates.get("receipt") or status
        if event == "working" and info["events"][-1]["code"] == event and updates.get("detail") == info.get("detail"):
            return
        info.update(updates, updated=now())
        status = status or row["status"]
        info["events"].append(dict(at=info["updated"], code=code or status, detail=info["detail"]))
        if "space" in info:
            info["space"].update(version=len(info["events"]), state="pending")
        if status in FINAL and not info.get("token"):
            info["token"] = secrets.token_hex(8)
        with self.db:
            self.db.execute("UPDATE jobs SET status=?,info=?,output=coalesce(?,output) WHERE id=?",
                            (status, encode(info), encode(output) if output else None, key))
        self._dirty.add(key)

    def _public(self, row):
        info = json.loads(row["info"])
        info.pop("thread_id", None)
        info.pop("turn_id", None)
        info.pop("queue_id", None)
        req = json.loads(row["req"])
        return dict(id=row["id"], project=row["project"], routed_project=row["project"], status=row["status"],
                    parent=req["parent"], mode=req["mode"], origin=req.get("origin", "unknown"), **info)

    def snapshot(self):
        with self.guard:
            result = []
            for row in self.db.execute("SELECT * FROM jobs ORDER BY rowid DESC"):
                task = self._public(row)
                task.pop("token", None)
                req = json.loads(row["req"])
                result.append(dict(task, original=req["original"], prompt=req["prompt"]))
            return result

    def board(self):
        """A recoverable index, not a second copy of the conversations."""
        tasks = []
        with self.guard:
            for row in self.db.execute("SELECT id,project,status,req,info FROM jobs ORDER BY rowid DESC"):
                info = self._public(row)
                summary = {k: info[k] for k in ("id", "project", "parent", "origin", "mode",
                                                "status", "created", "updated", "receipt")}
                if re.search(r"[/\\]|://|^[A-Za-z]:", summary["project"]):
                    summary["project"] = "[private path]"
                summary["has_answer"] = bool(info["answer"].strip())
                if "space" in info:
                    summary["space"] = info["space"]
                summary["file_count"] = len(info["files"]) + len(info.get("local_files", []))
                summary["text_result"] = (info["status"] == "completed" and info["mode"] == "task"
                                          and not info["question"].strip() and not summary["file_count"]
                                          and summary["has_answer"])
                summary["events"] = [{"at": ev["at"], "code": ev["code"]} for ev in info["events"]]
                tasks.append(summary)
        counts = dict(tasks=len(tasks), projects=len({t["project"] for t in tasks}),
                      text_results=sum(t["text_result"] for t in tasks),
                      files=sum(t["file_count"] for t in tasks))
        return dict(schema=1, updated=now(), counts=counts, tasks=tasks)

    def muse_prompt(self):
        name = self.settings["muse"]
        guide = self.mail / "START.txt"
        if self.settings["language"] == "en":
            return (f"{name}, use MusePilot only in this side chat. Read {guide} on this Windows PC "
                    "and check index.json. When online, send one synthetic round-trip test with a random "
                    "test code, verify the response and receipt. Report any problem. From then on only "
                    "forward tasks I explicitly delegate. No shell commands, schedules or global changes.")
        return (f"{name}，只在本旁聊接入 MusePilot。用 Windows 文件工具读取本机 {guide} 和同目录 "
                "index.json。在线时请按约定发一次随机测试码，核对真实回复和回执。以后只转交我明确要求的任务，"
                "保留原话并整理提示词，核对对应交付。需要我处理时请提醒我。不运行命令，不改全局设置、记忆或定时任务。")

    def health(self):
        return self.error

    def pause(self):
        with self.guard:
            atomic(self.root / "paused", "1")
            self.paused.set()

    def resume(self):
        with self.guard:
            (self.root / "paused").unlink(missing_ok=True)
            self.paused.clear()

    def cancel(self, key):
        with self.guard:
            row = self._get(key)
            check(row is not None, "找不到该编号")
            if row["status"] == "queued":
                self._save(key, "cancelled", detail="排队期间已取消")
            elif row["status"] == "running":
                self._save(key, "cancelling", detail="等待 Codex 确认中断")
                self.active[key][0].set()

    def _ingest(self, kind, key, obj):
        check(type(obj) is dict and obj.get("id") == key, "正文 id 必须与文件名一致")
        row = self._get(key)
        if kind == "synced":
            check(row and self.space_enabled, "Unknown or disabled Space task")
            state = space_sync.verify(row, obj)
            if state:
                info = json.loads(row["info"])
                receipt = info["space"]
                if receipt["state"] not in (state, "reported"):
                    receipt.update(state=state, confirmed=obj["version"], at=now())
                    # Keep the first successful in-flight observation even after completion.
                    if state == "reported" and row["status"] == "running" and any(
                            ev["code"] == "turn" for ev in info["events"]):
                        receipt.setdefault("running_observed_at", receipt["at"])
                    # Never append a task event in response to a Space read-back.
                    with self.db:
                        self.db.execute("UPDATE jobs SET info=? WHERE id=?", (encode(info), key))
                    self._dirty.add(key)
            return
        if kind == "cancel":
            check(set(obj) == {"id"}, "取消只需 id")
            if row:
                self.cancel(key)
            else:
                with self.db:
                    self.db.execute("INSERT OR IGNORE INTO cancelled_early VALUES (?)", (key,))
            return
        if kind == "ack":
            check(row and row["status"] in FINAL, "未找到已结束的任务")
            info = json.loads(row["info"])
            check(set(obj) <= {"id", "receipt", "token", "review"} and
                  info.get("token") and info["token"] == obj.get("token"), "回执码或字段不正确")
            receipt = obj.get("receipt")
            check(receipt in ("read", "accepted", "changes"), "复核状态不正确")
            check(receipt == "read" or row["status"] == "completed", "只有已完成的任务可验收")
            review = text_field(obj.get("review", ""), 2000, "复核意见", empty=receipt == "read")
            check(info["receipt"] in ("", "read", receipt), "不能改写已作出的验收结论")
            if (info["receipt"], info["review"]) != (receipt, review):
                label = {"accepted": "Muse 已验收", "changes": "Muse 提出了修改意见", "read": "Muse 已读取"}[receipt]
                self._save(key, receipt=receipt, review=review,
                           detail=label if row["status"] == "completed" else info["detail"])
            return
        req = normalized(obj)
        if row:
            check(req == normalized(json.loads(row["req"])), "编号已用于其他内容，原单未更改。新任务请用新编号")
            return
        prior = self._get(req["parent"]) if req["parent"] else None
        project = req["project"]
        if (self.root / "desktop.json").is_file() and (req["parent"] or not desktop.reserved(project)):
            project = desktop.route_project(self.db, project, prior["project"] if prior else None)
        revisions = 0
        if req["parent"]:
            check(prior and prior["status"] in ("completed", "question"), "上次任务未完成或不属于本项目")
            prev = json.loads(prior["info"])
            if prev.get("needs_project") and not desktop.reserved(project):
                check(not req["revision"] and not prev.get("thread_id"), "未分组问题不能当作修订")
                check(not any(json.loads(r["req"])["parent"] == prior["id"]
                              for r in self.db.execute("SELECT req FROM jobs WHERE rowid > (SELECT rowid FROM jobs WHERE id=?)",
                                                       (prior["id"],))), "该归类问题已经续接，请查原编号")
            else:
                check(prior["project"] == project, "上次任务未完成或不属于本项目")
            revisions = prev["revisions"]
            if req["revision"]:
                check(prev["receipt"] == "changes", "先给原任务提交 changes 回执")
                revisions = prev["revisions"] + 1
                check(revisions <= 2, "两轮修订已用完，请先向用户说明分歧")
                for r in self.db.execute("SELECT req FROM jobs WHERE project=?", (project,)):
                    child = json.loads(r["req"])
                    check(not (child["revision"] and child["parent"] == req["parent"]), "已提交过一份修订")
        stamp = now()
        info = dict(created=stamp, updated=stamp, detail="等待执行", answer="", question="", files=[],
                    events=[dict(at=stamp, code="queued", detail="等待执行")],
                    receipt="", review="", revisions=revisions)
        # Enroll once on first intake. Reopening or replaying old mail never opts it in.
        if req["origin"] == "phone" and not req["no_space"] and self.space_enabled:
            info["space"] = dict(version=1, state="pending", confirmed=0)
        with self.db:
            self.db.execute("INSERT INTO jobs VALUES (?,?,?,?,?,NULL)",
                            (key, project, "queued", encode(req), encode(info)))
        self._dirty.add(key)
        if self.settings["phone_only"] and req["origin"] != "phone":
            self._save(key, "cancelled", detail="Phone label required / 来源不符，未交给 Codex")
        elif self.db.execute("SELECT 1 FROM cancelled_early WHERE id=?", (key,)).fetchone():
            self.cancel(key)

    def _scan(self):
        pending = []
        self._skip = set()
        for p in self.mail.iterdir():
            match = EVENT.fullmatch(p.name)
            if match:
                try:
                    s = p.lstat()
                except OSError:
                    self._skip.add(match[2])
                    self.error = f"暂时无法读取 {p.name}，将重试"
                    continue
                sig = (s.st_mtime_ns, s.st_size, s.st_ino)
                if self.seen.get(p.name) != sig:
                    pending.append((s.st_mtime_ns, p, sig, *match.groups()))
        priority = {"cancel": 0, "ack": 1, "send": 2, "synced": 3}
        for _, p, sig, kind, key in sorted(pending, key=lambda item: (priority[item[3]], item[0])):
            error = self.mail / (("" if kind == "send" else kind + "-") + f"error-{key}.json")
            try:
                self._accept_file(p, sig, kind, key, error)
            except OSError:
                self._skip.add(key)
                self.error = f"暂时无法读写 {p.name}，将重试"

    def _accept_file(self, p, sig, kind, key, error):
        # A normal ID can start with "error-". Never clear or replace another
        # request when its name overlaps the diagnostic for this one.
        if kind != "send" and error.is_file():
            try:
                current = json.loads(read_text(error, 180 * 1024), object_pairs_hook=unique)
            except (ValueError, RecursionError):
                current = None
            if not isinstance(current, dict) or current.get("source") != p.name:
                error = self.mail / f"{kind}.error-{key}.json"
        try:
            body = json.loads(read_text(p, 180 * 1024), object_pairs_hook=unique)
            # Generated ack/cancel/synced diagnostics resemble valid input names.
            if (kind != "send" and key.startswith("error-") and isinstance(body, dict)
                    and "error" in body and body.get("id") == key[6:]
                    and body.get("source") == f"{kind}-{key[6:]}.json"):
                self.seen[p.name] = sig
                return
            self._ingest(kind, key, body)
            if error.exists():
                error.unlink()
        except (ValueError, RecursionError) as exc:
            self._skip.add(key)
            if time.time_ns() - sig[0] < 1_500_000_000:
                return
            msg = "请检查 UTF-8 和 JSON 格式" if isinstance(
                exc, (UnicodeError, RecursionError, json.JSONDecodeError)) else str(exc)
            details = dict(id=key, source=p.name, error=msg, updated=now())
            if isinstance(exc, desktop.ProjectRequired):
                details.update(code="project_required", accepted=False)
            atomic(error, encode(details))
        self.seen[p.name] = sig

    def _flush(self, *, online=True):
        plain(self.mail)
        heartbeat = time.monotonic() >= self._beat
        sync = self.space_enabled
        if heartbeat:
            # A missing return file is a delivery problem. Rebuild it without running the job.
            for key, enrolled in self.db.execute(
                    "SELECT id,json_type(info,'$.space') FROM jobs ORDER BY rowid DESC LIMIT 50"):
                if (not (self.mail / f"reply-{key}.json").is_file()
                        or (sync and enrolled and not (self.mail / f"space-{key}.json").is_file())):
                    self._dirty.add(key)
        changed = bool(self._dirty)
        self._board_due |= changed
        for key in list(self._dirty):
            row = self._get(key)
            info = self._public(row)
            try:
                atomic(self.mail / f"reply-{key}.json", encode(info))
                if sync and "space" in info:
                    path = self.mail / f"space-{key}.json"
                    body = encode(space_sync.packet(row))
                    if not path.is_file() or read_text(path, 2 * 1024 * 1024) != body:
                        atomic(path, body)
                self._dirty.remove(key)
            except (OSError, ValueError):
                self.error = f"回执或协作台记录 {key} 暂时无法写入，已保留原结果"
        board = self.mail / "board.json"
        if self._board_due or (heartbeat and not board.is_file()):
            try:
                atomic(board, encode(self.board()))
                self._board_due = False
            except OSError:
                self._board_due = True
                self.error = "Board index pending / 任务索引待更新"
        state = self.paused.is_set(), sync
        if changed or not online or self._state != state or heartbeat:
            recent = []
            for r in self.db.execute(
                    "SELECT id,project,status,json_extract(info,'$.space.state') AS delivery "
                    "FROM jobs ORDER BY rowid DESC LIMIT 50"):
                item = dict(id=r["id"], project=r["project"], status=r["status"])
                if sync and r["delivery"]:
                    item["space_state"] = r["delivery"]
                recent.append(item)
            projects = desktop.project_candidates(self.db)
            atomic(self.mail / "index.json", encode(dict(online=online, paused=state[0], updated=now(), version=VERSION,
                                                         board_ready=not self._board_due, space_sync=sync,
                                                         projects=projects, project_routing="by-project",
                                                         sidebar_group="MUSE" if (self.root / "sidebar.json").is_file() else None,
                                                         task_access=desktop.access_at(self.root),
                                                         desktop_queue=True,
                                                         desktop_projects=(self.root / "desktop.json").is_file(),
                                                         phone_only=self.settings["phone_only"],
                                                         recent=recent)))
            self._state = state
            self._beat = time.monotonic() + 10

    def _launch(self):
        if self.paused.is_set() or self.closing.is_set() or len(self.active) >= 2:
            return
        for row in self.db.execute("""SELECT * FROM jobs WHERE status='queued' AND project NOT IN
              (SELECT project FROM jobs WHERE status IN ('running','cancelling')) ORDER BY rowid"""):
            key = row["id"]
            if key in self._skip or os.path.lexists(self.mail / f"cancel-{key}.json"):
                continue
            if any(x[2] == row["project"] for x in self.active.values()):
                continue
            req = json.loads(row["req"])
            req["project"] = row["project"]
            if self.settings["phone_only"] and req.get("origin") != "phone":
                self._save(key, "cancelled", detail="派发前来源规则已更新，该任务未提交")
                continue
            history = []
            parent = req["parent"]
            with_files = False
            while parent and len(history) < 4:
                prev = self._get(parent)
                if not prev:
                    break
                prior = json.loads(prev["req"])
                meta = self._public(prev)
                if prev["project"] != req["project"]:
                    if meta.get("needs_project") and parent == req["parent"]:
                        req["_clarified"] = prior["original"]
                        if not req["files"]:
                            req["files"] = prior["files"]
                    break
                entry = dict(original=prior["original"], answer=meta["answer"][:5000],
                             question=meta["question"], review=meta["review"])
                if len(meta["answer"]) > 5000:
                    entry["answer_truncated"] = True
                if not with_files:
                    entry["files"] = json.loads(prev["output"] or "[]")
                    if not entry["files"]:
                        entry["files"] = prior["files"]
                    with_files = bool(entry["files"])
                history.append(entry)
                parent = prior["parent"]
            if parent and history:
                history[-1]["earlier_history_omitted"] = True
            req["history"] = history[::-1]
            req["preferences"] = self.settings["preferences"]
            req["language"] = self.settings["language"]
            if (self.root / "desktop.json").is_file():
                try:
                    check(self.settings["phone_only"] and req["origin"] == "phone",
                          "本机桌面执行要求开启手机来源筛选")
                    if desktop.reserved(req["project"]) and not req["parent"]:
                        req["_classify"] = desktop.naming_request(req, desktop.project_candidates(self.db))
                    else:
                        req["_desktop"] = desktop.plan(self.root, self.db, req)
                except (OSError, ValueError) as exc:
                    self._save(key, "failed", detail=str(exc)[:220])
                    continue
            cancel = threading.Event()
            worker = threading.Thread(target=self._execute, args=(key, req, cancel), daemon=True)
            self._save(key, "running", event="connecting",
                       detail="识别实际工作项目" if "_classify" in req else "连接本机 Codex")
            self.active[key] = cancel, worker, row["project"]
            worker.start()
            if len(self.active) >= 2:
                return

    def _deliver(self, key, files):
        if not files:
            return []
        plain(self.deliveries)
        dest = self.deliveries / key
        # 同卷目录改名，一起交付；绝不覆盖已有的成果目录。
        if os.path.lexists(dest):
            raise FileExistsError("同编号目录已存在")
        with tempfile.TemporaryDirectory(dir=self.deliveries, prefix=".stage-") as temp:
            stage = Path(temp) / "ready"
            stage.mkdir()
            for f in files:
                enc = "utf-8-sig" if f["name"].lower().endswith(".csv") else "utf-8"
                (stage / f["name"]).write_text(f["content"], encoding=enc, newline="")
            stage.rename(dest)
        return [f["name"] for f in files]

    def _execute(self, key, req, cancel):
        def progress(event, **ids):
            with self.guard:
                if cancel.is_set() and event != "interrupting":
                    return
                label = {"thread": "隔离会话已就绪", "turn": "已交给 Codex",
                         "queued_in_app": "已投递到打开的桌面会话，等待接收",
                         "working": "Codex 正在处理", "interrupting": "已发送停止请求"}[event]
                if event == "thread" and ids.get("desktop_title"):
                    desktop.bind(self.db, req["project"], ids["thread_id"])
                    label = "桌面会话 · " + ids["desktop_title"]
                if ids.get("activity"):
                    label = {"commandExecution":"命令已结束", "fileChange":"已处理文件变更",
                             "webSearch":"已完成检索", "mcpToolCall":"工具调用已结束"}.get(ids["activity"], label)
                self._save(key, detail=label, event=event, **ids)
        try:
            if "_classify" in req:
                with tempfile.TemporaryDirectory(prefix="MusePilot-Name-") as scratch:
                    result = self.run(req["_classify"], Path(scratch), cancel, lambda *a, **kw: None)
                with self.guard:
                    if cancel.is_set():
                        raise codex_io.Cancelled("已停止项目归类，未派单。")
                    name = result["answer"].strip()
                    if (result["question"] or not name or len(name) > 30 or not name.isprintable()
                            or desktop.reserved(name) or re.search(r'[<>:/\\\n\r]|\d{7,}', name)):
                        self._save(key, "question", needs_project=True, detail="等待确认项目，尚未执行",
                                   question="这项工作属于哪个项目？请给出具体名称。")
                        return
                    project = desktop.route_project(self.db, name)
                    self.db.execute("UPDATE jobs SET project=? WHERE id=?", (project, key))
                    self._save(key, "queued", detail="已按工作内容归入「" + project + "」")
                return
            if req.get("_desktop"):
                result = self.run(req, req["_desktop"]["cwd"], cancel, progress)
            else:
                with tempfile.TemporaryDirectory(prefix="MusePilot-") as scratch:
                    result = self.run(req, Path(scratch), cancel, progress)
            with self.guard:
                question = result["question"].strip()
                files = codex_io.validate_files(result["files"])
                check(not files or (req["mode"] == "task" and not question), "此任务不允许生成文件")
                if cancel.is_set():
                    if req.get("_desktop"):
                        self._save(key, "uncertain", answer=result["answer"], question=question,
                                   detail="停止请求与桌面回复同时到达，修改可能已生效，请核对原会话。")
                    else:
                        self._save(key, "cancelled", answer=result["answer"], question=question,
                                   detail="Codex 已回复，交付已取消，未写入附件")
                else:
                    names = ([f["name"] for f in files] if req.get("_desktop") and result.get("delivered")
                             else self._deliver(key, files))
                    self._save(key, "question" if question else "completed", output=files,
                               answer=result["answer"], question=question, files=names,
                               local_files=result.get("local_files", []) if not question else [],
                               detail="需要补充信息" if question else "Codex 已完成，等待 Muse 复核")
        except codex_io.Cancelled as exc:
            with self.guard:
                self._save(key, "cancelled", detail=str(exc))
        except codex_io.Uncertain as exc:
            with self.guard:
                self._save(key, "uncertain", detail=str(exc))
        except (RuntimeError, ValueError, OSError) as exc:
            with self.guard:
                self._save(key, "failed", detail=str(exc)[:300] or "无法交付")
        except Exception as exc:
            with self.guard:
                self._save(key, "uncertain", detail=f"执行异常 {type(exc).__name__}，请核对后再决定")
        finally:
            with self.guard:
                self.active.pop(key, None)

    def _tick(self):
        with self.guard:
            plain(self.root)
            plain(self.mail)
            self.reload_settings()
            if (self.root / "paused").exists():
                self.paused.set()
            else:
                self.paused.clear()
            self._scan()
            self._launch()
            self._flush()

    def _loop(self):
        while not self.closing.wait(0.7):
            try:
                self.error = ""
                self._tick()
            except (OSError, sqlite3.Error, ValueError, RecursionError) as exc:
                self.error = f"请检查通信目录和可用空间：{str(exc)[:120]}"

    def start(self):
        with self.guard:
            self._guide(self.settings)
            if (self.root / "paused").exists():
                self.paused.set()
            self._state, self._beat = None, 0
            self._dirty = {r["id"] for r in self.db.execute("SELECT id FROM jobs")}
            for row in list(self.db.execute("SELECT id FROM jobs WHERE status IN ('running','cancelling')")):
                self._save(row["id"], "uncertain", detail="上次运行意外退出，未自动重发，请核对")
            self._flush()
            self.loop = threading.Thread(target=self._loop, daemon=True)
            self.loop.start()

    def close(self):
        self.closing.set()
        self.loop.join()
        with self.guard:
            workers = [item[1] for item in self.active.values()]
            for key in self.active:
                self.cancel(key)
        for worker in workers:
            worker.join(timeout=18)
        with self.guard:
            for key in self.active:
                self._save(key, "uncertain", detail="关闭时未收到中断回执，请核对")
            try:
                self._flush(online=False)
            finally:
                if not self.active:
                    self.db.close()
