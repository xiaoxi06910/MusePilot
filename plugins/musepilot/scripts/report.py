"""Build a local, self-contained task report. No HTML from agents is trusted."""
import json
from pathlib import Path
from engine import atomic, now, plain

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "report.html"


def render(data):
    template = TEMPLATE.read_text(encoding="utf-8")
    if template.count("__MUSEPILOT_JSON__") != 1:
        raise ValueError("Invalid report template")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return template.replace("__MUSEPILOT_JSON__", payload)


def records(engine):
    jobs = engine.snapshot()[:100]
    for task in jobs:
        task["previews"] = {}
        for name in task["files"]:
            try:
                task["previews"][name] = engine.preview(task["id"], name)
            except (OSError, ValueError):
                continue
    return jobs


def publish(engine):
    with engine.guard:
        plain(engine.root)
        path = engine.root / "report.html"
        page = render(dict(demo=False, lang=engine.settings["language"], updated=now(), tasks=records(engine)))
        atomic(path, page)
        return path
