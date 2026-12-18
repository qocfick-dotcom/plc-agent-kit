---
name: plc-project-factory
description: Optional Intake→Design→Construct→VCI bootstrap→Program pipeline from standard Excel + TIA template. Enable via project/project.yaml enabled_kits. Not for daily debug/edit — use kit/tia-ops.
---

# PLC Project Factory（可选 Kit）

Process-specific station logic lives in `01_inputs` workbook and optional `02_design/process/`—not in this skill.

**Kit 路径**：`PLC_WorkSpace/kit/project-factory/`  
**启用**：`project/project.yaml` → `enabled_kits` 含 `project-factory`，或 `phase.mode: factory`  
**日常博图调试**（改块/push/编译/HMI）→ 使用 `kit/tia-ops/` 与 skill `tia-portal-ops`，**不**加载本 skill 的 Construct 闸门。

Specs 真理源在本 kit：`specs/intake_workbook_schema.yaml`、`specs/auto_seq_step_convention.yaml`（项目 `02_design/specs/` 可 override）。

## Folder Contract

Read `project/project.yaml` and `project/vci.yaml` for paths. Schema: `kit/project-factory/specs/` or project override.

```
<ProjectRoot>/
├── .workspace/PLC/     # VCI offline edit (default)
├── 01_inputs/          # Primary workbook + 参考/
├── 02_design/
│   ├── design_manifest.yaml
│   ├── open_questions.md
│   ├── specs/intake_workbook_schema.yaml
│   ├── manifests/      # Design outputs
│   └── process/        # Optional line/process guides (project-specific)
├── 05_build/tools/
└── 06_verify/checklist.yaml
```

## Phases

### 1 Intake

- Validate workbook sheets/columns per schema.
- Cross-check IO ↔ HW config ↔ mechatronics.
- Log gaps in `02_design/open_questions.md`.

### 2 Design

- Emit/update `02_design/manifests/*.yaml` (network, tags plan, construct checklist).
- Q&A until manifest lists resolved or accepted risks.
- Set `design_manifest.yaml` → `gates.design_approved: true` only after human approval.

### 3 Construct

- Open/copy TIA project from `template_ap20`.
- **HW playbook（必读）**：`kit/project-factory/specs/construct_hw_playbook.yaml` — 创建前查 `proven`/`blocked`/`hang_risk`；按当前项目的产品目录核对组件与版本；MCP `OPERATION.BUSY` **禁止**立即重试。
- Create devices/modules/buses per `02_硬件组态`; **IO StartAddress must match `03_IO表`**.
- **命名硬规则**（必遵）：`plc-naming-conventions.mdc` — PN `DeviceName`=`类型_OPxx_用途[XYZR]` 对齐图纸；IO `i/oOPxx_英文缩写`；DB 伺服/气缸组变量 Comment 标明轴/机构。
- **创建后写日志**：`05_build/reports/construct_hw_create_log.yaml`（intent/actual TID、槽位/I/Q、success|failed|hang、是否 Save）；稳定条目再 promote 进 playbook。
- MCP: `superplc_status`, `connect`, hardware tools as available.
- **图纸关卡**：`drawing_baseline_frozen` 未勾选或 IO 与最新图冲突时，停在 Intake/IO，**不**归因于 MCP 能力。
- **VCI bootstrap** (mandatory sub-step — see rule `tia-vci-workspace-bootstrap.mdc`):
  1. Clone may inherit template VCI workspace(s) — **delete** in TIA UI if name ≠ `vci.yaml` `workspace_name` (do not only `update_workspace` path).
  2. Empty project-side `<workspace_dir>/` (no copied template `PLC/`).
  3. `superplc_ensure_vci_workspace` with `local_path` = absolute `.../<workspace_dir>`, `workspace_name` from `vci.yaml`.
  4. **TIA VCI UI**: map **entire PLC software** (blocks + types + tag tables). MCP cannot replace this step.
  5. Confirm `mapping_count > 0`, then **`superplc_vci_pull`** — local paths must match TIA (`PLC/程序块`, `PLC 数据类型`, `PLC 变量`).
  6. Final state: **one** project workspace only; not all mappings `WorkspaceFileMissing`.
- Record construct state in `06_verify/checklist.yaml` (`construct_vci_bootstrap`).

### 4 Program + Verify

1. Edit under `.workspace/PLC/` using `tia-plc-offline-editor` (after bootstrap pull).
2. **命名/注释**：Seq/Init 详细中文注释；气缸/伺服 DB 组变量 Comment 精简标轴（`plc-naming-conventions.mdc` §3）。
3. **Rollout**: one **reference station** compile-clean first, then copy/generate others.
4. **Auto/Init**: align `05_工位逻辑` / `07_初始化逻辑` / `08_线体运行逻辑` (`plc-auto-seq-framework.mdc`).
5. **New blocks**: VCI Connect or create shell in TIA before push (`tia-vci-twin-path-gate.mdc`).
6. **Step prompts**: HMI binds `OPxx_Seq_DB.StepNo` — not `AlarmLV3` in Seq (`tia-plc-hmi-boundaries.mdc`).
7. **Verify + push（默认增量）**：`verify_vci_ready.py --paths` on changed files only → `vci_push_workspace_*.py --paths` same list (`tia-vci-auto-push.mdc`). Full scan/push only for bulk rollout or pre-release.  
8. Skip push if user already synced in TIA UI; still incremental verify on changed `.scl`.  
9. `superplc_compile`; fix errors; loop.
10. Complete `06_verify/checklist.yaml` V1–V6 + **V4b** (`verify_cross_references.py`); no disconnected program blocks in VCI.
11. Template issues → `kit/project-factory/docs/tia_template_upgrade_v20.md`（平台）+ 项目 `02_design/process/tia_template_feedback.md`（未吸收残余）。
12. Construct HW：读 `construct_hw_playbook.yaml`；写 `construct_hw_create_log.yaml`（见 `construct_spec.yaml`）。

## MCP Tools (SuperPLC)

| Category | Tools |
|----------|--------|
| Status | `superplc_status` |
| Connect | `superplc_scan_processes`, `superplc_connect` |
| Inspect | `superplc_project_tree`, `superplc_read_block`, `superplc_read_tag_table`, **`superplc_get_cross_references`** |
| VCI | `superplc_vci_status`, `superplc_ensure_vci_workspace`, `superplc_vci_update_workspace`, `superplc_vci_pull`, `superplc_vci_push`, **`superplc_vci_connect_blocks`** |
| Build | `superplc_compile`, **`superplc_plc_build_and_import`** (dry_run 默认) |
| Diagnostics | **`superplc_validate_automation_context`**, **`superplc_validate_classic_hmi_offline`** |

**Openness 参考**：`kit/project-factory/references/openness-v20-snippets.md`  
**Construct spec**：`kit/project-factory/specs/construct_spec.yaml` → `construct_spec_to_json.py`  
**HW catalog**：`hw_catalog.py` + `specs/hw_catalog_defaults.yaml`（`construct_step2 --probe-catalog`）

**VCI roots** must match the target PLC binding. Resolve the project-side absolute path once.

## VCI Bootstrap (Construct)

Rule: **`tia-vci-workspace-bootstrap.mdc`**. Canonical: **new workspace → TIA UI full PLC map → pull**. Wrong: copy template exports; `update_workspace` on inherited workspace; pull with `mapping_count==0`; dual workspaces at acceptance.

## Do Not

- Embed station numbers, logistics, or device models in rules/skills.
- Batch-generate `PLC/**/*.scl` via Python unless user explicitly requests **one-off** run; never routine `_gen_*_once.py` in Construct.
- Push without `verify_vci_ready.py` pass.
- Copy template VCI `PLC/` into project `.workspace` instead of `vci_pull`.
- Use `superplc_vci_update_workspace` on inherited template workspace for clone bootstrap.
- Call `vci_pull` before TIA UI full PLC mapping (`mapping_count == 0`).
- Leave inherited + new workspaces coexisting and mark bootstrap done.
- Change IO table addresses to match wrong HW—fix HW instead.
- **Openness import program blocks without VCI Connect** — use `superplc_vci_connect_blocks` (`tia-vci-twin-path-gate.mdc`).
- **LV3 step prompts inside Seq** — use HMI + `StepNo` (`tia-plc-hmi-boundaries.mdc`).
- Push new `.scl` files that are still **disconnected** in VCI workspace view.

## Related Skills / Rules

- Daily ops: `kit/tia-ops/skills/tia-portal-ops`, `tia-plc-offline-editor`
- Offline edit: `kit/tia-ops/skills/tia-plc-offline-editor`
- Encoding push gate: `kit/tia-ops/rules/tia-vci-push-gate.mdc`, `tia-scl-editing.mdc`
- VCI bootstrap: `kit/project-factory/rules/tia-vci-workspace-bootstrap.mdc`
- VCI daily: `kit/tia-ops/rules/tia-vci-twin-path-gate.mdc`
- PLC / HMI: `kit/tia-ops/rules/tia-plc-hmi-boundaries.mdc`
- Phase gates: `kit/project-factory/rules/plc-generic-workflow.mdc`
- Retrospective (example): project `02_design/process/workflow_retrospective_*.md`
- Inputs: `kit/project-factory/rules/intake-sources-contract.mdc`
