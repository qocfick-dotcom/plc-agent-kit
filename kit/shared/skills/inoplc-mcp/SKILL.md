---
name: inoplc-mcp
description: Operate Inovance InoProShop via inoplc-mcp (persistent IPC, export_workspace, write_pou). Use when editing Inovance/CODESYS projects, .inoplc_workspace offline files, inoplc_* MCP tools, or InoProShop ScriptEngine scripts.
---

# inoplc-mcp 工作流（汇川 InoProShop）

对标西门子 `superplc-mcp` + VCI：**单向 pull** 到 `.inoplc_workspace/`，写回靠单块 MCP 工具，无全局 mapping。

路径、临时 JSON、脚本映射详见 [reference.md](reference.md)。

## 标准顺序（方案 A — 会话保活）

```
1. inoplc_ensure_session  { "project_path": "<绝对路径>.project", "takeover": false }
2. 业务工具（export / write_* / compile …）— 保持 watcher，勿每步 shutdown
3. inoplc_save_project   ← 有写操作时
4. inoplc_release_session  ← 交还手工时（默认 exit_ide=true）
```

`inoplc_status` 可检查 `watcher_ready`、`session_policy`、`project_path`。

- **保活**：同工程已在 watcher 打开 → ensure 直接 `kept_alive: true`
- **接管**：手工窗占锁 → 先 Save All 关窗，或 `takeover: true`（杀其它 InoProShop）
- **不要**在每条工具后 `shutdown_persistent`；只在交还手工时 `release_session`

## 离线分析（推荐）

```
inoplc_export_workspace → 读 .inoplc_workspace/ → write_* → compile → save
```

默认写入 `<dirname(.project)>/.inoplc_workspace/`；可传 `output_dir`。

**export 参数模板**：

```json
{
  "project_path": "<ProjectRoot>/<name>.project",
  "output_dir": "<ProjectRoot>/.inoplc_workspace",
  "clean": true,
  "include_supplements": true,
  "scope": "application"
}
```

Cursor 已打开工作区文件时 → **`clean: false`** 或先关标签（见 rule `inoplc-export-workspace.mdc`）。

**验收**（export 后）：

- `manifest.json`：`project_path`、`supplements.*.exported`
- 抽样：`PersistentVars/declaration.st` 含 `%MB`/`%MX`；`Task Configuration/MainTask/PLC_PRG/implementation.st` 非空；`Device/hardware_tree.json` 有节点

## 写回（无 vci_push）

| 离线改了 | MCP |
|----------|-----|
| POU `.st` | `inoplc_write_pou` + `object_path` |
| GVL | `inoplc_write_gvl` |
| PLCopen | `inoplc_import_pou_xml` |
| 编译 | `inoplc_compile` |
| 落盘 | `inoplc_save_project` |

改磁盘 `.st` **不会**进 IDE；必须显式 write/import。

## MCP 工具分类

| 类别 | 工具 |
|------|------|
| 桥接 | `inoplc_ensure_session`, `inoplc_release_session`, `inoplc_launch_persistent`, `inoplc_shutdown_persistent`, `inoplc_status` |
| 工程 | `inoplc_open_project`, `inoplc_save_project`, `inoplc_project_tree`, `inoplc_export_workspace`, `inoplc_compile` |
| POU/GVL/DUT | `inoplc_read_pou`, `inoplc_write_pou`, `inoplc_read_pou_actions`, `inoplc_write_pou_action`, `inoplc_read_gvl`, `inoplc_write_gvl`, `inoplc_read_dut`, `inoplc_create_*`, `inoplc_delete_object`, `inoplc_rename_object`, `inoplc_import_pou_xml` |
| 设备/IO | `inoplc_export_io_mapping`, `inoplc_import_io_mapping`, `inoplc_inspect_device`, `inoplc_get_device_info`, `inoplc_add_device_child`, … |
| 在线 | `inoplc_set_simulation_mode`, `inoplc_connect_device`, `inoplc_read_variable`, `inoplc_write_variable`, `inoplc_start_stop_application`, `inoplc_download_device` |

IronPython 脚本名 = MCP 名去掉 `inoplc_` 前缀 → `src/scripts/tools/{name}.py`。

## 与 SuperPLC 对照

| 汇川 | 西门子 |
|------|--------|
| `inoplc_export_workspace` | `superplc_vci_pull` |
| `inoplc_write_pou` 等 | `vci_push` + mapping |
| `.inoplc_workspace/` | `.workspace/PLC/` |
| UTF-8 导出 ST | GB18030 push 闸门 |

## 改 MCP 代码后

| 改动位置 | 动作 |
|----------|------|
| `src/scripts/**`（IronPython） | `shutdown_persistent` → `launch_persistent` |
| `src/bridge/**`、`src/mcp/**`（Python 3） | 重启 Cursor MCP 进程 |

调试 IPC 直调：`py -3 scripts/dev/ipc_call.py status`（见 `scripts/dev/README.md`）。

## Agent 汇报

须写明：经 **MCP** / **Python3 IPC 直调** / **headless**；`inoplc_save_project` 是否执行；export `clean` 与耗时；watcher 是否 relaunch；`supplements` 是否 `exported: true`。

## 延伸阅读

- [reference.md](reference.md) — IPC 目录、临时 JSON、lib 模块、故障表
- `docs/OFFLINE_WORKSPACE.md` — 离线目录布局
- `config.yaml` — executable、profile、ipc.base_dir
