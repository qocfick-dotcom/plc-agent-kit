# Siemens TIA Portal SCL Editing

Use these rules for `.scl`, text-based PLC source, declarations, block calls, and sequence logic written in SCL/AWL/STL-like form.

## Syntax Guardrails

- Preserve TIA Portal compatible syntax: `IF ... THEN ... END_IF;`, `CASE ... OF ... END_CASE;`, `FOR ... DO ... END_FOR;`, `:=` assignments, semicolons, and the existing block-call style.
- Do not introduce generic IEC 61131-3 constructs unless they are supported by TIA Portal and match the project style.
- Do not change block names, interface sections, variable names, DB references, tag names, UDT names, FB/FC parameter names, or sequence step numbers unless requested or required by the requested refactor.
- Preserve comments, regions, existing naming conventions, declaration order, and encoding. Avoid broad rewrites that could corrupt Chinese text.
- When adding variables, match the existing declaration section, type style, retain/accessibility pattern, and initialization style.
- When adding or reorganizing comments in PLC source files, use Chinese comments if the surrounding source uses Chinese comments.

## Behavior Cautions

- Do not simplify safety checks, interlocks, motion conditions, alarm conditions, scanner/marking station logic, or recovery paths without explicit confirmation.
- Search related exported files before changing references to DBs, PLC tags, UDTs, FB/FC interfaces, instance DBs, HMI/status structures, or station indices.
- For sequence logic, first identify the controlling step variable and all writes before judging whether a step is reachable or active.
- Preserve timer, counter, edge block, and helper-bit instances unless the user specifically asks to change their behavior.

## Edit Check

After a text edit, re-read the changed block and check delimiters, declarations, comments/encoding, and symbol references. Recommend compiling the affected block in TIA Portal.
