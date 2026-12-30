# MusePilot

[简体中文](README.zh-CN.md) · [Download v0.4.0](https://github.com/xiaoxi06910/MusePilot/releases/tag/v0.4.0) · [Upgrade](docs/setup.md#upgrade) · [Troubleshooting](docs/setup.md)

**Ask Muse on your phone. Follow progress in your private Muse Space.** Muse prepares the prompt, sends it to Codex on Windows and checks the result. Enable automatic updates to follow each task in one record.

https://github.com/user-attachments/assets/1767355f-9735-4725-9c8a-5845d043c839

[Download the original video](https://github.com/xiaoxi06910/MusePilot/releases/download/v0.4.0/MusePilot-intro.mp4) · 27 seconds · 1080p at 60 fps · Simulated Chinese interface

<details>
<summary>Video cover</summary>

[![MusePilot mobile handoff to Codex](docs/musepilot-cover.jpg)](https://github.com/xiaoxi06910/MusePilot/releases/download/v0.4.0/MusePilot-cover.jpg)

</details>

| In your Space | What you can check |
|---|---|
| Tasks | Your original words, the full prompt sent to Codex, timestamped progress, questions and receipts |
| Projects | Tasks and follow-ups grouped by project |
| Deliveries | Completed drafts and small text files. Large and binary files stay on the PC. |

## Install in Codex

Requires Windows 10 or 11, Python 3.13 on PATH as `python`, a signed-in native Codex CLI with plugin and App Server support, and Muse for Windows with local file access. No pip packages needed.

With Git installed, run these commands in PowerShell.

```powershell
codex plugin marketplace add xiaoxi06910/MusePilot --ref v0.4.0
codex plugin add musepilot@musepilot-kit
codex plugin list --marketplace musepilot-kit --json
```

**ZIP install** — Extract the [release archive](https://github.com/xiaoxi06910/MusePilot/releases/tag/v0.4.0). In the folder containing `.agents` and `plugins`, replace the first command with `codex plugin marketplace add .` and run the remaining two. Keep that folder in place.

To group Codex chats under **MUSE**, optionally run `python -B plugins/musepilot/scripts/setup_desktop.py --language en` from the extracted folder before connecting. This keeps one chat per project in Codex history and requires phone-labeled handoffs.

## Connect once

1. **In a new Codex chat**, ask “Use MusePilot to check and connect Muse.” Keep this session open. Jobs use your Codex allowance.
2. **On your phone**, send the returned setup message to a dedicated Muse side chat. Check that the test string, reply and receipt match.
3. **In that side chat**, [review the instructions](plugins/musepilot/muse/space.en.md), name one private Space and say “Follow `SPACE.txt` in the MusePilot mailbox. For new phone tasks, save my request, full prompt, progress, reply and supported text files in this Space only. Read back each update.”
4. **In Codex**, ask “Enable automatic Space updates for new MusePilot phone tasks and check status.” Verify `online`, `space_sync` and `receiver_space_sync` are all `true` in `status`. Updates are opt-in and leave older records intact. For a one-time exception tell Muse “Keep this task off the board.”

## Test from your phone

Submit a new task in the connected side chat, then open your Space.

> Ask Codex to write a two-line invitation to a seed swap on Sunday. Include the full invitation and a matching invite.txt file.

Check for one task, compare its prompt, look for progress while Codex is working, then open the reply and file in Deliveries. Short tasks can finish before you see an intermediate update.

If something is missing, ask Codex to look up the **original task ID** with `history`. In `space.state`, `pending` awaits verification, `partial` indicates missing or withheld content, and `reported` means Muse returned matching status, version, text lengths and file names. See [file limits and privacy](docs/protocol.md).

## Permissions and removal

**Keep the local mailbox private.** Anyone with write access can submit tasks or forge a phone label or receipt. Sessions default to read-only. Upgrades preserve existing settings, including `full`, which lets eligible tasks run commands, edit files and access the network without per-command approval. Never include secrets in tasks.

Pause intake, wait for active jobs to finish and close the hosting sessions before removing the plugin. These commands leave local records and files intact.

```powershell
codex plugin remove musepilot@musepilot-kit
codex plugin marketplace remove musepilot-kit
```

[Development and checks](docs/setup.md) · [Changelog](CHANGELOG.md) · [MIT](LICENSE)

Independent community project. No affiliation with Meta or OpenAI. No Muse or Codex binary is distributed.
