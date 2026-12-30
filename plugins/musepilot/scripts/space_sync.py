"""One private Space packet per enrolled phone job. No network or Space credentials."""
import json
import re

import desktop


# Never copy a raw Codex reply or tool envelope into a Space. In particular, it can
# include identifiers, access tokens, Windows paths and unapproved input files.
_SECRET = re.compile(
    r"(?i)-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|\b(?:sk-(?:proj-)?|gh[pousr]_|github_pat_)[\w-]{16,}"
    r"|\bBearer\s+[\w./+=-]{8,}|(?:passwords?|passphrase|api[_ -]?key|access[_ -]?token|refresh[_ -]?token"
    r"|secret|令牌|密钥|回执码|密码)\s*['\"]?\s*[:=：]\s*['\"]?\S+"
    r"|https?://[^\s?#]+[?&][^\s]*(?:token|signature|key|code|sig)=")
_PATH = re.compile(r"(?i)(?:(?<![a-z0-9])[a-z]:[\\/]|\\\\[^\\\s]+\\|file:/|codex://|/(?:home|Users|mnt|private|var)/)")
_LINK = re.compile(r"\[([^\]\r\n]+)\]\(<?(?:[A-Za-z]:[\\/]|file:/|codex://|/(?:Users|home|mnt)/)[^)\r\n]*\)")


def packet(row):
    """Read the accepted request and outputs from the journal, never from mutable send files."""
    req, info = json.loads(row["req"]), json.loads(row["info"])
    if not info.get("space") or req.get("origin") != "phone" or req.get("no_space"):
        raise ValueError("Space export not authorized for this task")
    withheld = []

    def safe(field, value):
        if field == "answer":
            value = _LINK.sub(r"\1", value)
        if (_PATH.search(value) or _SECRET.search(value)
                or (info.get("token") and info["token"] in value)):
            withheld.append(field)
            return ""
        return value

    events = [dict(seq=n, at=e["at"], code=e["code"], detail=safe("events." + str(n), e["detail"]))
              for n, e in enumerate(info["events"], 1)]
    files = []
    if row["status"] == "completed" and req["mode"] == "task" and not info["question"]:
        for file in json.loads(row["output"] or "[]"):
            name, content = file["name"], file["content"]
            if not desktop._delivery_name(name) or not safe("filename", name):
                withheld.append("file")
                continue
            item = dict(name=name, bytes=len(content.encode("utf-8")))
            if safe("file:" + name, content) or content == "":
                item["content"] = content
            else:
                item["withheld"] = True
            files.append(item)
        for item in info.get("local_files", []):
            if desktop._delivery_name(item["name"]) and safe("filename", item["name"]):
                files.append(dict(name=item["name"], bytes=item["bytes"], local_only=True))

    return dict(schema=1, id=row["id"], version=len(events), project=safe("project", row["project"]),
                parent=req["parent"], origin="phone", mode=req["mode"], created=info["created"],
                updated=info["updated"], status=row["status"], original=safe("original", req["original"]),
                prompt=safe("prompt", req["prompt"]), events=events, answer=safe("answer", info["answer"]),
                question=safe("question", info["question"]), receipt=info["receipt"],
                files=files, withheld=sorted(set(withheld)))


def verify(row, readback):
    """A Muse read-back report is separate from the task receipt. Never promotes job status."""
    expected = packet(row)
    keys = {"id", "version", "stage", "prompt_chars", "answer_chars", "files"}
    if (not isinstance(readback, dict) or set(readback) != keys or readback["id"] != expected["id"]
            or any(type(readback[k]) is not int or readback[k] < 0
                   for k in ("version", "prompt_chars", "answer_chars"))
            or not isinstance(readback["files"], list)
            or not all(isinstance(name, str) for name in readback["files"])):
        raise ValueError("Invalid Space read-back / 请按约定提供协作台回读数据")
    if readback["version"] < expected["version"]:
        return None  # A later event has already arrived. Never roll back.
    if (readback["version"] != expected["version"] or readback["stage"] != expected["status"]
            or readback["prompt_chars"] != len(expected["prompt"])
            or readback["answer_chars"] != len(expected["answer"])):
        raise ValueError("Space version, stage or text length mismatch / 请重新核对版本、状态和完整正文")
    names = {f["name"] for f in expected["files"] if "content" in f}
    actual = set(readback["files"])
    if not actual <= names or len(actual) != len(readback["files"]):
        raise ValueError("Space delivery list mismatch / 协作台交付清单不符")
    return "partial" if expected["withheld"] or len(actual) != len(expected["files"]) else "reported"
