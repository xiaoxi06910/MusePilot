"""Manual Windows setup for read-only MUSE grouping. Run after closing all receivers."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
from threading import Thread
import uuid

import codex_io
from engine import DEFAULT_LANGUAGE, Engine, atomic, check, directory, encode, plain, read_text, unique


@contextmanager
def app_server(cwd):
    """Local stdio client. Initializing and listing projects never starts a chat."""
    with subprocess.Popen([codex_io._exe(), "app-server", "--stdio", "--disable", "plugins"],
                          cwd=cwd, stdin=subprocess.PIPE, env=dict(os.environ, MUSEPILOT_NO_INBOX="1"),
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as proc:
        inbox = Queue()

        def receive():
            for line in proc.stdout:
                inbox.put(line)
            inbox.put(None)

        Thread(target=receive, daemon=True).start()
        seq = 0

        def rpc(method, **params):
            nonlocal seq
            seq += 1
            message = dict(method=method, params=params)
            if method != "initialized":
                message["id"] = seq
            proc.stdin.write(json.dumps(message).encode() + b"\n")
            proc.stdin.flush()
            while "id" in message:
                line = inbox.get(timeout=20)
                check(line is not None, "App Server disconnected")
                event = json.loads(line)
                if event.get("id") == seq:
                    check("result" in event, f"App Server rejected {method}")
                    return event["result"]

        try:
            rpc("initialize", clientInfo=dict(name="musepilot_desktop_setup", version="0.2.0"),
                capabilities=dict(experimentalApi=True))
            rpc("initialized")
            yield rpc
        finally:
            proc.stdin.close()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def find_project(rpc):
    matches, cursor = [], None
    while True:
        page = rpc("project/list", limit=100, cursor=cursor)
        matches.extend(p for p in page["data"] if p["name"].strip().casefold() == "muse")
        cursor = page.get("nextCursor")
        if not cursor:
            break
    check(len(matches) <= 1, "Multiple MUSE projects. Resolve duplicates first. / 存在多个同名 MUSE 项目，请先核对。")
    return matches[0] if matches else None


def configure(root, rpc, language=None):
    """Hold the receiver lock while validating and committing the three local settings."""
    policy, sidebar, prefs = (root / name for name in ("desktop.json", "sidebar.json", "settings.json"))
    existing = os.path.lexists(policy)
    check(existing == os.path.lexists(sidebar), "Partial desktop setup. / 已有桌面分组配置不完整，未覆盖。")
    workspace = root / "projects"
    options = dict(workspace=str(workspace), task_access="read-only")
    if existing:
        check(json.loads(read_text(policy, 4096), object_pairs_hook=unique) == options,
              "Different desktop.json. / 已有 desktop.json 配置不同，未覆盖。")
    saved = dict(language=DEFAULT_LANGUAGE, muse="Muse", codex="Codex", preferences="")
    if os.path.lexists(prefs):
        saved = json.loads(read_text(prefs, 32768), object_pairs_hook=unique)
        check(isinstance(saved, dict), "Invalid settings.json / 设置文件格式错误")
        saved = Engine._settings(**saved)
    settings = Engine._settings(**{**saved, "language": language or saved["language"], "phone_only": True})

    project = find_project(rpc)
    check(project or not existing, "Bound MUSE project not found. / 已绑定的 MUSE 项目不存在，未覆盖。")
    roots = project["roots"] if project else []
    check(len(roots) <= 1, "Multiple workspace roots. / MUSE 有多个工作根目录，请先核对。")
    folder = Path(roots[0]["path"]) if roots else root / "MUSE"
    if roots:
        check(folder.is_absolute() and not folder.drive.startswith("\\\\") and folder.name.casefold() == "muse"
              and folder.is_dir() and folder.resolve() == folder, "Incompatible MUSE root. / MUSE 根目录不兼容。")
        plain(folder)
    if existing:
        expected = dict(projectId=project["id"], root=str(folder))
        check(json.loads(read_text(sidebar, 4096), object_pairs_hook=unique) == expected,
              "Different sidebar.json. / 已有 sidebar.json 配置不同，未覆盖。")
    if not roots:
        directory(folder)
        check(project or not any(folder.iterdir()),
              "The private MUSE folder is not empty. / 私有 MUSE 目录非空，未绑定。")
    directory(workspace)
    if not project:
        key = uuid.uuid5(uuid.NAMESPACE_URL, "musepilot://desktop/" + str(folder).casefold())
        project = rpc("project/create", name="MUSE", roots=[{"path": str(folder)}],
                      idempotencyKey=str(key))["project"]
        check(project["name"] == "MUSE" and project["roots"] == [{"path": str(folder)}],
              "Unexpected project. / 创建后的项目信息不符。")
    check(str(uuid.UUID(project["id"])) == project["id"], "Invalid MUSE project ID.")
    if not existing:
        # The receiver checks desktop.json. Write it last, never replace either binding.
        with sidebar.open("x", encoding="utf-8") as f:
            f.write(encode(dict(projectId=project["id"], root=str(folder))))
    if settings != saved:
        atomic(prefs, encode(settings))
    if not existing:
        with policy.open("x", encoding="utf-8") as f:
            f.write(encode(options))
    return settings["language"]


def setup(language=None):
    check(os.name == "nt", "Requires Windows. / 仅支持 Windows。")
    import msvcrt
    base = Path(os.environ["LOCALAPPDATA"])
    check(base.is_absolute() and not base.drive.startswith("\\\\") and base.resolve() == base,
          "Expected a local application data folder. / 需要本机应用数据目录。")
    root = directory(base / "MusePilot")
    lock = root / "session.lock"
    if os.path.lexists(lock):
        plain(lock)
    with lock.open("a+b") as f:
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise ValueError("Close all MusePilot receivers first. / 请先关闭所有承载 MusePilot 的会话。") from None
        with app_server(root) as rpc:
            return configure(root, rpc, language)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--language", choices=("en", "zh-CN"), help="Interface language / 界面语言")
    try:
        lang = setup(parser.parse_args().language)
    except (ValueError, RuntimeError) as exc:
        sys.exit(str(exc))
    except (OSError, KeyError, TypeError, Empty, subprocess.SubprocessError):
        sys.exit("Check Codex, file access and settings. / 请检查 Codex、文件权限和已有配置。")
    print("MUSE ready. Read-only and phone-only. No receiver started." if lang == "en" else
          "MUSE 分组已就绪。仅接收手机标记任务，桌面会话只读。未启动接收端。")
