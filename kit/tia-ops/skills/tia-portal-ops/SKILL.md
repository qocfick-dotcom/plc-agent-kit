---
name: tia-portal-ops
description: Daily Siemens TIA Portal debug and modify — VCI sync, compile, HW/HMI/PLC. Default kit for any open project. Use with tia-plc-offline-editor for file edits.
---

# TIA Portal Ops

已有工程的 PLC、硬件、HMI 日常修改用本技能。资料校验、模板克隆和首次工作区搭建按 `kit-activation.mdc` 选 Factory 流程。

## 按目标进入

- 查看先只读。需博途时用 `superplc_status` 复用正确会话，未连接才扫描和 attach。失败先核实完整工程路径、窗口和 PID，不另开同一工程，不并行挂接。
- 明确的小改先定向比对目标和直接依赖。使用目标 PLC 的 VCI 绑定与实际映射，调用 `tia-plc-offline-editor` 编辑。保持本地修改、同步、编译保存和实机下载的范围分离。
- 同步按 `tia-vci-auto-push.mdc`、`tia-vci-push-gate.mdc` 与 `tia-scl-editing.mdc`。只对选定对象操作，保留规定的校验、预演、批准、离线状态、串行写入与回读。
- Classic HMI 用 `superplc-hmi-mcp` 与 `tia-hmi-classic-debug-gate.mdc`。独立 HMI 按其工程工具改目标页面或绑定。只改显示无需触碰 PLC。

### 写入路径速选

| 改什么 | 优先 |
|--------|------|
| SCL / DB XML | 按目标 PLC 的实际映射路径增量推送 |
| 标签**地址/增点/注释** | Openness 改 PlcTag → **pull** `IO.xml`；勿整表 VCI Import |
| HMI 文本列表 | MCP write → **read-back**；空项注意 `<p/>` |

### 扩展 MCP（Factory/Ops 共用）

| 工具 | 用途 |
|------|------|
| `superplc_get_cross_references` | 交叉引用 / 未使用对象（Verify V4b） |
| `superplc_plc_build_and_import` | 声明式 PLC spec（按统一执行策略决定 preview/direct apply） |
| `superplc_validate_automation_context` | Construct 前 Openness 自检 |
| `superplc_validate_classic_hmi_offline` | Classic HMI 导出包预检 |

VCI 使用目标配置的绝对 `local_path`，不要再次拼接工作区目录。直接导入后须在同会话完成 VCI Connect，见 `tia-vci-twin-path-gate.mdc`。

## 步序 / HMI

- 步序调试：`plc-sequence-debugging.mdc` + offline-editor skill
- 步序提示：**HMI 绑 `StepNo`**，禁止 Seq 写 `AlarmLV3`（`tia-plc-hmi-boundaries.mdc`）

实时排障先区分原始输入、PLC 写入者、HMI 读取与画面显示。离线修改、编译或模拟通过均不代表现场已生效。
