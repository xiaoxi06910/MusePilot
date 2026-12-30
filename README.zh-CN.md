# MusePilot

[English](README.md) · [下载 v0.4.0](https://github.com/xiaoxi06910/MusePilot/releases/tag/v0.4.0) · [升级指南](docs/setup.md#upgrade) · [常见问题](docs/setup.md)

**手机上向 Muse 交代工作，在 Muse 私人协作台查看进度和成果。** Muse 保留你的原话，整理提示词，交给 Windows 上的 Codex 处理。开启自动跟进后，Muse 会按任务编号持续更新同一条记录。

https://github.com/user-attachments/assets/1767355f-9735-4725-9c8a-5845d043c839

[下载原画质视频](https://github.com/xiaoxi06910/MusePilot/releases/download/v0.4.0/MusePilot-intro.mp4) · 27 秒 · 1080p 60 帧 · 中文界面演绎

<details>
<summary>查看视频封面</summary>

[![在 Muse 里，一句话派单。](docs/musepilot-cover.jpg)](https://github.com/xiaoxi06910/MusePilot/releases/download/v0.4.0/MusePilot-cover.jpg)

</details>

| 协作台视图 | 可以核对的内容 |
|---|---|
| 任务记录 | 用户原话、实际转交的完整提示词、带时间的执行进度、追问与验收回执 |
| 项目 | 按工作项目归类的任务与续做记录 |
| 交付中心 | 文字成稿和支持的小型文本文件。大文件和二进制文件保留在电脑上。 |

## 安装插件

需要 Windows 10 或 11、能用 `python` 命令启动的 Python 3.13、已登录且支持插件与 App Server 的原生 Codex CLI，以及有权访问本机文件的 Muse Windows 客户端。无需第三方 Python 包。已有安装请先看[升级步骤](docs/setup.md#upgrade)。

已安装 Git 的用户可在 PowerShell 运行以下命令。

```powershell
codex plugin marketplace add xiaoxi06910/MusePilot --ref v0.4.0
codex plugin add musepilot@musepilot-kit
codex plugin list --marketplace musepilot-kit --json
```

**通过 ZIP 安装**时，完整解压[发布包](https://github.com/xiaoxi06910/MusePilot/releases/tag/v0.4.0)，保留隐藏的 `.agents` 文件夹。在同时包含 `.agents` 和 `plugins` 的目录打开 PowerShell，将第一行换成 `codex plugin marketplace add .`，再执行后两行。请保留解压目录及其位置。

如需在 Codex 侧栏的 **MUSE** 分组下为每个项目保留一条会话，首次连接前可在解压目录运行 `python -B plugins/musepilot/scripts/setup_desktop.py --language zh-CN`。启用后仅接收带手机来源标记的派单，会话保存在 Codex 历史中。

## 首次接入

1. **在 Codex 新会话里**说「用 MusePilot 诊断并接入 Muse」。保持电脑在线，至少留一个启用插件的会话。接收任务会使用你的 Codex 额度。
2. **在手机 Muse 里**开一个专用旁聊，把上一步返回的一次性接入说明交给 Muse。核对测试码、回复和回执是否一致。
3. **在同一旁聊里**指定唯一的私人 Space。确认[协作台说明](plugins/musepilot/muse/space.zh-CN.md)后说「请按 MusePilot 通信目录的 `SPACE.txt` 设置这个协作台。以后手机派单只在这里记录原话、完整提示词、进度、答复和支持的文本文件，每次写入后回读核对。」
4. **回到 Codex**，说「为 MusePilot 的新手机派单开启私人协作台自动跟进，并检查状态」。此功能默认关闭。确认 `status` 里的 `online`、`space_sync` 和 `receiver_space_sync` 都为 `true`。旧单不会自动补传。临时跳过某一单时，告诉 Muse「这单不记录」。

## 用手机验证

在已接入的旁聊发一条新任务，然后打开原协作台。

> 让 Codex 为周日的种子交换会写两行邀请语，给我完整正文和内容相同的 invite.txt 文件。

核对任务列表里是否只新增了一条记录。展开详情查看提示词和进度，再到交付中心打开正文和文件。短任务可能很快结束，来不及看到中间状态。

协作台由 Muse 按授权写入。Codex 完成后若手机缺少记录，先让 Codex 用 `history` 查原任务编号，避免重复派单。`space.state` 中的 `pending` 表示等待回读，`partial` 表示缺项或部分内容受保护，`reported` 表示 Muse 回报的版本、状态、字数和文件名匹配。详见[文件限制与隐私说明](docs/protocol.md)。

## 权限与卸载

**请保持本机通信目录私有。** 有写入权限的程序可以投递任务、伪造手机标记或回执。默认会话只读。升级保留本机既有配置，包括 `full`。在该模式下，符合条件的任务可无需逐次审批地执行命令、修改文件和联网。请勿在任务中包含密钥或密码。

卸载前暂停派单，等运行中的任务结束并关闭承载插件的会话。以下命令会保留本机记录和文件。

```powershell
codex plugin remove musepilot@musepilot-kit
codex plugin marketplace remove musepilot-kit
```

[安装与开发验证](docs/setup.md) · [更新记录](CHANGELOG.md) · [MIT 许可](LICENSE)

独立社区项目，与 Meta 和 OpenAI 无隶属关系。仓库不分发 Muse 或 Codex 客户端。
