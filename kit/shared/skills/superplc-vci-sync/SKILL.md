---
name: superplc-vci-sync
description: Bind TIA VCI workspace to project folder and sync PLC code pull/push via SuperPLC MCP. Use when initializing VCI mapping, pulling TIA to local, pushing local edits back, or troubleshooting VCI sync.
---

# SuperPLC VCI Sync

## 选准工作区

- 复用目标 TIA 会话，未连接才查进程并连接。用目标工程的 VCI 配置（通常为 `project/vci.yaml`），核对工程完整路径、PLC、`workspace_name` 及 `RootPath`。每次传项目侧绝对 `local_path`，不得放在 SuperPLC 下。工作区同名仍核实路径。目标不符时停止相关写入。
- 仅初建、迁移或映射确实缺失时按项目流程使用 `superplc_ensure_vci_workspace` 和初次 `superplc_vci_pull`。新对象先建壳并 Connect。VCI 不可用时说明具体错误，不回退到已移除的镜像工具。

## 已有块增量修改

1. 优先用 `superplc_vci_prepare_edit` 定向比对目标块，按当前接口处理博途侧变化。只改已就绪的文件。工具缺失时用受支持的定向比对和拉取，保护本地未同步修改。冲突先分清来源，不盲拉、不强推。
2. 按 `tia-plc-offline-editor` 编辑。按项目要求在正确工作区执行 `verify_vci_ready.py --project-root … --paths …`，核对实际扫描的 PLC 和文件。校验失败、漏扫或目标错位不得推送。多工位场景尤其注意校验器默认配置。
3. 按 `automation.execution_profile` 与本机更严格要求执行。核实目标后立即检查 `superplc_online_status` 为 `Offline` 才可改工程。单块用映射的 `relative_workspace_path` 和所需 `target_object_name`，多块用 `superplc_vci_push_workspace_all(relative_paths=…)` 或受支持的范围事务。预演与应用使用同一份已校验的范围，排除无关改动。本机推送先 dry-run，实际推送和编译需明确授权。按要求在预演后确认，内容未变且已满足时序的确认不重复索取。
4. 同一 TIA PID 的写入串行，禁止并行 Synchronize 或并行挂接 Openness 脚本。已在界面同步则跳过重复推送。按授权回比受影响对象，核实编译、保存结果。仅要求改本地时停在本地。删除、替换、下载和运行值写入分别走专用预览与确认。

遇到 `cannot be deleted in device` 先查同会话争用、原事务终态和已成功项，再排查编码、调用与保护。部分成功不整批重放。先查现有 MCP 和项目、平台工具，不为单站另写脚本或调用私有 VCI 接口。
