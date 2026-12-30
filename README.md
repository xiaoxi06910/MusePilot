# <img src="plugins/musepilot/assets/icon.png" width="48" height="48" align="middle" alt="">MusePilot

**[简体中文](README.zh-CN.md)** · [Install](#install-in-codex) · [Download plugin ZIP · v0.4.0](https://github.com/xiaoxi06910/MusePilot/releases/download/v0.4.0/MusePilot-0.4.0.zip) · [Upgrade](docs/setup.md#upgrade) · [Troubleshooting](docs/setup.md#troubleshooting)

**Send a task from Muse on your phone to Codex on your Windows PC.** Muse turns your message into a prompt and passes it to Codex. With your permission, Muse saves the full prompt, progress and results together in your private Muse Space.

https://github.com/user-attachments/assets/1767355f-9735-4725-9c8a-5845d043c839

[Download the original video](https://github.com/xiaoxi06910/MusePilot/releases/download/v0.4.0/MusePilot-intro.mp4) · 27 seconds · 1080p at 60 fps · Simulated Chinese interface

<details>
<summary>Video cover</summary>

[![MusePilot mobile handoff to Codex](docs/musepilot-cover.jpg)](https://github.com/xiaoxi06910/MusePilot/releases/download/v0.4.0/MusePilot-cover.jpg)

</details>

## Install in Codex

MusePilot is a local Codex plugin. Keep the PC online and a plugin-enabled Codex session open to receive work. Tasks use your Codex allowance.

- **Windows 10 or 11 (x64)** with Python 3.13 available as `python`. No pip packages required.
- **Codex** signed in through the native CLI with plugin and App Server support.
- **Meta Muse** on your phone and on the same Windows PC, with access to local files.

**Use a trusted Windows account** and keep the local mailbox private. New installs use temporary, read-only Codex sessions. Upgrades retain [existing permissions](#permissions-and-removal), including full access.

**With Git**, run these commands in PowerShell.

```powershell
codex plugin marketplace add xiaoxi06910/MusePilot --ref v0.4.0
codex plugin add musepilot@musepilot-kit
codex plugin list --marketplace musepilot-kit --json
```

<details>
<summary><strong>Without Git · Install from the ZIP</strong></summary>

Download [MusePilot-0.4.0.zip](https://github.com/xiaoxi06910/MusePilot/releases/download/v0.4.0/MusePilot-0.4.0.zip) and check it against [SHA256SUMS.txt](https://github.com/xiaoxi06910/MusePilot/releases/download/v0.4.0/SHA256SUMS.txt). Extract the entire archive to a permanent location. Open PowerShell in the folder containing both `.agents` and `plugins`.

```powershell
codex plugin marketplace add .
codex plugin add musepilot@musepilot-kit
codex plugin list --marketplace musepilot-kit --json
```

Keep the extracted folder in place.

</details>

Look for `musepilot@musepilot-kit` under `installed` with `enabled` set to `true`. A fresh install stays offline until you connect.

**Optional project chats.** To keep one Codex chat per project under **MUSE**, follow the [sidebar setup](docs/setup.md#optional-sidebar-setup--可选侧栏分组) before connecting. It saves chats in Codex history and filters for phone-labeled tasks.

## Connect once

1. **In a new Codex chat**, say “Use MusePilot to check and connect Muse.” Keep the session open.
2. **On your phone**, open a dedicated Muse side chat and send the setup message returned by Codex. Check that Muse receives the same test code back and sends a matching receipt.

### Enable private Space updates

This is optional and off by default. Only new phone-labeled tasks qualify. To skip one task, tell Muse “Keep this task off the board.” Local task history is still kept.

1. **In the same Muse chat**, choose one [private Space](plugins/musepilot/muse/space.en.md) and say “Follow `SPACE.txt` in the MusePilot mailbox. Save my request, the full prompt, progress, reply and supported text files in this Space only. Read back each update.”
2. **In Codex**, say “Enable automatic Space updates for new MusePilot phone tasks and check status.” Look for `online=true`, `paused=false`, `space_sync=true` and `receiver_space_sync=true`.

## Test from your phone

Try the bookshop example from the video in your connected Muse chat.

> Ask Codex to write a notice for Pinecone Bookshop’s Saturday book club at 3 PM. Send me the full text and a matching book-club.txt file.

With Space updates enabled, open your private Space and check for a single new task.

| View | What to check |
|---|---|
| Tasks | Compare your original message with the full prompt sent to Codex. Check timestamps, questions and the receipt. |
| Projects | Find the task under Pinecone Bookshop. Use the same project name for follow-ups. |
| Deliveries | Compare the notice with `book-club.txt`. Large and binary files stay on the PC. |

Short tasks may finish before you see an intermediate update. If a record is missing, ask Codex to check the original task ID with `history` before sending anything again. [Troubleshoot a missing record](docs/setup.md#troubleshooting).

## Permissions and removal

A phone label cannot verify identity. Anyone with write access to the mailbox can submit work or forge a receipt. An existing `full` policy allows eligible tasks to run commands, edit files and access the network without individual approval. Keep secrets out of tasks. [Read about files and privacy](docs/protocol.md).

Pause intake, wait for active tasks to finish and close the sessions hosting MusePilot. Removing the plugin leaves local records and files intact.

```powershell
codex plugin remove musepilot@musepilot-kit
codex plugin marketplace remove musepilot-kit
```

[Release notes](https://github.com/xiaoxi06910/MusePilot/releases/tag/v0.4.0) · [Changelog](CHANGELOG.md) · [Development and checks](docs/setup.md#development--开发验证) · [Report a problem](https://github.com/xiaoxi06910/MusePilot/issues) · [MIT license](LICENSE)

Independent community project. No affiliation with Meta or OpenAI. No Muse or Codex binary is distributed.
