# 文件夹与路径规则

下文用 `<平台根>` 表示包含 `kit/`、`tools/` 的目录，默认示例为 `D:\PLC_WorkSpace`。`<项目根>` 是一个具体项目的顶层目录。尖括号里的名称均为占位符。

## 从哪个目录打开

| 工作内容 | 打开目录 | 使用方式 |
| --- | --- | --- |
| 维护通用规则和技能 | `<平台根>` | 修改 `kit/` 主本，再同步到客户端 |
| 调试已有工程 | `projects/ops/<Code>/` | 默认使用 `tia-ops` |
| 从输入表搭建新工程 | `projects/factory/<Code>/` | 在 `tia-ops` 基础上按阶段使用 `project-factory` |
| 建立本地项目样板 | `projects/_skeleton/` | 可选，只保留空结构，项目实例各自维护 |

已有 Factory 工程做明确的小改时，直接走日常修改路径。无需移动目录或重新执行建项流程。

## 平台目录

```text
<平台根>/
├─ kit/
│  ├─ shared/            AGENTS.md、共享规则与技能
│  ├─ tia-ops/           日常修改、VCI、HMI
│  └─ project-factory/   工程搭建、规则、规范模板
├─ tools/                客户端同步、项目同步、校验和发布
├─ cursor_kits_manifest.json
├─ docs/                 路径约定
└─ projects/             本地自建，不进入公开清单
   ├─ _skeleton/
   ├─ ops/<Code>/
   └─ factory/<Code>/
```

维护规则时编辑 `kit/<类别>/rules/`。每个技能使用 `kit/<类别>/skills/<技能名>/SKILL.md` 入口，补充材料跟随技能放到 `references/`、`scripts/` 或 `agents/`。项目差异留在项目配置。新增脚本前先核对现有 MCP、平台 `tools/` 和项目 `05_build/tools/`，可复用的能力只维护一份。

## 项目目录

项目资料只保存在本地或获准的私有仓库。按需建立下列目录。

| 相对项目根 | 放什么 |
| --- | --- |
| `project/project.yaml` | 平台根 `platform.root`、阶段和启用的规则包 |
| `project/vci.yaml` 或 `project/vci_<目标>.yaml` | 每台 PLC 的工作区名、工程绑定和本机路径 |
| `01_inputs/` | 原始图纸、硬件表、IO 表与工艺输入 |
| `02_design/manifests/` | 已核实的设备、信号、工位和接口映射 |
| `03_tia/` | 博途工程及本地工程资料 |
| `.workspace/` | 项目侧 VCI 工作区示例，以实际映射为准 |
| `05_build/` | 构建产物和项目专用工具 |
| `06_verify/` | 编译、核对结果与调试证据 |
| `07_twin/` | 可选的模型、动作验证与仿真 |
| `08_hmi/`、`08_knowledge/` | 可选的 HMI 应用与项目经验 |
| `.cursor/rules/plc-project-context.mdc`、`AGENTS.md` | 实例专用约束，设备信息和授权范围仅在本项目生效 |

工作区名、博途中的 RootPath 和实际目录要一致。调用 VCI 工具时传目标项目侧工作区的绝对 `local_path`。多 PLC 分别核实，禁止把平台根、模板或其他项目的导出目录用作写入目标。换电脑后重查所有绝对路径和映射，复制目录不会自动重建工程绑定。

## 客户端副本

`~` 表示当前用户目录。安装时由脚本定位，个人目录无需写入通用规则。

| 客户端 | 生成位置 |
| --- | --- |
| Codex | `~/.codex/AGENTS.md`、`~/.codex/rules/cursor/` 与共享技能目录 |
| Claude Code | `~/.claude/rules/`、`~/.claude/skills/` 及项目 `.claude/` |
| Cursor | 平台 `.cursor/rules/plc-shared.mdc`、项目 `.cursor/` 与共享技能目录 |

新安装的 Codex 和 Cursor 共用 `~/.agents/skills/`。检测到原有 `~/.codex/skills/plc-commissioning/SKILL.md` 时，沿用 `~/.codex/skills/` 和 `~/.cursor/skills/`。不要直接编辑生成副本。冲突备份位于 `~/.plc-workspace/backups/`。

## 同步项目副本

在平台根运行。把 `MyProject` 换成已有项目目录。首次同步前先保留项目内手工维护的同名规则。下列两组按项目类型选一组。

```powershell
py -3 tools/sync_kits_to_project.py projects/ops/MyProject
py -3 tools/verify_kits_sync.py projects/ops/MyProject

py -3 tools/sync_kits_to_project.py projects/factory/MyProject --factory
py -3 tools/verify_kits_sync.py projects/factory/MyProject --expect-factory
```

日常运行 `tools/sync_agents.py --apply` 会更新已登记项目的日常规则副本。Factory 内容或项目专用规则变化时，重新执行对应项目的同步与校验。客户端同步、项目副本同步、GitHub 发布和博途工程操作各自独立。
