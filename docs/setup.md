# Setup and checks · 接入与排错

[English](../README.md) · [简体中文](../README.zh-CN.md) · [Protocol](protocol.md)

## Requirements · 运行条件

Windows x64 with Python 3.13, the native Codex CLI and Meta Muse for Windows. The CLI must support local plugin marketplaces, stdio MCP, ephemeral read-only sessions, isolated dynamic tools and a task supplied as tool output. The plugin uses no pip packages. Use a Python installation visible to the process that starts Codex.

已在 Windows 10 x64、Python 3.13、Codex CLI 0.180.0-alpha.5.1 和 Muse 7.19.0.0 的组合中验证。这里只列实测组合，不保证其他版本。Codex 的实验接口发生改变时，隔离检查会停止派单。浏览器版 Muse 单独使用时没有这台电脑的文件权限。

```powershell
python --version
codex --version
codex login status
codex plugin --help
```

1. Install from [the repository marketplace](../README.md#install-in-codex). After updating or installing, open a new plugin-enabled thread. Depending on the client you may need to reload it.
2. Ask Codex to run MusePilot's `diagnose`. The local echo uses synthetic data and never calls the model. A successful simulation proves only the local protocol.
3. Ask Codex to run `connect`. Complete the one-time Muse handoff in a dedicated side chat on the paired computer. A local language change regenerates the guide. Ask Muse to reread it.
4. Check that Codex echoes a fresh test string from Muse and that Muse acknowledges the matching reply. For a phone-only policy the initiating instruction must come from the phone and Muse must be able to identify its origin. Never fill in a missing phone label to force a test through.
5. In Muse, select your existing private Space or create one using the [Space guide](../plugins/musepilot/muse/space.en.md). Authorize only the data you want to keep. Ask Muse to verify the result in that Space by task ID.

## 首次使用

先开一个启用了插件的 Codex 会话，输入“请用 MusePilot 诊断并连接 Muse”。准备好以后，使用返回的接入说明让 Muse 读取 `START.txt` 和 `index.json`。如果已经由助手传达，手机上确认一次即可。只有用户主动要求设置或测试连接时才需要发送测试码。

在 Muse 中按[协作台说明](../plugins/musepilot/muse/space.zh-CN.md)指定或创建私人 Space。已有协作台就沿用原空间。明确允许保存的内容，请 Muse 写入后按任务编号读回核对。日常在旁聊交代工作，在这个空间查看任务记录、项目和交付。

## Troubleshooting

**已经派过单？先按原任务编号查进度，避免重复执行。** Ask Codex to check the original task ID with `history` before retrying.

| 现象 / Symptom | 检查 / Check |
|---|---|
| 找不到插件 / Missing plugin | 在安装命令的 `installed` 列表中确认 `enabled=true`，再开新会话。Check the plugin list, then open a new Codex chat. |
| 提示 Python 不存在 / Python missing | 在启动 Codex 的环境里运行 `python --version`，确认是 3.13。Check the Python version and restart Codex after fixing PATH. |
| 任务没出现 / No job | 保持插件会话开启，用 `status` 核对 `online=true` 和 `paused=false`。Keep a host session open and check both flags. A heartbeat older than 30 seconds is stale. |
| 协作台缺记录 / Missing Space entry | 确认这是开启后的手机新单，核对原空间、筛选和读写权限。Check the original Space, filters and permissions. Both `space_sync` and `receiver_space_sync` must be true. |
| 手机没弹通知 / No phone alert | 先确认 Muse 聊天中有回复，再查手机通知设置。Check the Muse chat and phone notification settings separately. |
| 任务待核实 / Uncertain outcome | 核对原编号、执行事件和成果文件，不自动重派。Check the original ID, events and actual files. Do not resubmit automatically. |

**协作台回读 / Space verification.** 在 `history` 里查看该任务的 `space.state`。任务完成和协作台同步是两件事。A completed task can still be waiting for Muse to save the record.

- `pending` 还在等 Muse 回读。Muse has yet to confirm this version.
- `partial` 有缺项或内容受保护。Some content is missing or withheld.
- `reported` 版本、状态、字数和文件名匹配，正文仍以原空间为准。The reported version, status, text lengths and filenames match. Open the Space to verify the contents.

反馈问题时，请只提供版本、脱敏后的状态和虚构示例。For [public issues](https://github.com/xiaoxi06910/MusePilot/issues), use a fictional example and omit real prompts, local paths, credentials and receipt codes.

## Upgrade

Pause intake, let running jobs finish and close sessions hosting the old receiver. Back up the private data folder as a unit before changing versions. For a Git marketplace pinned to an older tag, run the removal commands in the README, then use the new install commands. For a local marketplace, use a clean copy of the new source at the original location and rerun `codex plugin add musepilot@musepilot-kit`. Reopen Codex and verify that `plugin_version` and the online `receiver_version` match the installed manifest. Review `task_access`, the queue and the phone filter before resuming. Ask Muse to reread the updated guide.

升级前暂停派发，等任务结束，关闭承载旧插件的会话，整体备份私有数据目录。旧版若通过 Git 标签安装，按中文说明卸载插件和旧市场，再按新版命令安装。本地市场保留原路径，使用全新解压的源码，避免叠加解压残留旧文件，再运行插件安装命令。重开 Codex，核对插件版本与在线接收端版本均与已安装的版本一致，检查权限、队列和来源筛选，确认后恢复派发。让 Muse 重新读取本机接入约定。已有的 `full` 权限、暂停状态和历史会保留。

### Optional sidebar setup · 可选侧栏分组

From the extracted repository, with all receivers closed, run `python -B plugins/musepilot/scripts/setup_desktop.py --language en`. It uses the local Codex project API. The script never sends a model request or starts reception. It checks for an existing MUSE project before creating a new one. Duplicate names, conflicting bindings or a nonstandard access policy stop setup. Check the original settings instead of deleting them. The script does not move old threads.

中文用户可在关闭接收端后运行 `python -B plugins/musepilot/scripts/setup_desktop.py --language zh-CN`。支持项目接口的客户端会复用兼容的 MUSE 分组，或在本机私人目录下创建分组。只有实际派单后才会出现项目会话。不要把 MUSE 填为每一单的项目名。相同工作沿用原项目名，不同工作使用不同名称。桌面会话保留在 Codex 历史里，其他设备的显示与同步取决于客户端。

If Muse cannot read a reply, check the original ID even if the heartbeat is stale. `board` and `mail/board.json` help identify missing entries. Before writing to a private Space, verify permissions and compare IDs. A timeout does not justify replaying a job.

协作台为空时先核对当前空间、筛选条件和访问权限。按任务编号与本机索引比对，只补经确认缺失的内容。任务完成、验收回执、协作台记录和手机系统通知应分别核实。

## Development · 开发验证

Run from the repository root in PowerShell. Use a separate folder for work in progress. No runtime database belongs in this repository.

```powershell
python -B test.py
python -B tests/plugin_smoke.py
python -B tests/desktop_smoke.py
```

The first command runs the unit suite. The next two use temporary account-free configurations. They verify plugin installation, eight MCP tools, read calls and removal, then create two distinct project threads and resume one under the same MUSE group without starting a model turn.

以上测试不涉及真实 Muse 派单。获得授权后，可在旁聊发起一次测试，核对编号、原话、提示词、答复与回执。协作台写入需要在原空间独立核实。不要公开私人记录、测试码、用户名、登录资料或真实聊天。

### Reference implementations

The design draws on [OpenAI's Codex plugin](https://github.com/openai/codex-plugin-cc), [MuseLink](https://github.com/Aenvo/MuseLink), [Dexgram](https://github.com/yashau/dexgram) and [Muse Space Async Jobs](https://github.com/nakamo326/muse-space-async-jobs). They illustrate task delegation, local handoffs, status tracking and deduplication. They are not runtime dependencies. See the [official plugin packaging guide](https://developers.openai.com/plugins/build/plugins) for marketplace behavior.
