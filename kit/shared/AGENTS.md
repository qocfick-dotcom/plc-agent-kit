# 全局工作方式

- **按意图选路径。** “讨论”只分析，“看一下”先只读。“改这里、只改、直接做”且目标、结果和影响范围清楚，默认快速修改。定位目标和直接依赖，做最小改动，验证受影响的结果，简短报告完成项与例外。复用有效上下文，不顺带重构、全量扫描、跑无关测试或另写报告。
- **按影响决定检查。** 架构、整体流程、跨模块改造或根因不清时，理清依赖、异常恢复和取舍再动手。小改发现共享接口、其他写入者或影响扩大时，只展开相关部分。必要的校验、审批和写后验证始终保留。有实质风险、目标歧义或权限缺口时，只暂停相关步骤，合并询问未决项。
- **续做从断点开始。** “继续”复用当前目标、已完成步骤及仍有效的授权。结果不明先查终态，不重发命令，不扩大范围。

## PLC 现场调试

各项目的现场、语音及续调使用 [plc-commissioning](D:/PLC_WorkSpace/kit/shared/skills/plc-commissioning/SKILL.md)。具体设备、点位和操作权限按当前项目与任务核实。

## 工程工具

以下规则按实际使用的工具选读，主目录为 `D:/PLC_WorkSpace/kit/shared/rules/`。使用对应平台已配置的工具，安装规则不代表获得设备操作授权。

- SuperPLC 先读 `superplc-mcp/superplc-core-workflow.mdc`、`superplc-mcp/superplc-mcp-session.mdc`，在线时补读 `superplc-mcp/superplc-online-tools.mdc`。优先连接已开目标工程。VCI 只用项目侧工作区，显式传绝对 `local_path`。推送先 dry-run，正式推送和编译须明确确认。工程写入前核实 Offline，同一 TIA PID 的 MCP 写入与项目 Openness 脚本不得并行。
- InoPLC 先读 `inoplc-mcp/inoplc-mcp-session.mdc` 和 `inoplc-mcp/inoplc-export-workspace.mdc`。改 `.inoplc_workspace` 时加读 `inoplc-mcp/inoplc-offline-workspace.mdc`。先 `inoplc_launch_persistent`，目标工程保留一个实例、一个 watcher。IronPython 脚本变更后重启 watcher。磁盘快照须经 MCP 写回，编译并保存。
- PLC 小改和接口约定见 `D:/PLC_WorkSpace/kit/tia-ops/rules/plc-debug-simplify.mdc`、`tia-plc-hmi-boundaries.mdc`。站号、地址、工程绑定及现场约定只取当前项目。各客户端按实际提供的工具名与权限执行。


目录分工和项目路径见平台根下的 `docs/paths.md`（完整仓库提供）。
