---
name: superplc-workflow
description: SuperPLC staged workflow for template-based TIA projects. Use when connecting TIA, running intake/design/construct/program/verify phases, reading project manifests, or coordinating VCI sync.
---

# SuperPLC Project Workflow

Apply the generic phase gates here. Read hardware models, stations, addresses, process conventions, and object-owner names from project inputs, the selected template profile, and project manifests.

## Project Folder Contract

Each project (Cursor workspace) follows:

```
<ProjectRoot>/
├── .workspace/
│   └── PLC/                   # TIA VCI export (offline edit target)
├── project/
│   ├── stations.yaml          # station index (template reference)
│   └── vci.yaml               # VCI binding (local_path, names)
├── 01_inputs/                 # Excel: IO表, 机电交互, 动作逻辑, 硬件组态
├── 02_design/                 # Agent design artifacts
│   ├── design_manifest.yaml   # approval gate
│   ├── open_questions.md
│   └── manifests/             # hardware, network, tags, stations
├── 03_tia/                    # .ap20 TIA project file
├── 05_build/                  # AML, Openness logs, build reports
└── 06_verify/                 # checklist, gap reports
```

Use the target PLC’s absolute project-side VCI root. The layout above is illustrative. Never use `04_plc_workspace/`.

## Four Phases + Two Gates

| Phase | Agent work | Human gate |
|-------|-----------|------------|
| **Intake** | Read/validate `01_inputs/` Excel | inputs complete |
| **Design** | Generate `02_design/` manifests + Q&A | `design_manifest.yaml` approved |
| **Construct** | MCP: HW/tags from manifests (future tools) | approve before bulk programming |
| **Program + Verify** | Edit `PLC/` offline, VCI push, checklist | `06_verify/` pass |

## Phase Details

### Intake

- Expected inputs in `01_inputs/`:
  - `IO表.xlsx`
  - `机电交互表.xlsx`
  - `动作逻辑.xlsx`
  - `硬件组态表.xlsx`
- Validate column headers and cross-references; report gaps in `02_design/open_questions.md`.

### Design

- Output `02_design/manifests/*.yaml` from the approved inputs and selected template profile. Do not keep a template hardware model, firmware, station range, or address when project inputs specify a different value.
- `design_manifest.yaml` must list: project code, PLC name, station list, approval status.
- **Do not proceed to Construct** until `approval: approved`.

### Construct (MCP-assisted)

1. Attach to the already open target project when available. Otherwise clone the selected template `.apXX` into `03_tia/` and open it.
2. Confirm the exact project and PLC boundary before mutation.
3. `superplc_hw_list` — baseline hardware JSON → `02_design/manifests/hardware.yaml`
4. `superplc_hw_catalog_search` / `superplc_hw_create_device` / `superplc_hw_set_attributes` — apply diffs
5. `superplc_compile` — log to `05_build/`

### Program + Verify

Use `superplc-program` and `superplc-vci-sync`. For a scoped edit in an existing project, check the affected objects without restarting Intake or Construct. Apply the full checklist at project acceptance.

### Existing-object reuse gate

Before creating PLC tag tables, DBs, or blocks, inspect the project tree and read the existing objects with the same responsibility.

- Resolve preferred owner names from the selected template profile or `project/project.yaml`. Names such as `Input`, `Output`, `I_Phy_DB`, or `ManualMain` are template conventions, not universal names.
- Merge into the existing responsibility owner and keep one authoritative source. Do not create a project-prefixed parallel IO table, physical IO DB, or manual-program family for the same role.
- Generate PLC tags only from the project-approved real-point selection. Under the current intake schema this normally means `AssignStatus=Used`; template, previous-project, spare, and unused points remain outside active PLC tag tables.
- Permit `create_if_missing=true` only after the inspection proves that no suitable target exists.
- Before deleting a duplicate object, remove its references and compile the migrated callers. The final project must have one authoritative IO source.

## Tool Reuse Gate

Keep the existing SuperPLC MCP tool surface compatible. Optimizing project scripts must not remove, rename, or duplicate MCP tools.

Before creating any `.py`:

1. Grep/Glob `<ProjectRoot>/05_build/tools` and `D:/PLC_WorkSpace/tools`.
2. Check the existing MCP schemas for the requested operation.
3. Prefer existing MCP, then platform shared tools, then parameterize a near-match.
4. Put station differences in project YAML/manifest; do not create `opXX_*.py`.

Fixed routes: scoped VCI push → `superplc_vci_push_workspace_all(relative_paths=...)`; HMI IO text build → `D:/PLC_WorkSpace/tools/plc_tool.py hmi-text-build`; HMI text apply → `superplc_hmi_write_text_list`; HMI discrete-alarm ID text → `superplc_hmi_sync_alarms_from_plc(discrete_alarm_texts=..., dry_run=true)`; IO XML patch → `plc_tool.py io-xml-patch`; schematic dump/scan → `plc_tool.py schematic-scan`; schematic IO extract/crosswalk → `plc_tool.py schematic-io`; project script gate → `plc_tool.py tool-audit --strict`; VCI preflight → `D:/PLC_WorkSpace/tools/verify_vci_ready.py`.

After adding or changing project Python, run the strict audit. Allow only time-bounded entries from `project/tool_exceptions.yaml`; do not use a permanent wildcard exception.

## Core MCP Tool Routes

- Status: `superplc_status`
- Connection: `superplc_scan_processes`, `superplc_connect`
- Project: `superplc_clone_project`, `superplc_open_project`, `superplc_close_project`
- Hardware: `superplc_hw_list`, `superplc_hw_read_device`, `superplc_hw_catalog_search`, `superplc_hw_create_device`, `superplc_hw_set_attributes`
- Inspect: `superplc_project_tree`, `superplc_read_block`, `superplc_read_tag_table`
- VCI: `superplc_vci_status`, `superplc_ensure_vci_workspace`, `superplc_vci_pull`, `superplc_vci_push`
- Build: `superplc_compile`

Use the exact absolute `local_path` and `workspace_name` from the selected PLC binding (normally `project/vci.yaml`).

## What Not To Do

- Do not use `_workspace/`, `mirror/`, or SuperPLC-side `vci_workspace/`.
- Do not use removed tools or UI/debug-panel APIs.
- Do not invent project-specific behavior in this generic template phase.

## Openness Online Engineering

- Read/configure: `superplc_online_configuration`, `superplc_online_status`,
  `superplc_online_connect`, `superplc_online_disconnect`.
- Compare: `superplc_online_compare_software`.
- Offline table exchange: `superplc_watch_table_list`, `superplc_watch_table_export`,
  `superplc_watch_table_import` (`dry_run=true` by default).
- Download: `superplc_download_preview` then, only after explicit user confirmation,
  `superplc_download_apply(confirmation="DOWNLOAD_TO_PLC")`.
- Station upload: `superplc_upload_preview` then, only after explicit user confirmation,
  `superplc_upload_apply(confirmation="UPLOAD_STATION_TO_PROJECT")`.
- These Openness tools do not provide live values, modify, force activation, program
  status/power flow, breakpoints, or single-step debugging.
- TIA project attachment and PLC online state are separate. Before changing PLC program,
  types, tags, hardware, addresses, VCI mappings, or running a non-dry-run import/sync/
  push, call `superplc_online_status` and require the exact state `Offline`.
- `Connecting`, `Online`, `Disconnecting`, `Incompatible`, `NotReachable`, `Protected`,
  and a failed/unknown status check all block offline engineering mutations.
- A non-Offline PLC permits read-only inspection, online compare/diagnostics, runtime
  reads, and separately previewed/confirmed download or upload workflows only.

## Execution Policy

- Read `project/project.yaml` and `kit/project-factory/specs/automation_execution_policy.yaml`; an absent profile means `experimental`.
- Honor stricter host and tool requirements. On this host always preview VCI pushes and obtain explicit approval for actual push and compile.
- Exact project/PLC matching, `Offline` engineering state, same-PID write serialization, post-write readback, compile, and save verification are never relaxed.
- Destructive changes and deployment/runtime writes always retain preview and operation-specific confirmation.

## OPC UA Runtime Values

- Use the `superplc_opcua_*` tools for live values; this is separate from TIA Portal
  Openness.
- Discover endpoints and explicitly trust the exact server certificate fingerprint
  before a secure connection.
- Never pass plaintext passwords; use `password_env`.
- Use subscriptions plus polling for repeated reads and require `Good` value status.
- Runtime writes require a connection `write_allowlist`, a successful write preview,
  its short-lived single-use token, and
  `confirmation="WRITE_OPCUA_VALUE"`.
- Do not silently fall back to PLC Web API, native S7 communication, or insecure OPC UA.

## Default S7 Runtime Values

- Use `superplc_s7_*` as the default live-value transport for I/Q/M and standard,
  non-optimized DB addresses. OPC UA remains an explicit alternative.
- Classic S7 PUT/GET is unencrypted and is limited to an isolated engineering network.
- Use Openness tag-table catalog building for logical addresses; never guess optimized
  DB or unknown member offsets.
- Prefer merged `read_many` calls and bounded change watches.
- S7 writes require an exact connection allowlist, preview, a short-lived single-use
  compare-and-set token, read-back verification, and
  `confirmation="WRITE_S7_VALUE"`.
- Input writes are always blocked; output writes require explicit per-entry permission.
