"""Exercise the installed plugin with Codex stdio. Uses no account or model turn."""
import json
import os
from pathlib import Path
from queue import Empty, Queue
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic

ROOT = Path(__file__).resolve().parents[1]
MARKET = "musepilot-kit"
PLUGIN = f"musepilot@{MARKET}"
TOOLS = {"status", "history", "board", "connect", "settings", "cancel", "pause", "diagnose"}


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def prepare(tmp):
    repo = tmp / "fixture"
    marketplace = Path(".agents/plugins/marketplace.json")
    (repo / marketplace.parent).mkdir(parents=True)
    shutil.copyfile(ROOT / marketplace, repo / marketplace)
    plugin = Path("plugins/musepilot")
    shutil.copytree(ROOT / plugin, repo / plugin, ignore=shutil.ignore_patterns("__pycache__"))
    server = repo / plugin / "scripts/server.py"
    # The MCP host may filter the parent environment. Force this copy to stay in the fixture.
    server.write_text("import os\nos.environ['LOCALAPPDATA'] = " + ascii(str(tmp)) + "\n" +
                      server.read_text(encoding="utf-8-sig"), encoding="utf-8")
    env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "WINDIR", "PATHEXT", "COMSPEC") if k in os.environ}
    for key in ("APPDATA", "LOCALAPPDATA", "HOME", "USERPROFILE", "TMP", "TEMP", "TMPDIR"):
        env[key] = str(tmp)
    home = tmp / "codex"
    home.mkdir()
    env["CODEX_HOME"] = str(home)
    env["OPENAI_BASE_URL"] = "http://127.0.0.1:1/v1"
    env["HTTPS_PROXY"] = env["HTTP_PROXY"] = env["ALL_PROXY"] = "http://127.0.0.1:1"
    (home / "config.toml").write_text('cli_auth_credentials_store="file"\n'
                                      'mcp_oauth_credentials_store="file"\n'
                                      '[analytics]\nenabled=false\n', encoding="utf-8")
    return repo, env


def exercise(process, cwd):
    inbox = Queue()

    def read():
        for line in process.stdout:
            inbox.put(line)
        inbox.put(None)

    Thread(target=read, daemon=True).start()

    def rpc(number, method, **params):
        request = {"method": method, "params": params}
        if number:
            request["id"] = number
        process.stdin.write(json.dumps(request).encode() + b"\n")
        process.stdin.flush()
        deadline = monotonic() + 30
        while number:
            try:
                line = inbox.get(timeout=max(0, deadline - monotonic()))
            except Empty:
                raise RuntimeError(f"Timeout during {method}") from None
            require(line is not None, f"Disconnected during {method}")
            event = json.loads(line)
            if event.get("id") == number:
                require("result" in event, f"RPC failed during {method}")
                return event["result"]

    rpc(1, "initialize", clientInfo={"name": "musepilot_smoke", "version": "1.0"},
        capabilities={"experimentalApi": True})
    rpc(None, "initialized")
    info = rpc(2, "thread/start", cwd=str(cwd), sandbox="read-only", approvalPolicy="never", ephemeral=True)
    require(info["thread"]["ephemeral"] and info["sandbox"]["type"] == "readOnly", "Unexpected thread settings")
    thread = info["thread"]["id"]
    rows = rpc(3, "mcpServerStatus/list", threadId=thread, serverName="musepilot")["data"]
    tools = next((row["tools"] for row in rows if row["name"] == "musepilot"), {})
    require(set(tools) == TOOLS, "Unexpected MusePilot MCP tool list")

    def call(number, tool):
        result = rpc(number, "mcpServer/tool/call", threadId=thread, server="musepilot", tool=tool, arguments={})
        require(not result.get("isError"), f"MCP failed during {tool}")
        return result.get("structuredContent") or json.loads(result["content"][0]["text"])

    status = call(4, "status")
    require(status.get("online") is False and status.get("enabled") is False,
            "Fresh plugin should start offline with intake disabled")
    manifest = json.loads((ROOT / "plugins/musepilot/plugin.json").read_text(encoding="utf-8"))
    require(status.get("plugin_version") == manifest["version"], "Installed server version mismatch")
    require(status.get("space_sync") is False and status.get("receiver_space_sync") is False
            and call(7, "settings").get("space_sync") is False, "Private Space updates must be opt-in")
    require(call(5, "history").get("tasks") == [], "Fresh plugin should have no tasks")
    result = call(6, "board")
    require(result["schema"] == 1 and result["counts"]["tasks"] == 0, "Invalid blank board")
    require((cwd / "MusePilot").is_dir() and not (cwd / "MusePilot" / "connected").exists(),
            "Unexpected data location or connection state")


def smoke(tmp, exe):
    repo, env = prepare(tmp)
    options = dict(cwd=tmp, env=env, stderr=subprocess.DEVNULL, stdout=subprocess.PIPE,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def plugin(*args):
        result = subprocess.run([exe, "plugin", *args, "--json"], stdin=subprocess.DEVNULL,
                                timeout=30, **options)
        require(result.returncode == 0, f"CLI failed during plugin {args[0]}")
        return json.loads(result.stdout)

    added = plugin("marketplace", "add", str(repo))
    require(added["marketplaceName"] == MARKET, "Unexpected marketplace")
    try:
        installed = plugin("add", PLUGIN)
        require(Path(installed["installedPath"]).resolve().is_relative_to(tmp), "Plugin cache escaped test root")
        try:
            listing = plugin("list", "--marketplace", MARKET)["installed"]
            require(any(p["pluginId"] == PLUGIN and p["enabled"] for p in listing), "Plugin not enabled")
            with subprocess.Popen([exe, "app-server", "--stdio"], stdin=subprocess.PIPE, **options) as process:
                try:
                    exercise(process, tmp)
                finally:
                    process.stdin.close()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
        finally:
            require(plugin("remove", PLUGIN)["pluginId"] == PLUGIN, "Plugin removal failed")
    finally:
        removed = plugin("marketplace", "remove", MARKET)
        require(removed["marketplaceName"] == MARKET, "Marketplace removal failed")


if __name__ == "__main__":
    try:
        binary = shutil.which("codex.exe" if os.name == "nt" else "codex")
        if not binary:
            raise RuntimeError("Add the native Codex CLI to PATH before running this check")
        with TemporaryDirectory(prefix="musepilot smoke ") as folder:
            smoke(Path(folder).resolve(), str(Path(binary).resolve()))
    except Exception as err:
        # Never print raw CLI errors, absolute paths or session identifiers.
        detail = str(err) if type(err) is RuntimeError else type(err).__name__
        sys.exit(f"FAIL: {detail}")
    print("PASS: install, plugin list, eight MCP tools, offline status, empty history, board and removal. No model turn.")
