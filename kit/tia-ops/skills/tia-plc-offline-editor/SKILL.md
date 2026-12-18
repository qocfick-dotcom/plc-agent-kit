---
name: tia-plc-offline-editor
description: Use for Siemens TIA Portal PLC projects exported to local files and edited offline. Applies when analyzing or modifying SCL, LAD, FBD, AWL/STL, DB blocks, UDTs, PLC tags, TIA XML artifacts, or PublicAPI XSD schema-driven files intended to be imported or synchronized back into TIA Portal.
---

# Siemens TIA Portal PLC Offline Editing Skill

## Purpose

Help analyze and modify Siemens TIA Portal PLC code exported to local files while preserving compatibility with TIA Portal import/synchronization and PLC runtime behavior.

按需查阅随技能分发的 `references/`，涵盖 SCL、TIA XML 与 PublicAPI、LAD/FBD、步序排查。

## When to use

Use this skill for tasks involving:

- SCL source files
- LAD/FBD XML exports
- AWL/STL files
- DB blocks
- UDT/type definitions
- PLC tag tables
- TIA Portal engineering XML
- PublicAPI XSD-backed artifacts
- Sequence/state-machine analysis

## Agent Mandatory Gate（所有 PLC 项目 — 改 SCL 前必读）

与 `tia-vci-push-gate.mdc`、`tia-scl-editing.mdc` 一致；**冲突时以闸门 rule 为准**。

### SCL 硬规则（通用）

1. 凡改 `.scl`，保存后磁盘 **整文件 GB18030**（无 BOM、无 U+FFFD、无锟斤拷）。
2. **禁止** Cursor 改完就 `vci_push`；须 `<platform>/tools/verify_vci_ready.py --project-root .` 退出码 0。
3. **禁止**对已含 ``（U+FFFD）的文件直接 `encode('gb18030')` — 先手改重写中文再转码。
4. **`vci_pull` 之后**：待编辑 `.scl` 先查编码再改；pull 常为 UTF-8 BOM，push 前转 GB18030。
5. **`REGION` 名**：字母或中文开头；**禁止** `01_xxx` 数字开头。

### 编码死循环（须避免）

```
Cursor Write(UTF-8) → 未转 GB18030 → push → 博图乱码
       ↑                                    ↓
vci_pull 混合编码 ← 在博图保存 ← 用损坏文件 encode('gb18030')
```

**验收不以 Cursor 显示为准**；以 `verify_vci_ready.py` + 博图抽样为准。

### VCI 工作区引导（Construct — 克隆新项目）

与 **`tia-vci-workspace-bootstrap.mdc`** 一致；离线编辑 **始于首次 `vci_pull` 之后**。

| 步骤 | 动作 |
|------|------|
| 克隆后 | **删除**继承工作区（博图 UI，名称 ≠ `vci.yaml`）；工程内最终 **仅一个** 本项目工作区 |
| 磁盘 | `.workspace` **无**从模板拷贝的 `PLC/` |
| 新建 | `ensure_vci_workspace`（`vci.yaml` 名称）→ RootPath = `<项目>/.workspace` |
| 映射 | **博图 UI** 映射整个 PLC 软件（程序块+数据类型+变量）；MCP 不能替代 |
| 首次填充 | `mapping_count > 0` 后 **`vci_pull`**；本地路径须为 `PLC/程序块`、`PLC 数据类型`、`PLC 变量` |

**禁止**：拷贝模板导出 + 改路径；对继承工作区 `update_workspace` 作 bootstrap；`mapping_count==0` 时 pull；双工作区并存即验收完成。

---

## Core Principles

1. Treat all PLC artifacts as TIA Portal engineering files.
2. Preserve importability back into TIA Portal.
3. Preserve PLC behavior unless the user explicitly requests a behavior change.
4. Aggressive editing mode is enabled: larger refactors are allowed when explicitly requested, but TIA compatibility and PLC behavior remain mandatory.
5. Avoid accidental broad formatting, regenerated XML, or structural rewrites.
6. Search related declarations and references before changing PLC symbols.
7. Use local `PublicAPI` XSD files when schema or XML structure matters.
8. Preserve Chinese comments/text and avoid whole-file rewrites that may corrupt encoding.
9. Follow the **Text Encoding (Chinese + VCI)** section below — Cursor 显示正常 ≠ 博图 VCI push 后中文正常。
10. **Direct PLC edits only** — see **No Script-Generated PLC Programs**; do not create Python/shell batch generators for multi-station or bulk SCL/XML unless the user explicitly requests a script.

## No Script-Generated PLC Programs — Mandatory

### Default rule

**All PLC program changes go directly into `PLC/`** as TIA artifacts (`.scl`, `.xml`, tag tables, etc.). Use editor tools (`StrReplace`, targeted `Write`, copy-from-reference block) on existing exports — **not** intermediate Python/shell scripts that generate or overwrite program files.

### Forbidden unless user explicitly asks for a script

- Creating or running `05_build/*.py`, `refactor_*.py`, `patch_*.py`, `fix_*.py`, or similar to **mass-generate** Seq / InitSeq / Alarm / scheduler / IO mapping blocks.
- `Path.write_text` / `open(..., 'w')` loops over dozens of `.scl` or `.xml` under `PLC/` to produce multi-station shells.
- “Scaffold N stations” implemented as codegen instead of copying one reference station in `PLC/` and editing names, indices, and dispatchers by hand.
- Leaving one-off generator scripts in the repo after use without user request (delete or do not create).

### Required approach for multi-station work

1. Read **one** existing reference block in `PLC/` (e.g. `OPxx_Seq`, `OPxx_InitSeq`, `OPxxAlarm`) and `project/stations.yaml` if present.
2. **Copy folder/block pattern** → create sibling paths under `PLC/程序块/...` with direct file edits; preserve TIA metadata style from neighbors.
3. Update **dispatchers** (`AutoMain`, `InitMain`, `AlarmMain`, `Main`, `SysMode`, etc.) by editing those `.scl` files directly.
4. Update **DB/UDT XML** with schema-safe, member-order-aware edits — append-only for VCI when required; never script-reorder `MachineParam` / `DataFlow` members.
5. Apply **Text Encoding** per file type before `vci_push`; do not rely on a script’s default UTF-8.

### Why (project history)

Batch Python generators previously caused: **Chinese mojibake** (UTF-8 `.scl` without GBK push prep), **VCI sync failures** (destructive UDT/DB member reorder), and **loss of TIA IDs/comments**. User expectation: **modify the PLC program in place**, not via codegen.

### When a script is acceptable

Only if the user **explicitly** requests automation (e.g. “写个脚本批量…”). Even then:

- Prefer minimal scope; document encoding and VCI layout risks.
- Default recommendation remains direct `PLC/` edits for TIA-importable artifacts.
- Do not use scripts for one-off template expansion unless user insists.

## Text Encoding (Chinese + VCI) — Mandatory

### Root cause (Chinese Windows)

TIA Portal VCI **`vci_push`（WorkspaceToProject）** 从磁盘读 `.scl` 时，在中文 Windows 上通常按 **系统 ANSI 代码页（GBK/GB18030）** 解释字节，**不是** UTF-8。若本地 `.scl` 为 UTF-8（即使有 BOM），博图会把 UTF-8 字节当 GBK 解析，注释与字符串字面量出现乱码（如 工位→宸ヤ綅、伺服→浼烘湇）。XML（DB/UDT）走另一套导入路径，故 `MachineParam.xml` 等可正常而 `.scl` 乱码。

**Openness 单块写入**（`superplc_write_scl_block`）经 API 传 Unicode，与磁盘编码无关；**VCI 批量 push 仍须遵守下列磁盘编码规则。**

### Encoding by artifact type

| 制品 | `vci_push` 前磁盘编码 | `vci_pull` 后常见编码 | 行尾 |
|------|----------------------|----------------------|------|
| `.scl` | **GB18030/GBK**，**无** UTF-8 BOM | 多为 UTF-8 + BOM（`EF BB BF`） | CRLF（`\r\n`） |
| `.xml`（DB/UDT/标签表等） | **UTF-8**，声明 `encoding="utf-8"` | UTF-8 | 与 TIA 导出一致（通常 CRLF） |
| `.awl` / `.stl` | 与同级 `.scl` 同规则；pull 后先读文件头判断 | 视导出而定 | CRLF |

### Required workflow

1. **`vci_pull` 之后**：`.scl` 常为 UTF-8 BOM，可在 Cursor 中直接编辑。
2. **`vci_push` 之前**：将本次变更的 `.scl` 转为 **GB18030/GBK（无 UTF-8 BOM）**；若文件已是 GBK 则勿再转 UTF-8。
3. **禁止**用 Cursor 里的显示判断文件是否正确：GBK 文件在 UTF-8 视图下可能乱显，UTF-8 文件在博图 push 后可能乱码。
4. **`vci_push` 之后**：在博图中打开抽样块（如 `OPxx_Seq`、`Inovance Servo`、`Main`）确认中文注释与字符串字面量。
5. 在 `project/vci.yaml` 中可注明当前项目的 SCL 编码约定，便于跨会话一致。

### Forbidden (causes recurrence)

- `Path.write_text(..., encoding="utf-8")` 或等效无 BOM UTF-8 **批量覆盖**待 push 的 `.scl`。
- 脚本生成 SCL 时默认 UTF-8 且不经 push 前编码检查。
- **用 Python/Shell 批量生成或覆盖 `PLC/` 下工位程序**（见 **No Script-Generated PLC Programs**）。
- 认为「补 UTF-8 BOM 即可」——在中文 Windows VCI push 路径上 **不足**。
- 全文件格式化/重写 ID 时顺带改变字节编码。
- **对已含 U+FFFD 或锟斤拷的 `.scl` 直接 `write_bytes(encode('gb18030'))`** — 只会固化损坏；须先恢复/重写中文。
- **`REGION 01_Command` 等数字开头区域名** — TIA SCL 语法错误。

### Verification before push

- 运行：`<platform>/tools/verify_vci_ready.py --project-root .`（所有 PLC 项目强制）。
- 抽样 `.scl`：首字节 **不是** `EF BB BF`；`gb18030` 解码无 U+FFFD、无「锟」；含中文注释行应得到正确汉字。
- 抽样 `.xml`：首行含 `encoding="utf-8"`；`MultiLanguageText` 中文可读。
- 可选：对比乱码特征——UTF-8 被当 GBK 读时，博图出现「宸ヤ綅」「浼烘湇」「锟斤拷」类字符。

### When adding Chinese in new blocks

- 注释与 `"...中文..."` 字符串字面量均受同一编码规则约束。
- 新建空壳 Seq/Init/Alarm 等：在 `PLC/` **直接复制参考块并手改**；生成后 **按 push 编码写入**，不要假设与 pull 导出编码相同。

### Hardware identifiers and DB numbers

Read hardware identifiers from verified engineering data. Preserve exact encoding and symbol names. Check assigned GlobalDB numbers across the complete target PLC before adding or renumbering blocks. See `tia-hw-identifiers-and-db-numbers.mdc` for the checks.

## Workflow

Before editing:

1. Identify artifact type:
   - SCL source
   - LAD/FBD export
   - AWL/STL file
   - DB block
   - UDT/type
   - PLC tag table
   - XML/engineering metadata
   - PublicAPI schema
2. Read the target file and nearby context.
3. Search for referenced DBs, tags, UDTs, FBs, FCs, OBs, parameters, instance DBs, and HMI/status structures when relevant.
4. If XML or schema-driven structure is involved, inspect matching `PublicAPI` XSD files.
5. Plan an edit that satisfies the user request while preserving TIA syntax, structure, importability, and PLC behavior.

During editing:

- Preserve names unless explicitly requested or required by the requested refactor.
- Preserve comments, Chinese text, regions, sequence steps, network boundaries, and metadata unless cleanup is explicitly requested.
- Preserve XML namespaces, IDs, UIds, attributes, and element order unless making a schema-safe transformation.
- Avoid unsupported generic IEC 61131-3 constructs.
- Do not convert between PLC languages unless explicitly requested.
- Do not auto-format entire files unless explicitly requested.
- Do not simplify interlocks, safety checks, alarms, motion conditions, or recovery logic without confirmation.
- Match existing declaration style, call style, and Chinese comment conventions.

After editing:

1. Re-read the changed area.
2. Check for obvious syntax, delimiter, declaration, XML-structure, schema-order, or encoding issues (see **Text Encoding**).
3. If `.scl` changed: state whether files are GBK-ready for `vci_push` or still UTF-8 from pull.
4. Summarize exactly what changed and whether PLC behavior changed.
5. Recommend `vci_push` (with encoding check) and compile in TIA Portal for affected blocks.

## Siemens SCL Cautions

- Maintain TIA SCL syntax:
  - `IF ... THEN ... END_IF;`
  - `CASE ... OF ... END_CASE;`
  - `FOR ... DO ... END_FOR;`
  - assignments with `:=`
  - block calls using existing project style
- Do not introduce unsupported generic Structured Text constructs.
- Do not change step numbers in sequence logic without explicit instruction.
- Do not simplify interlocks, safety checks, motion conditions, alarms, reset, or recovery paths without confirmation.
- When adding declarations, match the existing declaration style and section.
- Use Chinese comments when adding PLC source comments in this project.
- Preserve file encoding per **Text Encoding (Chinese + VCI)**; avoid broad rewrites that may corrupt Chinese text.
- Before recommending `vci_push`, confirm `.scl` are GB18030/GBK (Chinese Windows) unless using per-block Openness write.
- Search related symbols before changing DB/tag/UDT/FB/FC references.

## DB, UDT, and Tag Cautions

- Treat member order as significant.
- Preserve data types, initial/start values, retain settings, comments, accessibility, HMI visibility, and addressing.
- Avoid renaming fields without updating all references.
- Be careful with optimized DBs, non-optimized DBs, absolute addresses, offsets, HMI/SCADA bindings, and external device mappings.
- Treat optimized/non-optimized layout, `At` addresses, HMI/SCADA bindings, and external device mappings as behaviorally significant.

## XML and PublicAPI Cautions

- Use `PublicAPI` XSD as the source of truth.
- Do not invent schema elements or attributes.
- Preserve schema-sensitive ordering.
- Preserve engineering metadata unless explicitly instructed.
- Preserve `UId`, `Informative`, `SystemDefined`, multilingual text, comments, tokens, layout/view, offset, HMI, retain, accessibility, and parameter metadata unless directly targeted.
- Respect `xs:sequence`, `xs:choice`, required attributes, and enumerations.

## TIA Portal V20 XSD Quick Reference for Safe PLC XML Editing

Use this section as the first-pass interpretation guide for Siemens TIA Portal V20 schema files under `PublicAPI/V20/Schemas`. It summarizes the safe-editing implications of the V20 XSD files most relevant to PLC Block XML, DB/UDT/tag/interface structures, and block compile units. If a change is schema-sensitive, still open the exact XSD file and validate the local element order and attributes before editing.

### Relevant V20 schema files

- `SW.Common_v3.xsd`: shared XML primitives such as attributes, comments, text, tokens, multilingual text, whitespace markers, GUID pattern, section names, and view information.
- `SW.InterfaceSections_v5.xsd`: interface/data declaration structure used by blocks, DBs, UDTs, members, sections, remanence, accessibility, start values, and subelements.
- `SW.PlcBlocks.Access_v5.xsd`: symbolic/absolute access, constants, call info, instructions, parameters, scopes, data types, addresses, block types, and SCL/STL access expressions.
- `SW.PlcBlocks.SCL_v4.xsd`: SCL compile-unit structured text representation.
- `SW.PlcBlocks.LADFBD_v5.xsd`: LAD/FBD network representation: parts, wires, calls, pins, labels, power rails, branches, and connections.
- `SW.PlcBlocks.CompileUnitCommon_v5.xsd`: shared compile-unit declarations such as label declarations.
- `SW.PlcBlocks.STL_v5.xsd` and `SW.PlcBlocks.Graph_v6.xsd`: STL and GRAPH-specific compile-unit representations.
- `SW.Interface.Snapshot.xsd`: interface snapshot structure; treat as schema-sensitive metadata.
- `SW.PlcBlocks.TypeSupervisions_v3.xsd` and `SW.PlcBlocks.InstanceSupervisions_v3.xsd`: type/instance supervision data; treat as system-managed unless the user explicitly asks.

### General XSD reading rules

- `xs:sequence` means element order is significant. Do not reorder children just for readability.
- `xs:choice` means only one of the listed alternatives is valid at that position unless `maxOccurs` permits repetition.
- `minOccurs="0"` means optional. Do not add optional elements unless they are required for the requested change.
- `maxOccurs="unbounded"` means multiple entries are allowed, but their order still follows the containing sequence/choice.
- `use="required"` attributes must be preserved or supplied when creating a new element.
- Default attributes in the XSD may be omitted in XML; do not add them unnecessarily.
- Elements or attributes marked `Informative` are often exported for read-only/display/import-ignored information. Avoid depending on them for behavior changes.
- `UId` attributes identify XML graph objects, tokens, parts, wires, accesses, comments, and layout entities. Preserve existing `UId` values. When creating new XML objects, avoid inventing IDs unless the surrounding file clearly shows the generation pattern and uniqueness can be ensured.

### `SW.Common_v3.xsd` implications

- `AttributeList` may contain `BooleanAttribute`, `IntegerAttribute`, `RealAttribute`, `StringAttribute`, and `DateAttribute` in repeated choice form.
- Attribute elements generally require a `Name` attribute and may have `Informative`, `SystemDefined`, and optional `UId` attributes.
- `Comment`, `LineComment`, `Blank`, and `NewLine` are explicit XML nodes, not disposable formatting. Preserve them unless comment/format cleanup is requested.
- `MultiLanguageText` requires a `Lang` value matching a language tag pattern. Do not collapse multilingual comments into a single language.
- `Token` carries source syntax text through its required `Text` attribute; tokens and `Text` nodes can be interleaved with accesses/comments in SCL-like XML.
- Valid section names include `None`, `Input`, `Return`, `Output`, `InOut`, `Static`, `Temp`, `Constant`, and `Base`. Use these exact names when editing interface references.

### `SW.InterfaceSections_v5.xsd` implications for DB/UDT/tag/interface data

- The hierarchy is normally `Sections` -> one or more `Section` -> zero or more `Member`.
- `Sections` may contain an optional `AttributeList` before `Section` elements and may have `Datatype` and optional `Version` attributes.
- `Section` requires `Name` and may contain nested `Sections` first, then `Member` entries. Preserve this order.
- `Member` requires `Name` and `Datatype`; optional attributes include `Version`, `Remanence`, `Accessibility`, and `Informative`.
- Valid `Remanence` values are `SetInIDB`, `NonRetain`, and `Retain`. Default is `NonRetain`; do not change retain behavior accidentally.
- Valid `Accessibility` values are `Public`, `Internal`, `Protected`, and `Private`. Default is `Public`; preserve access level unless requested.
- `Member` children must keep `AttributeList` first if present, followed by repeated allowed entries: nested `Member`, `Sections`, `StartValue`, `Comment`, `AssignedProDiagFB`, and `Subelement`.
- `StartValue` is text content with optional `ConstantName`, `IsBulkValue`, and `Informative`. Preserve initial values and bulk-value semantics.
- `Subelement` uses an index `Path` pattern for nested/array start values or comments. Do not rewrite paths unless changing the same data shape deliberately.
- Member attributes such as `CodeReadOnly`, `At`, `SetPoint`, `UserVisible`, `UserReadOnly`, `UserDeletable`, `HmiAccessible`, `HmiVisible`, `Offset`, `PaddedSize`, `HiddenAssignment`, `PredefinedAssignment`, and `ReadOnlyAssignment` can affect editor behavior, layout, HMI visibility, call defaults, memory offsets, or access restrictions. Preserve them unless the requested task specifically targets these properties.

### `SW.PlcBlocks.Access_v5.xsd` implications for symbolic access and calls

- An `Access` contains an optional informative `IntegerAttribute`, then exactly one main choice such as `Label`, `Constant`, `CallInfo`, `Instruction`, `Indirect`, `Statusword`, `PredefinedVariable`, `Expression`, `Symbol`, `Address`, `DataType`, or `Reference`, followed by optional comments.
- `Access` requires `Scope`. Valid scopes include `Undef`, `GlobalConstant`, `LocalConstant`, `GlobalVariable`, `LocalVariable`, `Instruction`, `Label`, `TypedConstant`, `AddressConstant`, `LiteralConstant`, `AlarmConstant`, `Address`, `Statusword`, `Expression`, `Unnamed`, `Call`, `CallWithType`, `UserType`, `SystemType`, `Reference`, `PredefinedVariable`, and `NamedValueConstant`.
- `Address` requires `Area`; areas include `None`, `PeripheryInput`, `PeripheryOutput`, `Input`, `Output`, `Memory`, `FB`, `FC`, `DB`, `DI`, `Timer`, `Counter`, and `Local`. Preserve `BlockNumber`, `BitOffset`, `Type`, `Informative`, and `UId` semantics for absolute addressing.
- `BlockType` values include `DB`, `FB`, `FC`, `OB`, `UDT`, `FBT`, and `FCT`.
- `CallInfo` is not for LAD/FBD. It requires `BlockType`, may have `Name` and `UId`, and may contain informative block number/date attributes, `Instance`, nameless parameters, tokens/comments, and named `Parameter` entries.
- `Parameter` requires `Name` and may have `Section`, `Type`, `TemplateReference`, `Informative`, and `UId`. Its child access group holds the assigned expression/value. Preserve parameter section/type information during call edits.
- `Instance` requires `Scope` and is built from `Component`, `AbsoluteOffset`, DOT `Token`, or `Address`. Do not flatten symbolic component chains unless certain the generated XML remains valid.
- `Component` requires `Name` and may describe array/reference/slice modifiers. Preserve `AccessModifier`, `SimpleAccessModifier`, and `SliceAccessModifier` around arrays, slices, and references.
- `Constant` may separate `ConstantType`, `ConstantValue`, format string attributes, and boolean attributes. Preserve format metadata when modifying literal values.
- `Expression` is a sequence of `Access` and `Token` elements with comments. Preserve operator tokens and operand order.
- `PredefinedVariable` currently enumerates `ENO`; preserve ENO handling in block-call or instruction edits.

### `SW.PlcBlocks.SCL_v4.xsd` implications

- `StructuredText` is represented as a repeated sequence of `Access`, `Token`, `Parameter`, `Text`, and comments.
- SCL source in XML is tokenized/structured. Do not treat it as plain text if editing an XML export of SCL; keep token order, access nodes, parameters, text, and comments aligned.
- `StructuredText` has optional `UId`. Preserve it if present.

### `SW.PlcBlocks.LADFBD_v5.xsd` implications

- A LAD/FBD `FlgNet` sequence is `Labels` optional, then required `Parts`, then optional `Wires`. Preserve this order.
- `Parts` can contain `Access`, `Part`, and `Call` node definitions; `Wires` contains the actual graph connectivity.
- `Wire` endpoints include `Powerrail`, `NameCon` for part/call pins, `IdentCon` for access nodes, `Openbranch`, and `OpenCon`.
- Do not infer LAD/FBD execution from XML textual order alone. Reconstruct logic from `UId` mappings plus `Wires` before judging contacts, timers, coils, MOVE boxes, branches, or step transitions.
- For sequence logic, prioritize writes to step variables such as `InitializingSequence`, `RunningSequence`, `ParallelStepNum`, and station status sequence fields. A `Move.out1` connected to a sequence variable is a step write; its `en` path is the transition condition and its `in` path is the next step value.
- Preserve pin names, UIds, parts/wires relationships, and network boundaries. Do not rewrite LAD/FBD networks as SCL, or regenerate wires/parts, unless explicitly requested and the connectivity can be validated.

### Safe modification strategy using V20 XSD

1. Identify whether the artifact is interface data, SCL XML, LAD/FBD XML, STL/GRAPH XML, or supervision/metadata.
2. Open the specific V20 XSD named by the XML namespace/export context or by the nearest element family.
3. Map the XML node to the relevant `complexType` and check required attributes, child order, `choice` alternatives, and allowed enumerations.
4. Preserve all existing `UId`, `Informative`, `SystemDefined`, comments, multilingual text, `AttributeList`, layout/view, offset, HMI, retain, accessibility, and parameter metadata unless the user requested changes to those exact properties.
5. For DB/UDT/tag/interface edits, change only the relevant `Member`, `Section`, `StartValue`, or `AttributeList` nodes and keep member ordering unless the requested data structure changes.
6. For call/access edits, maintain `Scope`, `BlockType`, `Section`, `Type`, component chain, parameter names, and token order.
7. For LAD/FBD edits, maintain `FlgNet` order, `Parts`/`Wires` relationships, pin names, and connection UIds.
8. After editing, re-read the changed XML and check it against the summarized XSD constraints. Recommend TIA Portal import/synchronization and compile verification.

## LAD/FBD XML Analysis Workflow

Use this workflow when analyzing or modifying TIA Portal LAD/FBD exported XML.

### Core model

- `FlgNet` contains optional `Labels`, required `Parts`, and optional `Wires`.
- `Parts` is the node inventory; it does not define execution order by itself.
- `Wires` defines the actual logic connectivity.
- `Access` nodes represent variables, constants, symbols, data types, or addresses.
- `Part` nodes represent contacts, coils, boxes, timers, compares, MOVE instructions, etc.
- `Call` nodes represent block calls.
- `IdentCon UId="x"` connects a wire to an `Access` node.
- `NameCon UId="x" Name="pin"` connects a wire to a named pin of a `Part` or `Call` node.
- All endpoints inside one `Wire` share the same logic node; multiple endpoints can represent fan-out or parallel branches.
- `OpenCon` is an unconnected/open pin and must not be treated as controlling downstream logic.
- Do not infer LAD/FBD behavior from XML textual order alone.

### Required analysis workflow

1. Identify each `SW.Blocks.CompileUnit` and read its title/comment.
2. For each `FlgNet`, build `UId -> Access`, `UId -> Part`, and `UId -> Call` maps.
3. Decode each `Access` into a readable symbol, constant, data type, or address.
4. Decode each `Part` by `Name`, `UId`, `TemplateValue`, `Negated`, `DisabledENO`, and instance.
5. Parse `Wires` into endpoint groups.
6. Reconstruct logic by tracing named pins and known instruction semantics.
7. For every output or action, identify its enabling path, source values, target variables, and branch dependencies.

### Common part pin semantics

- `Eq`: `pre` enable, `in1`/`in2` comparison inputs, `out` comparison result.
- `Contact`: `in` left logic input, `operand` boolean condition, `out` right logic output; `Negated Name="operand"` means inverted contact.
- `TON`: `IN` timer input, `PT` preset time, `Q` done output, `ET` elapsed time.
- `TP`: `IN` pulse input, `PT` pulse time, `Q` pulse output, `ET` elapsed time.
- `Move`: `en` execution enable, `in` source value, `out1` destination; `DisabledENO="true"` does not disable the MOVE action.
- `PBox`: `in` input logic, `bit` edge memory bit, `out` pulse output. Reusing the same edge memory bit across different steps can suppress later pulses.
- `SCoil`: `in` set condition, `operand` set target.
- `RCoil`: `in` reset condition, `operand` reset target.
- `Coil`: `in` coil condition, `operand` assigned target.

### Editing constraints

- Preserve `UId` values, pin names, `Parts`/`Wires` relationships, network boundaries, comments, titles, and XML namespaces.
- Do not invent unsupported elements or attributes.
- Do not convert LAD/FBD XML to SCL unless explicitly requested.
- Before changing LAD/FBD XML connectivity, verify the relevant XSD structure and the existing network pattern.

## Mandatory PLC Sequence Debugging Workflow

When the user asks to analyze, debug, verify, review, or find problems in a PLC sequence, use this workflow in order. This applies across TIA Portal projects and must be based on actual code connections, not naming assumptions.

1. Identify all candidate control-state variables:
   - `InitializingSequence`, `RunningSequence`, `ManualSequence`, `ParallelStepNum`, `SubStep`, `BranchStep`, or similarly named variables.
   - station/HMI status sequence fields.
   - local/static shadow sequence variables that are later copied to status/HMI fields.
   - boolean step flags if the project uses bit-step sequencing instead of numeric steps.
2. Search all writes to each candidate state variable before judging sequence flow:
   - LAD/FBD `Move.out1` connected to a step variable.
   - SCL/STL/AWL assignments to step variables.
   - `Coil`, `SCoil`, or `RCoil` writes for boolean step flags.
   - synchronization writes between local variables and HMI/status fields.
   - indirect or indexed writes when the project uses arrays for step/state data.
3. Reconstruct a transition map from actual LAD/FBD wiring before analyzing actions:
   - current-step comparator, for example `Eq.in1` and `Eq.in2`.
   - transition-enable path into `Move.en` or equivalent write enable.
   - next-step value connected to `Move.in`.
   - target variable connected from `Move.out1`.
   - network title/comment only as documentation, not as proof of execution.
4. Never infer a transition from compile-unit order, network title order, nearby constants, or common sequence templates. Constants are only step values when their `Wire` path proves they feed a comparator or next-step write.
5. Treat HMI/status step fields and local/static step variables as different signals until a synchronization network proves their relationship. Mark whether each network reads status/HMI state, writes local state, or copies between them.
6. If a step number appears in a title/comment but no confirmed transition writes that value, mark it as unconfirmed or potentially unreachable. Do not insert it into the sequence path by assumption.
7. Report transitions in this form:

```text
Step N + condition(s) -> SequenceVariable := TargetStep
```

8. Perform reachability checks from the confirmed transition map:
   - no incoming transition.
   - no outgoing transition.
   - start-step bypass.
   - completion step reached too early.
   - branches that rejoin incorrectly.
   - dead-end or self-loop steps without documented intent.
9. If step `0` or the first active sequence step jumps directly to a completion/end step such as `1000`, `9999`, `Complete`, or `Done`, report this as the highest-priority finding before all other issues.
10. For networks with multiple writes to the same step variable, prove whether enable paths are mutually exclusive before calling it a bug. If exclusivity depends on physical sensors, report it as a robustness risk unless the XML proves logical interlock.
11. For `Temp` variables used in branching, verify whether they are assigned before use in every scan and every path. Only call it a retention bug if the logic requires cross-scan/cross-step memory or if there is a path where the temp is used without a current assignment.
12. Only after transition reachability is established, analyze station actions and interlocks:
   - cylinder/motor commands.
   - sensor feedback.
   - timers and pulses such as `TON_TIME` and `TP_TIME`.
   - edge blocks such as `R_TRIG` and helper bit arrays such as `P`.
   - alarms, reset, recovery, and completion logic.
13. Report findings by severity:
   - confirmed fatal execution-flow defects first.
   - then confirmed major logic defects.
   - then robustness risks and unverifiable assumptions.
   - then readability, naming, and comment/title issues.
14. Always distinguish:
   - actual executed logic proven from XML/code.
   - intended logic inferred from titles/comments.
   - assumptions requiring project search, TIA Portal compile, or online verification.

## General Sequence Logic Analysis Notes

Use these as general PLC sequence-analysis heuristics across TIA Portal projects. Confirm the exact symbols and conventions in the current project before editing.

- Initialization, automatic, manual, and station-status sequences are often represented by local or global step variables. Search declarations and all reads/writes before changing or judging sequence flow.
- In LAD/FBD XML, sequence transitions are often implemented by a `Move` part whose `out1` writes a step variable; the `en` path is the transition condition and the `in` path is the next step value. Do not infer transition order from XML object order alone.
- Many projects copy an internal/local step value to an HMI or station-status field while the station state bit is active. Treat these status copies as visibility/synchronization logic unless there is evidence that the copied value drives control behavior.
- Step numbers, network titles, and multilingual comments are part of the operator/maintenance documentation. Preserve them unless the user explicitly requests renumbering or title cleanup.
- When analyzing a sequence, build a step map from: current-step comparisons, next-step `Move` writes, timer done bits, cylinder/motor command bits, sensor feedback contacts, alarm/reset networks, and completion networks.
- For parallel or branched sequence logic, inspect all step-related variables, including auxiliary counters and variables with names like `ParallelStepNum`, `SubStep`, `BranchStep`, or station/module-specific step fields.
- Do not assume DB or instance names from block names. Search the project for actual FB calls, instance DBs, HMI structures, UDT members, and station indices before making symbol changes.
- Timer blocks such as `TON_TIME` and `TP_TIME`, edge blocks such as `R_TRIG`, and bit arrays such as `P` are commonly used for transition delays, pulse generation, one-shots, and latch helpers. Preserve their instances and reset behavior unless changing that exact logic is requested.

## Reporting Expectations

When completing a PLC analysis or editing task:

- State the affected files.
- State confirmed executed logic versus inferred intent.
- State whether behavior changed or only structure/readability changed.
- Mention any assumptions about TIA Portal version or schema.
- Recommend import/synchronization and compile verification in TIA Portal for changed PLC artifacts.

Sort findings by severity:

1. Fatal execution-flow defects.
2. Major logic defects.
3. Robustness and recovery risks.
4. Comment/title/readability issues.

The first paragraph of a sequence-analysis answer must state the single most important actual execution problem, not a list of secondary observations.
