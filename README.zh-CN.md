# <img src="plugins/musepilot/assets/icon.png" width="56" height="56" align="absmiddle" alt="">MusePilot

[English](README.md) · **[安装指南](#安装插件)** · [下载插件 ZIP · v0.4.0](https://github.com/xiaoxi06910/MusePilot/releases/download/v0.4.0/MusePilot-0.4.0.zip) · [升级旧版](docs/setup.md#upgrade) · [常见问题](docs/setup.md#troubleshooting)

**在 Muse 里，一句话派单。** 你用手机说需求，Muse 整理成提示词，交给 Windows 电脑上的 Codex 执行。授权后，打开 Muse 私人协作台，就能在同一条记录里查看原话、完整提示词、进度和成品。

https://github.com/user-attachments/assets/1767355f-9735-4725-9c8a-5845d043c839

[下载原画质视频](https://github.com/xiaoxi06910/MusePilot/releases/download/v0.4.0/MusePilot-intro.mp4) · 27 秒 · 1080p 60 帧 · 中文界面演绎

<details>
<summary>查看视频封面</summary>

[![在 Muse 里，一句话派单。](docs/musepilot-cover.jpg)](https://github.com/xiaoxi06910/MusePilot/releases/download/v0.4.0/MusePilot-cover.jpg)

</details>

## 安装插件

MusePilot 是装在 Windows 电脑上的 Codex 插件。手机派单时，电脑需要保持在线，并至少开着一个启用插件的 Codex 会话。执行任务会消耗你的 Codex 额度。

- **Windows 10 或 11（x64）**，能通过 `python` 命令运行 Python 3.13。无需安装第三方 Python 包。
- **Codex** 的原生 CLI 已登录，支持插件和 App Server。
- **Meta Muse** 已装在手机和这台电脑上，电脑端有权访问本机文件。

**请使用可信的 Windows 账户**，确保只有自己能访问通信目录。新装默认使用临时只读会话，升级会沿用[已有权限](#权限与卸载)，包括完整访问权限。

**已安装 Git** 的用户可在 PowerShell 里运行以下三行。

```powershell
codex plugin marketplace add xiaoxi06910/MusePilot --ref v0.4.0
codex plugin add musepilot@musepilot-kit
codex plugin list --marketplace musepilot-kit --json
```

<details>
<summary><strong>没有 Git？展开查看 ZIP 安装步骤</strong></summary>

下载 [MusePilot-0.4.0.zip](https://github.com/xiaoxi06910/MusePilot/releases/download/v0.4.0/MusePilot-0.4.0.zip)，用 [SHA256SUMS.txt](https://github.com/xiaoxi06910/MusePilot/releases/download/v0.4.0/SHA256SUMS.txt) 核对文件。完整解压并保留隐藏的 `.agents` 文件夹。在同时包含 `.agents` 和 `plugins` 的目录打开 PowerShell。

```powershell
codex plugin marketplace add .
codex plugin add musepilot@musepilot-kit
codex plugin list --marketplace musepilot-kit --json
```

安装后请保留解压目录及其位置。

</details>

看到 `installed` 列表里有 `musepilot@musepilot-kit`，且 `enabled` 为 `true`，就说明插件已启用。首次接入前，接收端显示离线是正常的。

**想让每个项目都有独立会话？** 首次接入前可按[侧栏分组说明](docs/setup.md#optional-sidebar-setup--可选侧栏分组)设置 **MUSE** 分组。启用后，会话保存在 Codex 历史里，只接收带手机来源标记的派单。

## 首次接入

1. **电脑 Codex** 新开会话，发送「请用 MusePilot 诊断并接入 Muse」。保持这个会话开启。
2. **手机 Muse** 开一个专用旁聊，发送 Codex 返回的一次性接入说明。核对测试码是否原样返回、Muse 是否发回对应的回执。

### 开启协作台自动跟进

此功能默认关闭。开启后只跟进带手机标记的新任务，旧任务不会自动补传。某一单想跳过协作台时，告诉 Muse「这单不记录」，本机仍会保留任务历史。

1. **在刚才的 Muse 旁聊里**指定一个[私人协作台](plugins/musepilot/muse/space.zh-CN.md)，发送「请按 MusePilot 通信目录的 `SPACE.txt` 设置这个协作台。以后手机派单只在这里记录原话、完整提示词、进度、答复和支持的文本文件，每次写入后回读核对。」
2. **回到 Codex**，发送「为 MusePilot 的新手机派单开启私人协作台自动跟进，并检查状态」。确认 `online=true`、`paused=false`、`space_sync=true`、`receiver_space_sync=true`。

## 用手机验证

在已接入的 Muse 旁聊里，照着视频发一条任务。

> 让 Codex 给松果书店写一份读书会通知，时间是周六下午三点。给我完整正文，再附一份内容相同的「读书会.txt」。

开启自动跟进后，打开原协作台，核对是否只新增了一条任务记录。

| 在哪里看 | 可以核对什么 |
|---|---|
| 任务记录 | 对照你的原话和 Muse 实际发送的完整提示词，查看时间线、追问和回执。 |
| 项目 | 在「松果书店」下找到这次任务。后续修改沿用同一个项目名。 |
| 交付中心 | 打开通知正文和 `读书会.txt`，核对内容是否一致。大文件和二进制文件留在电脑上。 |

短任务可能很快结束，来不及看到中间状态。若协作台缺记录，先让 Codex 用 `history` 查原任务编号，避免重复派单。[查看排查步骤](docs/setup.md#troubleshooting)

## 权限与卸载

手机来源标记无法验证身份。能写入本机通信目录的程序可以投递任务或伪造回执。若本机已设为 `full`，符合条件的任务可直接执行命令、修改文件和联网，无需逐次审批。请勿在任务中填写密钥或密码。[查看文件限制与隐私说明](docs/protocol.md)

卸载前暂停派单，等任务结束并关闭承载插件的会话。以下命令保留本机记录和文件。

```powershell
codex plugin remove musepilot@musepilot-kit
codex plugin marketplace remove musepilot-kit
```

[版本说明](https://github.com/xiaoxi06910/MusePilot/releases/tag/v0.4.0) · [更新记录](CHANGELOG.md) · [开发验证](docs/setup.md#development--开发验证) · [反馈问题](https://github.com/xiaoxi06910/MusePilot/issues) · [MIT 许可](LICENSE)

独立社区项目，与 Meta 和 OpenAI 无隶属关系。仓库不分发 Muse 或 Codex 客户端。
