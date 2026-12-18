# inoplc-mcp 路径与文件参考

## 架构

```text
Cursor MCP (Python 3, src/mcp_main.py)
  └─ src/mcp/tools.py  →  TOOL_SCRIPT_MAP
       └─ HybridExecutor (config.execution.mode)
            ├─ PersistentExecutor → %TEMP%/inoplc-mcp/commands/*.json → watcher.py
            └─ HeadlessExecutor → InoProShop.exe --noUI --runscript=临时 runner
```

真理源在 InoProShop；`.inoplc_workspace/` 仅为快照。

## MCP 仓库路径

| 路径 | 用途 |
|------|------|
| `config.yaml` | executable、profile、ipc.base_dir、workspace.dir_name |
| `src/mcp/tools.py` | MCP 名 → 脚本名 |
| `src/mcp/schemas.py` | 工具 JSON Schema |
| `src/bridge/ipc.py` | `InoPLCIPC.send_command` |
| `src/bridge/executor.py` | Headless / Persistent / Hybrid；export 900s 超时 |
| `src/bridge/launcher.py` | launch / shutdown persistent |
| `src/scripts/watcher.py` | GUI 内 IPC 循环 |
| `src/scripts/tools/*.py` | 每工具 `run(payload)` |
| `src/scripts/lib/*.py` | 公共库 |

## IPC 运行时 `%TEMP%/inoplc-mcp/`

| 文件 | 写入方 | 说明 |
|------|--------|------|
| `ipc_config.json` | launcher | `script_root`, `ipc_base` |
| `ready.signal` | watcher | 就绪标志 |
| `pid.txt` | watcher | watcher PID |
| `commands/{uuid}.json` | Python 3 | `{"tool","payload"}` 瞬态队列 |
| `processing/{uuid}.json` | watcher | 处理中 |
| `results/{uuid}.json` | watcher | 返回；读完后删 |
| `watcher.log` | watcher | **排错首选**，`RUN`/`DONE` + 耗时 |

禁止把 `commands/`、`results/` 当配置编辑。

PowerShell：`Get-Content $env:TEMP\inoplc-mcp\watcher.log -Tail 30`

## Headless 临时文件（系统自动删）

| 模式 | 位置 |
|------|------|
| `inoplc_*_inoplc_runner.py` | 系统 TEMP |
| `inoplc_*_inoplc_payload.json` | 系统 TEMP |

stdout 末行：`RESULT_JSON:{...}`（`lib/result.py`）。

## Agent 调试 JSON（约定路径）

写在 `%TEMP%/inoplc-mcp/`，MCP **不**自动创建：

| 文件 | 用途 |
|------|------|
| `last_export_result.json` | 最近 export 完整返回 |
| `last_tool_result.json` | 任意工具最近返回 |
| `debug_status.json` | status 快照 |

Python 3 直调（推荐）：

```powershell
py -3 scripts/dev/ipc_call.py export_workspace --project "<ProjectRoot>/<name>.project" --output "<ProjectRoot>/.inoplc_workspace" --no-clean --timeout 600
```

结果默认写入 `%TEMP%/inoplc-mcp/last_tool_result.json`。等价内联代码见 `scripts/dev/ipc_call.py`。

## 离线工作区

| 路径 | 内容 |
|------|------|
| `<dirname(.project)>/.inoplc_workspace/manifest.json` | 导出元数据 |
| `PLC/Application/` | POU、GVL、UDT、Task Configuration、PersistentVars |
| `PLC/Device/` | hardware_tree.json、hardware_index.json、io_mapping.csv |

编码：导出 `.st` 为 UTF-8。

## supplements 产物

| 目录 | 文件 | 来源 |
|------|------|------|
| `Task Configuration/` | task_config.json、*/task.json、*/POU/*.st | ScriptEngine 遍历 |
| `PersistentVars/` | declaration.st、persistent_instances.json | GVL `VAR_GLOBAL PERSISTENT` 扫描 |
| `Device/` | hardware_tree.json 等 | Device 树 + CSV |

**禁用** `export_xml`（PersistentVars/Task/Device）— InoProShop 1.9 UI 挂死。

**缺口**：IDE PersistentVars 实例路径中、不在 GVL PERSISTENT 块的变量（如 `GVL_Param.ParamAct`）不会进 declaration.st。

## lib 模块

| 模块 | 用途 |
|------|------|
| `result.py` | ok / fail / emit |
| `helpers.py` | find_by_path、normalize |
| `execute_tool.py` | watcher 加载 tool |
| `export_supplements.py` | Task / Persistent / Hardware 补充 |
| `ui_yield.py` | yield_ui / flush_ui |
| `hw_helpers.py` | 硬件组态 |

## 工具脚本契约

```python
def run(payload):
    from result import ok, fail
    return ok("inoplc_xxx", {"key": "value"})
```

仅 Python 3：`inoplc_launch_persistent`、`inoplc_shutdown_persistent`（`launcher.py`）。

## 故障速查

| 现象 | 处置 |
|------|------|
| errno 13 on clean | `clean: false` 或关 Cursor 标签 |
| export 超时 | timeout ≥ 600s |
| headless 构造函数错误 | 用 watcher 内 in-process export |
| 工程被占用 | 单实例；prepare_headless_export |
| 改 supplements 不生效 | relaunch persistent |
| 磁盘 .st 未进 IDE | write_pou / write_gvl |

## 杂项脚本

| 路径 | 说明 |
|------|------|
| `scripts/dev/ipc_call.py` | Python 3 IPC 直调（export/status 等），结果 → `%TEMP%/inoplc-mcp/last_tool_result.json` |
| `scripts/dev/examples/*.json` | payload 示例 |

**禁止**在仓库根新建 `_*.json` / `_*.py`（已 `.gitignore`）；一次性脚本放 `scripts/dev/`。
