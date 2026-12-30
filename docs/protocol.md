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
| `mail/SPACE.txt` | Private Space instructions / 私人协作台说明 |
| `mail/index.json` | Last heartbeat, pause state and 50 recent IDs / 心跳与近期索引 |
| `mail/board.json` | Rebuildable task index with private project names / 可重建的本机任务索引 |
| `mail/send-<id>.json` | One complete UTF-8 task / 原话与整理稿 |
| `mail/reply-<id>.json` | Events, text, questions, file names and receipt / 状态与结果 |
| `mail/ack-<id>.json` | Receipt with the reply’s token / 读回确认 |
| `mail/space-<id>.json` | Private task and deliverables for Muse, after opt-in / 已授权手机单的协作台数据 |
| `mail/synced-<id>.json` | Muse’s separate read-back report / 协作台回读结果 |
| `space-sync.enabled` | Local opt-in, outside the mail folder / 本机开关，默认关闭 |
| `mail/cancel-<id>.json` | Cancel by task ID / 取消请求 |
| `tasks.sqlite` | Local journal including prompts and text attachments / 本地历史 |
| `desktop.json`, `sidebar.json` | Optional local access policy and project binding / 本机权限和分组绑定 |
| `deliveries/<id>/` | New output directory for this ID / 交付文件 |

## Checking the board · 核对协作台

The `board` tool reads the journal. It accepts a zero-based `offset` and `limit` from 1 to 100 (default 20). Follow `next_offset` until it is null. `mail/board.json` lists all rows in reverse creation order. Schema 1 includes `updated`, `counts` and `tasks`. Each row contains IDs, project, origin, mode, state, times, receipt, answer presence, file count and event codes with timestamps. Project names can be sensitive. The index excludes message bodies, filenames, receipt tokens and thread links. `has_answer` records any nonempty answer. `text_results` counts completed task-mode replies with an answer, no open question and no files. Muse should check the requested deliverable before listing a text draft in the Space. Check the receipt separately.

接收端约每 10 秒更新一次心跳。发现任务索引或最近 50 条任务的回复文件缺失时，从本机历史重建。重启接收端会重建全部回复。该机制不能恢复已删除的数据库、成果原件或 Muse 私人空间。索引不含原话或提示词。授权后可通过 `history` 按编号核对详情。自动跟进的手机单由 Muse 在本次任务中跟踪至终态和验收。其他任务通常跟踪约两分钟，超时后按原编号再查。心跳过期或查不到回复时将状态标为待核实。

Use one designated private Muse Space for task records, projects and deliveries. Muse follows the Space and side-chat instructions within the permissions granted by the user. The plugin cannot watch or write to that Space directly. Check the selected Space, filters and access first. Obtain approval for the proposed restoration, preserve manual notes, update existing entries by ID and verify the result in Muse. Never re-run a task to repopulate a view.

## Private Space updates · 私人协作台自动跟进

Use `settings(space_sync=true)` only after the owner has designated a private Space, asked Muse to update and verify it, and approved storing full briefs and deliverables. Check both `space_sync` and `receiver_space_sync` in a new session. The receiver uses no cloud login. It prepares a JSON file in the mailbox. Muse must have working PC file tools and access to the original private Space. Enrollment is recorded at intake. It applies only to new phone-labeled jobs. Set `no_space` to true in a request to skip it. Disabling stops future exports and leaves prior records intact.

The schema-1 packet contains the accepted original and prompt, a timeline keyed by task ID and event sequence, the latest answer, receipt status and deliveries. It omits input attachments, preferences, local thread links and receipt tokens. Small eligible UTF-8 outputs include their text. Binary and oversized outputs have local metadata only. A field marked `withheld` needs review. Automated checks cannot recognize every secret. Do not put secrets in tasks.

Muse updates or creates one record per task ID, ignores older versions and reads back the saved data. The read-back file has `id`, `version`, `stage` (the task status), `prompt_chars`, `answer_chars` (Unicode code points, including whitespace), and `files` (names whose contents were saved). A matching report cannot prove text equality by length alone. Verify the actual Space for end-to-end checks. Only a report matching the current version while a turn is running sets `running_observed_at`.

自动跟进只处理开启后的新手机单，支持“这单不记录”。请在原有私人协作台核对任务编号、完整提示词、执行事件、成稿和文件。验收回执与协作台回读分开。`pending` 表示等待本版回读，`partial` 表示有缺项，`reported` 表示 Muse 回报的版本、状态、字数和清单匹配。不能凭验收成功推断手机已看到成果。若 Muse 的跟进中断，应在下次相关交互按原编号补齐，不重复执行。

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

支持 UTF-8 文本附件，具体格式见[旁聊接入约定](../plugins/musepilot/muse/handoff.zh-CN.md)。每次最多 4 份，单份 48 KiB，合计 96 KiB。整份请求最大 180 KiB。这些是传输限制，模型上下文仍可能截断内容。交付文件如需用其他程序打开，先检查内容。

卸载会保留数据。停止所有承载插件的 Codex 会话后，可自行备份并清理本机目录。不要只清空数据库却保留待投递的文件，否则旧任务可能再次入队。
