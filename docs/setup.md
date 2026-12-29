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
4. Check that Muse echoes a fresh test string, Codex records a reply, and a receipt appears. For a phone-only policy the initiating instruction must come from the phone and Muse must be able to identify its origin. Never fill in a missing phone label to force a test through.

## 首次使用

先开一个启用了插件的 Codex 会话，输入“请用 MusePilot 诊断并连接 Muse”。准备好以后，使用返回的接入说明让 Muse 读取 `START.txt` 和 `index.json`。如果已经由助手传达，手机上确认一次即可。日常在该旁聊里说“让 Codex 帮我……”。只有用户主动要求设置或测试连接时才需要发送测试码。

| 现象 / Symptom | 检查 / Check |
|---|---|
| 找不到插件 / Missing tool | 用 `codex plugin list --marketplace musepilot-kit --json` 核对 installed 和 enabled。Open a new session with the plugin enabled. |
| 任务没出现 / No job | 接收端在线时 `index.json` 每 10 秒更新。Open a hosting session and use status. A heartbeat older than 30 seconds is stale. |
| 提示 Python 不存在 / Python missing | 在启动 Codex 的环境里确认 `python --version`。Restart the client after fixing PATH. |
| 只能在电脑看到回复 / No mobile alert | Muse 的回复和系统推送分别验证。Check the Muse chat and phone notification settings separately. |
| 任务待核实 / Uncertain | 检查实际文件、事件和原任务编号。Never resubmit automatically. |
| 中文状态中出现英文 / Mixed languages | 标签可以切换，原话和历史记录保持原文。Recorded user and agent text stays in its original language. |

## Development · 开发验证

Run from the repository root in PowerShell. Use a separate folder for work in progress. No runtime database belongs in this repository.

```powershell
python -B test.py
python -B tests/plugin_smoke.py
python -B demo.py
```

The first command runs unit tests. The second uses your Codex binary and a temporary, account-free configuration to verify installation, eight MCP tools, two live read operations and removal. The test copy uses a temporary data path. The third rebuilds the offline page from synthetic examples.

正式验收要另跑真实的 Muse 来源测试。先确认用户授权，在旁聊发一个临时编号，核对原话、提示词、返回值与回执是否匹配。不要把私人报告、测试码、用户名、登录资料或真实聊天放进公开截图。

### Reference implementations

The design draws on [OpenAI's Codex plugin](https://github.com/openai/codex-plugin-cc), [MuseLink](https://github.com/Aenvo/MuseLink), [Dexgram](https://github.com/yashau/dexgram) and [Muse Space Async Jobs](https://github.com/nakamo326/muse-space-async-jobs). They illustrate task delegation, local handoffs, status tracking and deduplication. They are not runtime dependencies. See the [official plugin packaging guide](https://developers.openai.com/plugins/build/plugins) for marketplace behavior.
