"""Local-only diagnostics. No model turn, live mailbox or Muse message."""

import json
import os
from pathlib import Path
import re
import secrets
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep

import codex_io
from engine import Engine, atomic, encode


def _command(*args, capture=True):
    return subprocess.run(
        args, stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
        timeout=8, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def _muse_version():
    powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    result = _command(
        str(powershell), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command",
        "Get-AppxPackage -Name Facebook.Muse -ErrorAction Stop | ForEach-Object "
        "{ $_.Version.ToString() + [char]32 + $_.Status.ToString() }",
    )
    match = re.fullmatch(rb"(\d+(?:\.\d+){3}) Ok", result.stdout.strip())
    return match[1].decode() if result.returncode == 0 and match else None


def _loopback(root):
    """Exercise both directions of the production file protocol in a disposable directory."""
    key = "check" + secrets.token_hex(4)

    def echo(request, cwd, cancel, progress):
        return {"answer": request["original"], "question": "", "files": []}

    worker = Engine(root, run=echo)
    try:
        worker.start()
        body = dict(id=key, project="Demo", mode="discuss", original=key)
        atomic(worker.mail / f"send-{key}.json", encode(body))
        reply = worker.mail / f"reply-{key}.json"
        end = monotonic() + 8
        ack = None
        while monotonic() < end:
            if reply.exists():
                record = json.loads(reply.read_text(encoding="utf-8"))
                if record["status"] == "completed" and record["answer"] == key:
                    if ack is None:
                        ack = dict(id=key, token=record["token"], receipt="read", review="Demo")
                        atomic(worker.mail / f"ack-{key}.json", encode(ack))
                    elif record["receipt"] == "read" and record["token"] == ack["token"]:
                        return True
            sleep(0.1)
        return False
    finally:
        if hasattr(worker, "loop"):
            worker.close()
        else:
            worker.db.close()


def check(lang="zh-CN") -> list[tuple[str, str, str]]:
    """Only allowlisted version numbers are returned from subprocesses."""
    def tr(zh, en):
        return en if lang == "en" else zh

    rows = []
    try:
        version = _muse_version()
    except (KeyError, OSError, subprocess.SubprocessError):
        version = None
    if version:
        rows.append(("Muse", "ok", tr(f"已安装 {version}，未核实登录与文件权限",
                                      f"{version} installed. Sign-in and file access unverified.")))
    else:
        rows.append(("Muse", "warn", tr("未确认 Windows 商店版安装状态", "Windows Store installation not confirmed.")))

    try:
        exe = codex_io._exe()
        version = _command(exe, "--version")
        match = re.fullmatch(rb"codex-cli (\d+(?:\.\d+){2}(?:-(?:alpha|beta|rc|dev|preview)[.\d]*)?)",
                             version.stdout.strip())
        if version.returncode != 0 or not match:
            raise RuntimeError
    except (OSError, RuntimeError, subprocess.SubprocessError):
        rows.append(("Codex CLI", "error", tr("请检查 Codex 的安装和版本", "Check the Codex installation and version.")))
    else:
        rows.append(("Codex CLI", "ok", match[1].decode()))
        label = tr("登录状态", "Sign-in")
        try:
            signed_in = _command(exe, "login", "status", capture=False).returncode == 0
        except (OSError, subprocess.SubprocessError):
            signed_in = False
        if signed_in:
            rows.append((label, "ok", tr("Codex 已登录", "Codex is signed in.")))
        else:
            rows.append((label, "warn", tr("请在 Codex 中检查登录状态", "Check your sign-in in Codex.")))
        label = tr("隔离会话", "App Server")
        try:
            with TemporaryDirectory(prefix="MusePilot-Probe-") as tmp:
                codex_io.probe(Path(tmp))
        except (OSError, RuntimeError, subprocess.SubprocessError):
            rows.append((label, "error", tr("未能确认隔离，检查 Codex 版本", "Isolation not confirmed. Check your Codex version.")))
        else:
            rows.append((label, "ok", tr("只读、临时、无工具，未发起推理", "Read-only, temporary, no tools. No model turn.")))

    try:
        with TemporaryDirectory(prefix="MusePilot-Echo-") as tmp:
            passed = _loopback(Path(tmp))
    except Exception:
        # OS and database exceptions can contain personal paths and must stay out of the report.
        passed = False
    label = tr("模拟回环", "Local simulation")
    if passed:
        rows.append((label, "ok", tr("文件收发及回执正常，未连接真实 Muse", "File exchange and receipt passed. No live Muse test.")))
    else:
        rows.append((label, "error", tr("检查本机临时目录和可用空间", "Check temporary folder access and available space.")))
    return rows
