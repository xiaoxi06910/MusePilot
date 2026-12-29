# Handoff protocol · 通信与隐私

## Boundary · 边界

MusePilot is a local Codex plugin for a single trusted Windows account. It does not provide a network service or a cloud relay. The bundled MCP process communicates over stdio. Each Codex client may create a process. A nonblocking file lock selects one receiver. The receiver is enabled after an explicit connection request. Another hosting session can take over when the previous session ends.

A local process that can write to the mailbox can submit work, consume usage or create a receipt. A phone label, task ID or receipt token cannot authenticate the sender. Do not use this design on a shared or untrusted account. The user-facing assistants may each process data online. Do not include secrets. No telemetry layer is added by this plugin.

本机账户下能写入通信目录的应用可能投递任务。设备来源由 Muse 标注，不能证明是谁在操作。插件不会登录 Muse，不获取浏览器会话，不读取其他聊天。启用“仅手机标注”后，新任务和派发前的排队任务都要符合该条件。已有记录不会因切换规则而自动重跑。暂停和取消是独立控制操作。工具调用仍遵守宿主权限。

## Files · 文件

The private root is `%LOCALAPPDATA%\MusePilot`. Keep it out of version control, public folders and shared drives.

| Path | Purpose / 用途 |
|---|---|
| `mail/START.txt` | Localized one-time handoff guide / Muse 本机接入约定 |
| `mail/SPACE.txt` | Optional private Space template / 可选私人看板提示词 |
| `mail/index.json` | Last heartbeat, pause state and 50 recent IDs / 心跳与近期索引 |
| `mail/send-<id>.json` | One complete UTF-8 task / 原话与整理稿 |
| `mail/reply-<id>.json` | Events, text, questions, file names and receipt / 状态与结果 |
| `mail/ack-<id>.json` | Receipt with the reply’s token / 读回确认 |
| `mail/cancel-<id>.json` | Cancel by task ID / 取消请求 |
| `tasks.sqlite` | Local journal including prompts and text attachments / 本地历史 |
| `deliveries/<id>/` | New output directory for this ID / 交付文件 |
| `report.html` | Private snapshot created on request / 本机报告，含原话与文件预览 |

The report contains up to 100 recent jobs and their eligible text previews. After it is requested, the receiver updates it on job changes. Refresh the local page to see the new version. The report is separate from a Muse Space. Do not publish or forward the report.

## Lifecycle · 任务流程

Example content for a single `send-sample27.json`. Only use fictional text during setup.

```json
{
  "id": "sample27",
  "project": "Reading room",
  "origin": "unknown",
  "mode": "discuss",
  "original": "How should we check the books? No edits yet.",
  "prompt": "Suggest a short counting procedure. No files."
}
```

Modes are `discuss`, `review` and `task`. Only task mode can produce new files. Valid origins are `phone`, `computer` and `unknown`. IDs contain 6–48 lowercase ASCII letters, digits, hyphens or underscores and start with a letter or digit. Reuse the original ID only when checking the same job. A changed payload with an existing ID is rejected.

Each project runs one job at a time. Up to two projects can proceed in parallel. A follow-up uses a new ID and the prior ID in `parent`. Only a completed job or question in the same project can be a parent. Up to four prior turns, truncated if needed, and the most recent available attachments are included. Mark automatic corrections with `revision: true` after a changes receipt. At most two such rounds are accepted on a chain.

Terminal results include completed, question, cancelled, failed and uncertain. The sender copies the matching response token into an acknowledgment containing id, token, receipt and review. A completed job may receive read, accepted or changes. Other results allow read only. Never equate a finished Codex response with a delivered phone notification.

支持 UTF-8 文本附件，扩展名为 txt、md、json、csv、py、js、ts、css、html。每次最多 4 份，单份 48 KiB，合计 96 KiB。整份请求最大 180 KiB。这些是传输限制，模型上下文仍可能截断内容。报告只读展示文本，不执行代码或表格公式。交付文件如需用其他程序打开，先检查内容。

卸载会保留数据。停止所有承载插件的 Codex 会话后，可自行备份并清理本机目录。不要只清空数据库却保留待投递的文件，否则旧任务可能再次入队。
