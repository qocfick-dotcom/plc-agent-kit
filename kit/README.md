# PLC_WorkSpace 通用规则和技能

只维护本目录。Codex、Claude Code 和 Cursor 使用各自格式的副本，改完主本后运行同一条命令同步。同步不连接设备，不启动客户端，不改 MCP 连接配置。

| 主本 | 用途 |
|---|---|
| [shared/AGENTS.md](shared/AGENTS.md) | 快速修改、深入设计、续调、授权边界 |
| [shared/skills/](shared/skills/) | 现场调试、SuperPLC 的工程流程和 VCI、汇川 InoPLC |
| [shared/rules/](shared/rules/) | SuperPLC 与 InoPLC 的 MCP 使用规则 |
| [tia-ops/](tia-ops/) | 日常博途规则、离线编辑、Classic HMI 和日常运维技能 |
| [project-factory/](project-factory/) | 新建工程的规则、技能与规范，按需启用 |

## 换电脑或同步更新

Windows 安装 Python 3.10 以上。将迁移包解压到 D 盘根目录，或复制包含 `kit` 与 `tools` 的平台目录。建议沿用 `D:\PLC_WorkSpace`。在平台根目录运行以下命令，完成后在三个客户端新开会话。

```powershell
py -3 tools/sync_agents.py --apply
```

- 只比对用 `py -3 tools/sync_agents.py --check`。无变更返回 0，待更新返回 1，发现未知修改返回 2。首次安装遇到同名不同内容也会停下。先核对差异，把要保留的内容合回主本，或保存个人定制。接受本次列出的全部覆盖时才加 `--adopt` 和输出的核对码。
- 文件校验值保存在 `~/.plc-workspace/agent-files.json`，被替换的原文件按时间存入 `~/.plc-workspace/backups/`。需要恢复时从对应批次的 `home` 或 `workspace` 取回所需文件。同步不会删除已退出管理的文件。
- 生成新包用 `py -3 tools/sync_agents.py --pack PLC_Agent_Kit.zip`。输出文件名不能重复。仅打包共享规则、Skill、配套参考资料、规范和同步工具。项目、工程程序、个人配置和备份不在包内。厂商软件、MCP 服务及各自权限要在新电脑另行配置。需要完整工程工具时还须迁移平台工具库。

## 客户端入口

- Codex 使用 `~/.codex/AGENTS.md`。已在 `~/.codex/skills` 使用现场调试技能的机器沿用该目录及 `~/.cursor/skills`。新安装用 Codex 与 Cursor 共同支持的 `~/.agents/skills`。
- Claude Code 使用 `~/.claude/rules/plc-workspace.md`、`~/.claude/skills` 和由平台转换的规则。
- Cursor 在平台根使用 `.cursor/rules/plc-shared.mdc`。已登记实例通过 `kit-activation.mdc` 引用主本。项目内 Cursor 与 Claude 的 TIA Ops 规则和技能入口随同步更新。

## 项目约定

工位、地址、现场记录和具体项目授权只保存在项目目录。项目专用规则在实例 `.cursor/rules/plc-project-context.mdc`。例行同步只更新已有登记项目中的日常 TIA Ops 副本。新建项目或更改 Factory 规则和项目专用规则时，按项目原有组合执行以下命令。仅使用日常 Kit 的项目省略两条命令末尾的 Factory 参数。

```powershell
py -3 tools/sync_kits_to_project.py <项目路径> --factory
py -3 tools/verify_kits_sync.py <项目路径> --expect-factory
```

只迁移规则时也可先在空的用户目录验证。将 ZIP 解压到临时平台根，以 `--home <临时用户目录>` 运行同步脚本，在该临时根和临时用户目录中核对结果。
