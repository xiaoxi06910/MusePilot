# MusePilot

[English](README.md) · [下载插件](https://github.com/xiaoxi06910/MusePilot/releases/latest) · [升级与排错](docs/setup.md#upgrade)

**在 Muse 旁聊交代工作，在 Muse 私人协作台查看进度和成果。** MusePilot 是 Windows 版 Codex 插件。你明确交代任务后，Muse 保留原话，整理提示词，交给 Codex 处理，再按任务编号核对回复。日常无需自己复制提示词。

## 在 Muse 里怎么用

在已接入的旁聊说「让 Codex 帮我写一条周末市集通知。周六开场从上午九点推迟到十点，地点不变。只给我草稿，不要发出去。」续做时沿用原项目名，查进度时用原任务编号。

指定一个 **Muse 私人 Space** 作为协作台。授权 Muse 写回并核对后，就能在里面查看三类记录。

| 位置 | 可以查看的内容 |
|---|---|
| 任务记录 | 获准保存的原话和实际提示词、进度、追问及验收回执 |
| 项目 | 同一项工作的历次任务与续做关系 |
| 交付中心 | 核对过的文字成稿、文件与来源 |

插件通过本机文件回传结果。Muse 需要有权写入该私人空间，并在写入后回读核对。任务完成不代表协作台已经更新或手机已经收到推送。记录缺失时先查原编号，避免重复派单。

## 安装插件

需要 Windows 10 或 11、可用 `python` 命令启动的 Python 3.13、已登录且支持本地插件与隔离会话的 Codex CLI，以及已获本机文件访问权限的 Muse Windows 客户端。无需第三方 Python 包。已有安装请先看[升级步骤](docs/setup.md#upgrade)。

在 PowerShell 运行以下命令。

```powershell
codex plugin marketplace add xiaoxi06910/MusePilot --ref v0.3.0
codex plugin add musepilot@musepilot-kit
codex plugin list --marketplace musepilot-kit --json
```

也可完整解压发布页的 ZIP，保留隐藏的 `.agents` 文件夹。进入同时含有 `.agents` 和 `plugins` 的目录，把第一行换成 `codex plugin marketplace add .`，再执行后两行。请保留这个目录及其位置。

如需在 Codex 的 **MUSE** 分组中为每个项目保留一条独立会话，首次连接前可在解压目录运行下方命令。它会创建或复用兼容的分组、启用只读桌面会话，并只接收带手机来源标记的任务。会话保存在 Codex 历史中，旧会话不会自动迁移。

```powershell
python -B plugins/musepilot/scripts/setup_desktop.py --language zh-CN
```

## 首次接入

1. 新开一个启用插件的 Codex 会话，说「用 MusePilot 检查连接并接入 Muse」。接收任务会使用你的 Codex 额度。
2. 在专用 Muse 旁聊确认一次性接入说明。若要求手机发起，就在手机上确认。核对随机测试码、对应回复和回执。
3. 请 Muse 按[私人协作台说明](plugins/musepilot/muse/space.zh-CN.md)使用你指定的 Space。已有协作台就沿用原空间，说明可以保存哪些内容。确认 Muse 能写入并读回对应记录。
4. 保持承载插件的 Codex 会话可用。关闭最后一个承载会话后停止接收，重新加载可继续排队中的任务。结果不明的任务需先核实。

## 权限与卸载

**请保持通信目录私有。** 任何能写入该目录的程序都能投递任务、伪造手机标记或回执。默认会话临时且只读，接收端可按任务编号保存新的文本文件。安装和分组脚本均不开启完全访问。升级保留本机既有配置。此前配置为 `full` 的电脑上，符合条件的任务可无需逐次审批地运行命令、修改文件和联网。两端仍使用各自的账号和在线模型。详见[通信与隐私说明](docs/protocol.md)。

卸载前暂停派发，等任务结束后关闭承载会话。执行以下命令后，本机历史与交付文件仍然保留。

```powershell
codex plugin remove musepilot@musepilot-kit
codex plugin marketplace remove musepilot-kit
```

[安装与开发验证](docs/setup.md) · [更新记录](CHANGELOG.md) · [MIT 许可](LICENSE)

独立社区项目，与 Meta 和 OpenAI 无隶属关系。仓库不分发 Muse 或 Codex 客户端。
