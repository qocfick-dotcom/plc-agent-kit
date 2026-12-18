# PLC Agent Kit

一套供 Codex、Claude Code 和 Cursor 共用的 PLC 工程规则和 11 个技能。只在 [kit/](kit/) 维护通用内容，客户端副本由脚本生成。工位、设备、地址、工程文件和调试记录留在本地。

| 要做的事 | 从这里开始 |
| --- | --- |
| 明确的小改、现场续调、复杂设计 | [工作方式](kit/shared/AGENTS.md) · [调试技能](kit/shared/skills/plc-commissioning/SKILL.md) |
| 选择平台、项目目录和 VCI 工作区 | [文件夹与路径规则](docs/paths.md) |
| SuperPLC、InoPLC 与现场沟通 | [7 个共享技能](kit/shared/skills/) · [工具规则](kit/shared/rules/) |
| 博途离线编辑、日常维护和 Classic HMI | [3 个日常技能](kit/tia-ops/skills/) · [修改从简](kit/tia-ops/rules/plc-debug-simplify.mdc) |
| 从输入表到工程搭建 | [项目搭建技能](kit/project-factory/skills/plc-project-factory/SKILL.md) · [通用规范与空模板](kit/project-factory/specs/) |

## 换电脑安装

准备 Windows 和 Python 3.10 或以上版本。用 Git 克隆到一个空目录，例如 `D:\PLC_WorkSpace`。也可以下载 ZIP 后解压，在包含 `kit` 和 `tools` 的根目录运行以下命令。

```powershell
py -3 tools/sync_agents.py --check
py -3 tools/sync_agents.py --apply
py -3 tools/sync_agents.py --check
```

首次检查会显示待安装项。安装后应显示 `0 changes`。如检测到已修改的同名文件，先比较并合并，再按 [同步说明](kit/README.md) 处理。完成后在客户端新开会话。换路径时，另行检查项目配置与规则示例里的平台根、VCI 和外部工具路径。

本仓库提供规则、技能和同步脚本。MCP 服务、厂商软件、工程生成器和工程专用检查工具需按环境另行配置。安装不会连接设备、下载程序或授予现场权限。硬件清单和工艺参数须从各自工程取得。

## 更新

- **更新本机**　Git 克隆可在工作区干净时运行 `git pull --ff-only`，再运行上面的客户端同步命令。项目级规则见 [路径说明](docs/paths.md#同步项目副本)。
- **发布自己的通用修改**　在独立克隆中维护公开文件。首次确认 `origin` 是自己有写权限的 GitHub 仓库，地址为 `https://github.com/OWNER/REPO.git`，当前分支为 `main`。将下面的占位符换成实际所有者及仓库名。

```powershell
git config --local plcKit.publishRepo "OWNER/REPO"
py -3 tools/publish.py --check
```

之后双击 [Sync-GitHub.cmd](Sync-GitHub.cmd) 即可检查、提交、推送并核对远端。没有变化时跳过提交。此操作只发布克隆内 [公开清单](public-files.json) 的文件。请先剔除客户资料、个人信息、连接参数和真实现场示例。脚本能识别部分常见模式，无法判断任意正文是否涉密。

新增文件、改清单、已有暂存或分支分叉时，先人工核对。发布脚本不会强推，也不上传本机配置、项目目录或历史备份。
