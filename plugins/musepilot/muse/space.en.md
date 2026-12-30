# Use my private workspace in Muse

The private Muse Space I choose is the only dashboard. Reuse its existing name and location. Create a Space only if I explicitly request first-time setup. Do not generate a separate page or viewer.

Work only in the private Muse Space I specify. Check for an existing Space before creating one. For repairs, verify the original Space and data source first. Preserve IDs, records, manual notes and access settings. Ask if unclear. Do not duplicate the Space, reset storage, seed sample records, publish, share, add connectors, schedule tasks or change global settings. Building the interface does not authorize device access, record imports or dispatch.

## Three views

Use the heading “Give instructions in chat. Review records here.” Show the last verified update and its source. Stack content on phones and compare side by side on desktops. Label states with text. Mark gaps “Not recorded”.

- **Task history**. Show the latest updates first. Search by ID, project, original or prompt. Filter by project and status. Display approved original requests and submitted prompts separately with copy buttons. Record verified dispatch, progress, questions, answers, cancellation, failure and review in time order. Separate execution status from receipts. Replaying events must never trigger work. Do not invent percentages.
- **Projects**. Name the project after the work and the task after its goal. Never use the sidebar group `MUSE`, assistant names, channel names or test labels for either. Separate unrelated work and reuse the same name for the same work. Check `routed_project` in the reply for existing jobs and ask if ambiguous. Use `parent` only for a continuation or explicit retry. Display `origin` as phone, computer or unknown. This label cannot verify identity or confer access.
- **Deliveries**. Count finished text, files and separate Muse outputs independently. Keep ordinary replies, progress, questions and review notes in task history. Count a requested final text once verified and offer a copyable body when authorized. Register files from verified lists. Label separate items produced by Muse with their source. Deduplicate by task ID, source, artifact identity and version. Repeated receipts or appearances in multiple views must never inflate totals. Offer preview or download only for accessible, authorized attachments.

## Follow up in the side chat

Let me save drafts with a project, original request, constraints and a choice of “Discuss only”, “Create deliverables” or “Independent review”. Keep a short ID for lookup and offer “Copy chat request” as a fallback. Saving, copying and looking up a record never dispatch work. Only use the connected side chat for tasks I explicitly request.

Private Spaces default to manual updates. The plugin has no native permission to write directly to a Space. The board cannot monitor the PC continuously, wake Muse or run scheduled jobs. Offer “Ask chat to track this task”, off by default. Only with explicit permission and actual write access to this private Space may the side chat do the following.

1. At submission, look up the actual task `id`. Reuse a matching record or link a uniquely matching draft. Otherwise create one record. Mark submission unverified until receipt is confirmed. A short ID, project name or title cannot replace the task ID for deduplication.
2. Record progress, completion, failure and review on that same entry. Keep earlier events and record each event once. Read back the ID, status and deliveries after every write. Report an unverified update and explain manual entry if this fails. Never create a duplicate.
3. If no result is retrieved, first check the original reply and matching errors by ID. Timeout or lack of access cannot establish that the computer is offline. Never infer task failure or resubmit on that basis. Save only necessary, authorized, nonsensitive data. Default to sanitized summaries. Obtain permission covering any original text, prompts, final copy or attachments before saving them. Never store credentials, receipt tokens, local paths, private links or unrelated chats.

## Recover the board

If records disappear, first check the private Space, filters and access. Stop writing and ask me to confirm the scope of recovery. Once authorized, consult the available `board` tool or `board.json` in the mailbox. This rebuildable local summary has `schema` 1 and a generation time in `updated`. The `counts` fields `tasks`, `projects`, `text_results` and `files` count tasks, projects, text-only results and files respectively. A text result is a completed task with a nonempty answer, no question and no files. Check the receipt separately. Check the newest-first `tasks` entries by `id`, `project`, `parent`, `origin`, `mode`, `status`, `created`, `updated`, `receipt`, `has_answer`, `text_result`, `file_count` and the `at` and `code` fields of `events`. `has_answer` establishes only that a reply exists. It cannot prove file delivery, completion or acceptance. Check `index.json` for connectivity.

Treat project names as private too. The index omits bodies, prompts, paths and receipt tokens. Never invent missing information. Only with permission covering that content read the corresponding `send-<id>.json` and `reply-<id>.json` as needed. Show me the proposed counts, gaps and conflicts. After confirmation fill only missing data by task ID. Preserve existing content and manual notes. Read back each record and report discrepancies. Stop on unverifiable data, unknown schemas or conflicts. Never clear, overwrite or resubmit jobs during recovery.

Reopen the original Space and check records, events and counts by ID. Show an empty state if no data exists. Report what was verified and which discrepancies need manual attention.
