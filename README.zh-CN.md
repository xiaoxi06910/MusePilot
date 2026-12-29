# MusePilot

[English](README.md) · [下载插件](https://github.com/xiaoxi06910/MusePilot/releases/latest) · [离线交互演示](https://github.com/xiaoxi06910/MusePilot/releases/latest/download/MusePilot-demo.html) · [中文演示视频](https://github.com/xiaoxi06910/MusePilot/releases/latest/download/MusePilot-zh-CN.mp4)

**在 Muse 旁聊交代工作，在私人协作台查看记录，在 Codex 按项目继续。** MusePilot 是 Windows 版 Codex 插件。Muse 保留你的原话，另写一份提示词，在你明确要求时转交。日常使用无需打开网页或独立 EXE 窗口。

![任务记录示例，包含原话、整理后的提示词、Codex 回复和表格](screenshots/tasks-zh-CN.png)

## 先试试看

下载[可选的离线演示](https://github.com/xiaoxi06910/MusePilot/releases/latest/download/MusePilot-demo.html)，或解压后打开 [docs/demo.html](docs/demo.html)。演示包含 6 条虚构任务、2 个文件和 1 份文字成稿。打开“社区图书角”，可以核对 42 本订购、39 本实收、3 本缺额。演示不联网、不派单。

## 安装插件

需要 Windows 10 或 11、能用 `python` 命令启动的 Python 3.13、已登录且支持本地插件和隔离会话的 Codex CLI，以及已获本机文件访问权限的 Muse Windows 客户端。无需安装第三方 Python 包。支持情况见[安装与排错](docs/setup.md)。

在 PowerShell 运行以下命令。

```powershell
codex plugin marketplace add xiaoxi06910/MusePilot --ref v0.2.0
codex plugin add musepilot@musepilot-kit
codex plugin list --marketplace musepilot-kit --json
```

也可以下载发布页的仓库 ZIP，完整解压，保留隐藏的 `.agents` 文件夹。进入同时含有 `.agents` 和 `plugins` 的目录，把第一行换成 `codex plugin marketplace add .`，再执行后两行。不要移动或删除该目录。

**希望在侧栏看到一个 MUSE 文件夹，每个项目一条会话？** 首次连接前，在解压后的仓库目录运行下方可选命令。它会创建或复用兼容的 MUSE 分组，开启只读桌面会话并只接收带手机来源标记的任务。任务内容将保存在 Codex 历史中。已有安装请先看[升级步骤](docs/setup.md#upgrade)。

```powershell
python -B plugins/musepilot/scripts/setup_desktop.py --language zh-CN
```

1. **首次连接**。新开一个启用插件的 Codex 会话，说“用 MusePilot 检查连接并接入 Muse”。启用后，收取的任务会使用你的 Codex 额度。
2. **在 Muse 确认**。把一次性接入说明交给专用旁聊。已由 Codex 交接时直接确认即可。如果你规定只有手机能授权，就在手机上回复。核对测试码、回复和验收回执，日常无需重复粘贴提示词。
3. **开始工作**。保持支持插件的 Codex 会话可用，在 Muse 说“交给 Codex 做个 CSV，绘本订了 24 本，来了 21 本，科普书 18 本全到了。别动原件。”Muse 整理需求、派单并读取结果。
4. **查看记录**。在旁聊说“查上一单的进度和结果”。想在手机集中看记录，可按[私人协作台说明](plugins/musepilot/muse/space.zh-CN.md)授权 Muse 更新现有 Space。也可以直接问 Codex“上一个任务的原话是什么，Muse 实际发给你什么提示词？”

| 你可以说 | 插件会做什么 |
|---|---|
| 看最近的任务 | 按项目和编号查看状态与验收记录 |
| 查这项工作的过程 | 列出真实时间线、问题、答复与关联任务 |
| 核对协作台缺了哪些记录 | 用本机索引按编号比对。补记前确认范围，保留已有备注 |
| 暂停新任务 | 保留队列，已开始的任务继续 |
| 停止指定编号 | 提交取消请求，收到终态再确认 |
| 只收手机标注的任务 | 过滤新任务，来源标签由 Muse 填写，不能验证身份 |

## 工作范围

Muse 用已获准的 Windows 文件工具投递 JSON。插件默认通过 [Codex App Server](https://learn.chatgpt.com/docs/app-server) 开启临时只读会话。可讨论、复核、追问或生成新的文本、CSV 和代码文件。每单单独保存。启用分组后，同一工作沿用原项目名和会话，不同项目分别记录。旧会话不会自动迁移。

**请保持通信目录私有。** 任何能写入该目录的程序都能投递任务、伪造手机标记或回执。安装和分组脚本均不开启完全访问。升级会保留已有的本机配置。如果此前配置了 `full`，符合条件的任务可在无需逐次审批的情况下运行命令、修改文件并联网。两端仍使用各自的账号和在线模型。插件不开放公网端口。详见[通信与隐私说明](docs/protocol.md)。

![同一任务的真实事件结构，使用虚构演示数据](screenshots/timeline-zh-CN.png)

## 使用限制和卸载

- 接收依赖 Codex 保持插件进程。关闭最后一个承载它的会话后停止接收，重新加载后继续排队中的任务。中断前是否已完成无法确定的任务只标记待核实。
- 本机可以重建缺失的任务索引和回复。私人 Space 需要 Muse 获得写入权限并实际回读核对。任务完成、Muse 验收和手机通知是三件事。插件无法保证手机推送或唤醒 Muse。
- 卸载前暂停派发，等任务结束后关闭对应会话。执行以下命令。历史和交付保留在 `%LOCALAPPDATA%\MusePilot`。

```powershell
codex plugin remove musepilot@musepilot-kit
codex plugin marketplace remove musepilot-kit
```

[安装与开发验证](docs/setup.md) · [更新记录](CHANGELOG.md) · [MIT 许可](LICENSE)

独立社区项目，与 Meta 和 OpenAI 无隶属关系。HTML 中内嵌的 Figtree 字体保留原有授权说明。仓库不分发 Muse 或 Codex 客户端。
