# MusePilot

[简体中文](README.zh-CN.md) · [Download the plugin](https://github.com/xiaoxi06910/MusePilot/releases/latest) · [Upgrade and troubleshooting](docs/setup.md#upgrade)

**Give work to Muse in a side chat. Follow progress and review results in your private Muse Space.** MusePilot is a Windows Codex plugin. When you ask Muse to delegate work, it preserves your words, prepares a separate prompt and checks the Codex reply against the task ID. You can leave the copying to Muse.

## Using Muse

In a connected side chat, try “Ask Codex to draft a notice for the weekend market. Saturday’s opening moves from 9 to 10 a.m. The location stays the same. Just send me the draft. Don’t publish it.” Reuse the same project name when continuing the work. For a status check, use the original task ID.

Choose one **private Muse Space** for your board. Authorize Muse to update the records and check what it saved.

| View | What to look for |
|---|---|
| Task history | The original wording and actual prompt you allowed Muse to save, progress, questions and receipts |
| Projects | Related tasks and follow-ups for each project |
| Deliveries | Verified text drafts, files and their sources |

The plugin returns results through local files. Muse needs write access to the selected Space and must verify each update by reading it back. A completed task does not confirm a Space update or a phone notification. If a record is missing, check the original ID before considering a retry.

## Install in Codex

You need Windows 10 or 11, Python 3.13 with `python` on PATH, a signed-in native Codex CLI with local plugins and isolated App Server threads, and Muse for Windows with permitted local file access. No third-party Python packages are required. For an existing installation, read the [upgrade steps](docs/setup.md#upgrade) first.

Run the following commands in PowerShell.

```powershell
codex plugin marketplace add xiaoxi06910/MusePilot --ref v0.3.0
codex plugin add musepilot@musepilot-kit
codex plugin list --marketplace musepilot-kit --json
```

For a local copy, extract the release ZIP including the hidden `.agents` folder. Open PowerShell in the directory containing `.agents` and `plugins`. Use `codex plugin marketplace add .` in place of the first command and keep that directory in place.

To keep one Codex chat per project under **MUSE**, run the optional command below from the extracted repository before connecting. It creates or reuses a compatible sidebar group, enables read-only desktop chats and requires phone-labeled handoffs. Chats stay in Codex history. Existing chats are never migrated automatically.

```powershell
python -B plugins/musepilot/scripts/setup_desktop.py --language en
```

## Connect once

1. Open a new Codex session with the plugin enabled. Ask “Use MusePilot to check the connection, then connect Muse.” Incoming jobs can use your Codex allowance.
2. Confirm the setup instructions in a dedicated Muse side chat. If your policy requires phone initiation, confirm there. Verify the random test string, matching response and receipt.
3. Ask Muse to follow the [private Space guide](plugins/musepilot/muse/space.en.md) for your chosen Space. Reuse your existing board, specify what Muse may store and check that Muse can read back the matching record.
4. Keep a hosting Codex session available. Closing the last one stops intake. A new session can resume pending jobs. Check uncertain results before retrying.

## Permissions and removal

**Keep the mailbox private.** Any process with write access can submit work, spoof a phone label or forge a receipt. Default sessions are temporary and read-only. The receiver can save new text files by task ID. Neither installation nor the grouping script grants full access. Upgrades preserve existing local settings. On a machine previously configured for `full`, eligible jobs can run commands, edit files and use the network without individual approvals. Both assistants use their own accounts and online models. See [privacy and protocol](docs/protocol.md).

To remove the plugin, pause dispatch, let active jobs finish and close the hosting sessions. Run the commands below. Your local history and files remain on the computer.

```powershell
codex plugin remove musepilot@musepilot-kit
codex plugin marketplace remove musepilot-kit
```

[Development and checks](docs/setup.md) · [Changes](CHANGELOG.md) · [MIT](LICENSE)

Independent community project. No affiliation with Meta or OpenAI. No Muse or Codex binary is distributed.
