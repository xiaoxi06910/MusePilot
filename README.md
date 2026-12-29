# MusePilot

[简体中文](README.zh-CN.md) · [Download the plugin](https://github.com/xiaoxi06910/MusePilot/releases/latest) · [Offline demo](https://github.com/xiaoxi06910/MusePilot/releases/latest/download/MusePilot-demo.html) · [Video](https://github.com/xiaoxi06910/MusePilot/releases/latest/download/MusePilot-en.mp4)

**Give work to Muse in a side chat. Review it in a private Space. Continue each project in Codex.** MusePilot is a Windows Codex plugin. Muse preserves your wording alongside a separate brief and hands it off when asked. Daily use needs no separate app or browser window.

![Sample task showing the original request, prepared prompt, checked totals and receipt](screenshots/tasks-en.png)

## Try it without an account

Download [the optional demo](https://github.com/xiaoxi06910/MusePilot/releases/latest/download/MusePilot-demo.html) or open [docs/demo.html](docs/demo.html) from the extracted repository. Search for “Library”, switch to the timeline and inspect the CSV. The demo contains six fictional tasks, two files and one text result. It works offline and never submits anything.

## Install in Codex

You need Windows 10 or 11, Python 3.13 with the `python` command on PATH, a signed-in native Codex CLI with local plugins and isolated App Server threads, and Muse for Windows with permitted local file access. No Python packages are required. Check [compatibility and troubleshooting](docs/setup.md) before installing on another build.

```powershell
codex plugin marketplace add xiaoxi06910/MusePilot --ref v0.2.0
codex plugin add musepilot@musepilot-kit
codex plugin list --marketplace musepilot-kit --json
```

For a local copy, extract the repository archive, open PowerShell in the directory containing `.agents` and `plugins`, then use `codex plugin marketplace add .` in place of the first command. Keep that directory in place.

**Want one MUSE sidebar group with a chat for each project?** Before connecting, run this optional command from the extracted repository. It creates or reuses a compatible MUSE group, saves chats in Codex history, selects read-only mode and requires phone-labeled handoffs. For an existing installation, read the [upgrade steps](docs/setup.md#upgrade) first.

```powershell
python -B plugins/musepilot/scripts/setup_desktop.py --language en
```

1. Open a **new Codex session** with the plugin enabled. Ask “Use MusePilot to check the connection, then connect Muse.” Check the local diagnostics. Connecting lets incoming jobs use your Codex allowance.
2. In a dedicated Muse side chat, authorize the setup message returned by the plugin. If your device policy requires phone confirmation, confirm on your phone. Check the random test reply and its matching receipt. This is a one-time setup for that chat.
3. Keep the Codex session available. Tell Muse “Ask Codex to make a CSV. We ordered 24 picture books and got 21. All 18 science books arrived. Keep the original.” Muse prepares a brief, sends both versions and reads the result.
4. Ask Muse for the last result. To review work on your phone, authorize Muse to update your existing private Space using the [Space guide](plugins/musepilot/muse/space.en.md). You can also ask Codex “Show the original request and exact prompt for the last job.”

| In Codex | What happens |
|---|---|
| “Show recent handoffs” | Lists projects, IDs, status and receipts. |
| “Show the timeline for this ID” | Retrieves the actual recorded stages, answer and links to previous work. |
| “Check for missing Space entries” | Uses the local index for comparison by ID. Confirm the scope before filling gaps. |
| “Pause new work” | Stops dispatching queued jobs. Active jobs continue. |
| “Cancel this ID” | Requests a stop. Check the final state before assuming it succeeded. |
| “Use English and require phone-labeled requests” | Changes local defaults. A reported device is not identity verification. |

## What crosses the boundary

Muse sends a JSON request through a local folder. By default the plugin uses temporary read-only [Codex App Server](https://learn.chatgpt.com/docs/app-server) sessions. The receiver saves new text files in a separate folder for each job. With grouping enabled, the same project name resumes its own persistent chat. Existing chats are never migrated automatically.

**Keep the mailbox private.** Any process that can write to it can submit work, spoof a phone label or forge a receipt. Neither installation nor the grouping script grants full access. Upgrades preserve existing local settings. On a machine previously configured for `full`, eligible jobs can run commands, edit files and access the network without per-command approval. Both assistants still use their own accounts and online models. The plugin opens no public port. See [privacy and protocol](docs/protocol.md).

![Timeline for a sample handoff](screenshots/timeline-en.png)

## Limits and removal

- The receiver needs a Codex client that keeps its MCP process alive. The plugin has no login service, scheduled task or separate EXE. Closing the last hosting session stops intake. A new session can resume pending jobs. Uncertain work is never blindly replayed.
- The receiver can rebuild a missing local index and replies. Updating a private Muse Space requires permission and verification through Muse. Job completion, acknowledgment and a phone notification are separate events. The plugin cannot guarantee push delivery or wake Muse.
- For removal, pause the queue, let active jobs finish and close the hosting chats. Run the commands below. Local history and files stay in `%LOCALAPPDATA%\MusePilot`.

```powershell
codex plugin remove musepilot@musepilot-kit
codex plugin marketplace remove musepilot-kit
```

[Development and checks](docs/setup.md) · [Changes](CHANGELOG.md) · [MIT](LICENSE)

Independent community project. No affiliation with Meta or OpenAI. The embedded Figtree font carries its own license inside the HTML. No Muse or Codex binary is distributed.
