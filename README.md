# MusePilot

[简体中文](README.zh-CN.md) · [Download the plugin](https://github.com/xiaoxi06910/MusePilot/releases/latest) · [Offline demo](https://github.com/xiaoxi06910/MusePilot/releases/latest/download/MusePilot-demo.html) · [Video](https://github.com/xiaoxi06910/MusePilot/releases/latest/download/MusePilot-en.mp4)

**Give a task to Muse. See the exact prompt, the Codex reply and the receipt in one place.** MusePilot is a Windows Codex plugin with a local MCP server and a pair of Muse handoff instructions. It runs inside a supported Codex session. There is no separate desktop application to install.

![Sample task showing the original request, prepared prompt, checked totals and receipt](screenshots/tasks-en.png)

## Try it without an account

Download [the interactive demo](https://github.com/xiaoxi06910/MusePilot/releases/latest/download/MusePilot-demo.html) and open it in a browser. Or open [docs/demo.html](docs/demo.html) from the downloaded repository. Search for “Library”, switch to the timeline and inspect the CSV. The demo contains five fictional tasks. It works offline and never submits anything.

## Install in Codex

You need Windows 10 or 11, Python 3.13 with the `python` command on PATH, a signed-in native Codex CLI with local plugins and isolated App Server threads, and Muse for Windows with permitted local file access. No Python packages are required. Check [compatibility and troubleshooting](docs/setup.md) before installing on another build.

```powershell
codex plugin marketplace add xiaoxi06910/MusePilot --ref v0.1.0
codex plugin add musepilot@musepilot-kit
codex plugin list --marketplace musepilot-kit --json
```

For a local copy, extract the repository archive, open PowerShell in the directory containing `.agents` and `plugins`, then use `codex plugin marketplace add .` in place of the first command. Keep that directory in place.

1. Open a **new Codex session** with the plugin enabled. Ask “Use MusePilot to check the connection, then connect Muse.” Check the local diagnostics. Connecting lets incoming jobs use your Codex allowance.
2. In a dedicated Muse side chat, authorize the setup message returned by the plugin. If your device policy requires phone confirmation, confirm on your phone. Check the random test reply and its matching receipt. This is a one-time setup for that chat.
3. Keep the Codex session available. Tell Muse “Ask Codex to make a CSV. We ordered 24 picture books and got 21. All 18 science books arrived. Keep the original.” Muse prepares a brief, sends both versions and reads the result.
4. Ask Codex “Use MusePilot to show the report.” Open the private HTML file. Refresh it after another task. Ask “Show the original request and the exact prompt for the last job” to inspect one entry without exporting a report.

| In Codex | What happens |
|---|---|
| “Show recent handoffs” | Lists projects, IDs, status and receipts. |
| “Show the timeline for this ID” | Retrieves the actual recorded stages, answer and links to previous work. |
| “Pause new work” | Stops dispatching queued jobs. Active jobs continue. |
| “Cancel this ID” | Requests a stop. Check the final state before assuming it succeeded. |
| “Use English and require phone-labeled requests” | Changes local defaults. A reported device is not identity verification. |

## What crosses the boundary

Muse sends a JSON request through a local folder. The plugin uses the [Codex App Server](https://learn.chatgpt.com/docs/app-server) with temporary, read-only, tool-free sessions. A new text file can be written only to its job's delivery folder. It cannot run generated code, edit an existing project, control other apps or impersonate the current open chat. Check generated files before running them elsewhere.

Your account, network access and model usage still apply to both assistants. Only use a trusted Windows account. **Any process with write access to the inbox can submit a job.** The receipt code correlates a reply with an acknowledgment. It does not authenticate a person. The plugin opens no public port. See [privacy and protocol](docs/protocol.md).

![Timeline for a sample handoff](screenshots/timeline-en.png)

## Limits and removal

- The receiver needs a Codex client that keeps its MCP process alive. The plugin has no login service, scheduled task or separate EXE. Closing the last hosting session stops intake. A new session can resume pending jobs. Uncertain work is never blindly replayed.
- A private [Muse Space](https://www.meta.com/help/superintelligence/2074655449783957/) is optional. See [Space instructions](plugins/musepilot/muse/space.en.md). It can hold a user-approved summary through Muse. It is not a direct file watcher. Instant mobile notifications and idle wake-up are unverified.
- For removal, pause the queue, let active jobs finish and close the hosting chats. Run the commands below. Local history and files stay in `%LOCALAPPDATA%\MusePilot`.

```powershell
codex plugin remove musepilot@musepilot-kit
codex plugin marketplace remove musepilot-kit
```

[Development and checks](docs/setup.md) · [Changes](CHANGELOG.md) · [MIT](LICENSE)

Independent community project. No affiliation with Meta or OpenAI. The embedded Figtree font carries its own license inside the HTML. No Muse or Codex binary is distributed.
