# Changelog · 更新记录

## 0.4.0

授权后，Muse 会在指定的私人协作台里跟进新的手机派单。任务详情保留完整提示词、执行时间线、答复和可同步的文本文件。插件单独核对协作台回读的版本、字数与文件清单。历史任务不自动补传。新版采用 MC 图标，并修复了错误回执被反复读取的问题。

After opt-in, Muse can record full prompts, progress, replies and supported text outputs from new phone jobs in one private Space. The plugin checks the saved version, character counts and file list separately from task acceptance. Existing jobs stay unchanged. This release adds the MC icon and prevents error reports from generating further errors.

## 0.3.0

Use the existing private Muse Space as the only dashboard. The plugin no longer creates or refreshes local pages. The standalone demo, screenshots and videos are excluded from this release. Clients that used the removed `report` tool can use `board` for task metadata and `history` for details. Neither tool writes to a Space. Project chats, handoffs, files and receipts are preserved.

新版只保留 Muse 内指定的私人协作台。插件不再生成或刷新本机网页，移除了 `report` 工具和旧版演示素材。派单、项目会话、交付和回执继续保留。可用 `board` 核对索引、用 `history` 查详情。协作台仍由 Muse 在授权范围内写回。

## 0.2.0

- Optional MUSE sidebar group with one persistent Codex chat per project. The setup script selects read-only access and a phone-origin filter. Upgrades preserve local access settings, including an existing `full` policy.
- A ninth tool, `board`, lists private task metadata. The receiver rebuilds missing indices and recent reply files from the local journal without resubmitting work. Muse still needs permission to write to a Space.
- The bilingual Muse guides cover project clarification, follow-ups, receipt checks and restoration by ID. The optional offline demo separates text results from files. All examples are fictional and the video opening is simulated.

可选的 MUSE 分组让不同项目各用一条会话，续做时保留原会话。分组脚本默认只读并开启手机来源筛选，升级保留本机已有权限。新增 `board` 用于按编号核对记录，本机索引和近期回复缺失时可从本地历史恢复，避免重复派单。私人 Space 写回仍由 Muse 按授权进行。中英双语演示区分文字成稿和文件，使用虚构数据和模拟开场。

## 0.1.0

First public plugin package for Windows. Install from the Codex marketplace in this repository. No standalone EXE, background service, scheduled task or public listener is included.

- A stdio MCP receiver with eight tools, isolated Codex turns, project queues, cancellation and explicit receipt states.
- Original request and prepared prompt stored separately. Review responses, linked follow-ups, bounded corrections and generated files.
- Bilingual, local, read-only reports and a responsive interactive demo using synthetic examples. The videos use a simulated Codex introduction and the demo data.
- An optional phone-label filter and a separate private Muse Space guide. Local file delivery requires a running host. No guarantee of push notifications or Space synchronization.

首个 Windows 插件包，通过仓库内的 Codex 插件市场安装，无需独立 EXE 窗口。

- Muse 派单与回执、项目排队、取消、追问和修订。
- 原话与优化提示词分开保存，支持时间线、关联任务和成果预览。
- 中英文本机报告及离线交互演示，视频开场为模拟操作，画面只使用虚构数据。
- 可选手机来源筛选与私人 Space 看板说明。需保持 Codex 插件会话运行，不保证手机系统推送或 Space 自动同步。
