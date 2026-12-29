"""Rebuild the public offline demo from synthetic records only."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "plugins" / "musepilot" / "scripts"))

from demo import sample
from report import render, records


def examples(language):
    with TemporaryDirectory() as root:
        app = sample(Path(root), language)
        try:
            return records(app)
        finally:
            app.db.close()


if __name__ == "__main__":
    target = ROOT / "docs" / "demo.html"
    target.parent.mkdir(exist_ok=True)
    target.write_text(render(dict(demo=True, lang="en", updated="2026-05-18 09:35:18",
                                  tasks_en=examples("en"), tasks_zh=examples("zh-CN"))),
                      encoding="utf-8", newline="\n")
