# Handoff protocol · 通信与隐私

## Boundary · 边界

MusePilot is a local Codex plugin for a single trusted Windows account. It does not provide a network service or a cloud relay. The bundled MCP process communicates over stdio. Each Codex client may create a process. A nonblocking file lock selects one receiver. The receiver is enabled after an explicit connection request. Another hosting session can take over when the previous session ends.

A local process that can write to the mailbox can submit work, consume usage or create a receipt. A phone label, task ID or receipt token cannot authenticate the sender. Do not use this design on a shared or untrusted account. The user-facing assistants may each process data online. Do not include secrets. No telemetry layer is added by this plugin.

本机账户下能写入通信目录的应用可能投递任务。设备来源由 Muse 标注，不能证明是谁在操作。插件不会登录 Muse，不获取浏览器会话。启用“仅手机标注”后，新任务和派发前的排队任务都要符合该条件。已有记录不会因切换规则而自动重跑。暂停和取消是独立控制操作。

## Execution and history · 执行与历史

The default receiver uses temporary, read-only Codex threads. The optional setup enables persistent read-only project chats, phone filtering and a shared MUSE sidebar group. These chats remain in Codex history. Their working directory identifies the group. Each project has its own thread ID and work folder. Folder separation organizes work and does not enforce isolation in full-access mode. Only task mode can return generated files. In read-only mode the receiver writes validated text output under the job ID.

**Check existing machine policy before upgrading.** A local `desktop.json` set to `full` persists across upgrades. Only a `task` with the phone label and the filter enabled qualifies. This policy can start a Codex turn with `danger-full-access` and `approvalPolicy=never`. It permits file changes, commands and network access without individual approvals. Anyone able to write to the local mailbox can spoof that label. Incoming task fields cannot configure this policy. Neither the installer nor the sidebar script opts into it.

分组模式下，按实际项目名分配会话。只有明确续做时才用 `parent`。若收到通用测试名，插件可额外调用一次只读模型，依据原话和候选项目名归类。无法确认时返回追问。归类和执行都会使用账号额度。桌面会话内容保存在 Codex 历史中。只读会话通过接收端交付经验证的新文本文件。

完整权限仅适用于本机此前明确配置了 `full` 且开启手机来源筛选的执行任务。**本机通信目录可被写入时，手机标记也可能被伪造。** 完整权限允许无需逐次审批地操作文件、执行命令和联网，独立工作目录不能限制这些权限。讨论和复核仍走只读流程。若原会话正在使用，只有符合条件的执行任务可尝试投递一条带任务编号的收件通知。接收端核对该会话读取了对应任务才认领回复。无法核实时检查原会话，切勿自动重派。取消不回滚已经发生的操作。

## Files · 文件

The private root is `%LOCALAPPDATA%\MusePilot`. Keep it out of version control, public folders and shared drives.

| Path | Purpose / 用途 |
|---|---|
| `mail/START.txt` | Localized one-time handoff guide / Muse 本机接入约定 |
| `mail/SPACE.txt` | Optional private Space template / 可选私人看板提示词 |
| `mail/index.json` | Last heartbeat, pause state and 50 recent IDs / 心跳与近期索引 |
| `mail/board.json` | Rebuildable task index with private project names / 可重建的本机任务索引 |
| `mail/send-<id>.json` | One complete UTF-8 task / 原话与整理稿 |
| `mail/reply-<id>.json` | Events, text, questions, file names and receipt / 状态与结果 |
| `mail/ack-<id>.json` | Receipt with the reply’s token / 读回确认 |
| `mail/cancel-<id>.json` | Cancel by task ID / 取消请求 |
| `tasks.sqlite` | Local journal including prompts and text attachments / 本地历史 |
| `desktop.json`, `sidebar.json` | Optional local access policy and project binding / 本机权限和分组绑定 |
| `deliveries/<id>/` | New output directory for this ID / 交付文件 |
| `report.html` | Private snapshot created on request / 本机报告，含原话与文件预览 |

The report contains up to 100 recent jobs and their eligible text previews. After it is requested, the receiver updates it on job changes. Refresh the local page to see the new version. The report is separate from a Muse Space. Do not publish or forward the report.

## Checking the board · 核对协作台

The `board` tool reads the journal. It accepts a zero-based `offset` and `limit` from 1 to 100 (default 20). Follow `next_offset` until it is null. The file contains all rows in reverse creation order. Schema 1 includes `updated`, `counts` and `tasks`. Each row contains IDs, project, origin, mode, state, times, receipt, answer presence, file count and event codes with timestamps. Project names can be sensitive. The index excludes message bodies, filenames, receipt tokens and thread links. `has_answer` records any nonempty answer. Both `text_results` and the delivery view count only completed task-mode text results with an answer, no open question and no files. Check the receipt separately.

接收端约每 10 秒更新一次心跳。发现任务索引或最近 50 条任务的回复文件缺失时，从本机历史重建。重启接收端会重建全部回复。该机制不能恢复已删除的数据库、成果原件或 Muse 私人空间。索引不含原话或提示词。授权后可通过 `history` 按编号核对详情。旁聊按接入约定跟踪约两分钟，超时后按原编号再查。心跳过期或查不到回复时应报告待核实。

The Space and side-chat templates are instructions for Muse. The plugin cannot watch or write to that Space directly. Check the selected Space, filters and access first. Obtain approval for the proposed restoration, preserve manual notes, update existing entries by ID and verify the result in Muse. Never re-run a task to repopulate a view.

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
