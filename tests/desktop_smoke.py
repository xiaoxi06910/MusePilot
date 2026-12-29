"""Check desktop project routing with a real Codex CLI, stopping before inference."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch

from plugin_smoke import ROOT, prepare, require

sys.path.insert(0, str(ROOT / "plugins" / "musepilot" / "scripts"))
import codex_io
import desktop
from engine import Engine, normalized
from setup_desktop import app_server, configure


def exercise(root):
    group = root / "MUSE"
    with app_server(root) as rpc:
        configure(root, rpc, language="en")
        configure(root, rpc, language="en")
        projects = rpc("project/list")["data"]
        require(len(projects) == 1 and projects[0]["name"] == "MUSE", "Unexpected project list")
        project = projects[0]

    def handoff(number, project_name):
        request = normalized(dict(id=f"sample{number}", project=project_name, origin="phone",
                                  original=f"Sample {number}", mode="discuss"))
        owner = Engine(root)
        cancel = Event()
        try:
            route = desktop.plan(root, owner.db, request)
            require(route["cwd"] == group and not route["execute"], "Unexpected working directory or mode")

            def progress(event, **values):
                require(event == "thread", "Unexpected model activity")
                cancel.set()
                tid = values["thread_id"]
                desktop.bind(owner.db, project_name, tid)
                # Inspect the external-message envelope locally. The adapter sees cancellation before turn/start.
                packet = desktop.turn(route, tid, desktop.message(request))
                require(packet["threadId"] == tid and packet["input"] == [] and
                        packet["toolOutput"]["kind"] == "delegation" and
                        packet["toolOutput"]["output"] == request["original"], "Wrong handoff envelope")

            try:
                codex_io.run(request | {"_desktop": route}, group, cancel, progress)
            except codex_io.Cancelled:
                require(cancel.is_set(), "Cancelled before the thread was ready")
            else:
                raise RuntimeError("The dry run did not stop")
            return desktop.plan(root, owner.db, request)
        finally:
            owner.db.close()

    first = handoff(1, "Publishing")
    second = handoff(2, "物流")
    require(first["thread_id"] != second["thread_id"] and first["work"] != second["work"],
            "Unrelated projects shared a thread or work directory")

    def verify(rpc, route, title):
        thread = rpc("thread/read", threadId=route["thread_id"], includeTurns=True)["thread"]
        require(thread["projectId"] == project["id"] and Path(thread["cwd"]).resolve() == group,
                "Thread escaped the common Muse project")
        require(thread["name"] == title and thread["id"] == route["thread_id"], "Title or ID changed")
        require(not thread["ephemeral"] and thread["turns"] == [], "Expected a persistent empty thread")

    with app_server(root) as rpc:
        verify(rpc, first, "Publishing")
        verify(rpc, second, "物流")
        rpc("thread/name/set", threadId=first["thread_id"], name="Edited title")
    resumed = handoff(3, "Publishing")
    require(resumed["thread_id"] == first["thread_id"] and resumed["work"] == first["work"],
            "Resuming created a duplicate thread or work directory")
    with app_server(root) as rpc:
        verify(rpc, resumed, "Edited title")
        verify(rpc, second, "物流")


if __name__ == "__main__":
    try:
        with TemporaryDirectory(prefix="musepilot desktop ") as folder:
            root = Path(folder).resolve()
            _, env = prepare(root)
            with patch.dict(os.environ, env, clear=True):
                exercise(root)
    except Exception as exc:
        sys.exit(f"FAIL: desktop smoke test ({type(exc).__name__})")
    print("PASS: one Muse project, shared cwd, distinct workspaces and threads, title and ID preserved on resume. No model turn.")
