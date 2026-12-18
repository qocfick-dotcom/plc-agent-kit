# TIA XML, DB, UDT, Tags, and PublicAPI

Use these rules for TIA Portal exported XML, DB blocks, UDTs, tag tables, interface data, and PublicAPI XSD-backed files.

## General XML Rules

- Preserve XML structure, namespaces, IDs, GUID-like values, UIds, attributes, composition names, version metadata, engineering metadata, comments, multilingual text, and schema-sensitive ordering.
- Do not regenerate XML or PLC block files wholesale unless explicitly requested and schema compatibility can be maintained.
- Never assume line wrapping, attribute order, or explicit comment/blank-line nodes are irrelevant for TIA synchronization.
- Do not invent XML elements or attributes. Use local `PublicAPI` XSD definitions when structure matters.
- Elements or attributes marked informative/system-defined are often editor/export metadata. Preserve them unless the request specifically targets those properties.

## PublicAPI XSD Workflow

1. Identify the artifact family and TIA version from project/export metadata when possible.
2. Open the relevant local XSD under `PublicAPI/<version>/Schemas`.
3. Map the XML node to the matching complex type.
4. Check `xs:sequence`, `xs:choice`, required attributes, optional/default attributes, allowed enumerations, and occurrence limits.
5. Preserve existing `UId`, `Informative`, `SystemDefined`, layout/view, offset, HMI, retain, accessibility, multilingual, and attribute-list metadata unless the request explicitly changes them.

Common V20 schema files:

- `SW.Common_v3.xsd`: shared attributes, comments, text, tokens, multilingual text, GUID pattern, section names, and view information.
- `SW.InterfaceSections_v5.xsd`: block interfaces, DBs, UDT members, sections, remanence, accessibility, start values, comments, subelements.
- `SW.PlcBlocks.Access_v5.xsd`: symbolic/absolute access, constants, calls, instructions, parameters, scopes, data types, addresses.
- `SW.PlcBlocks.SCL_v4.xsd`: tokenized SCL structured text in XML.
- `SW.PlcBlocks.LADFBD_v5.xsd`: LAD/FBD networks, parts, calls, pins, wires, branches, and connections.
- `SW.PlcBlocks.CompileUnitCommon_v5.xsd`: shared compile-unit structures such as label declarations.
- `SW.PlcBlocks.STL_v5.xsd` and `SW.PlcBlocks.Graph_v6.xsd`: STL and GRAPH compile-unit structures.
- `SW.Interface.Snapshot.xsd`, `SW.PlcBlocks.TypeSupervisions_v3.xsd`, and `SW.PlcBlocks.InstanceSupervisions_v3.xsd`: treat as schema-sensitive or system-managed unless requested.

## DB, UDT, Tag, and Interface Data

- Treat member order, data types, initial values, retain/non-retain behavior, accessibility, comments, HMI attributes, optimized/non-optimized layout, absolute addresses, offsets, and external device mappings as behaviorally significant.
- Preserve member attributes such as `Remanence`, `Accessibility`, `At`, `SetPoint`, `UserVisible`, `UserReadOnly`, `HmiAccessible`, `HmiVisible`, `Offset`, `PaddedSize`, assignment metadata, and read-only flags unless directly requested.
- Preserve `StartValue` and `Subelement` paths. Do not rewrite nested/array paths unless changing the same data shape deliberately.
- Search all references before renaming PLC tags, DB members, UDT fields, FB/FC parameters, or block names.

## Access and Call Data

- Preserve `Scope`, `BlockType`, `Section`, `Type`, component chains, array/slice/reference modifiers, parameter names, token order, and literal-format metadata.
- Do not flatten symbolic access chains or absolute addresses unless the surrounding schema and project pattern prove the result remains valid.
- In SCL XML, treat `Access`, `Token`, `Parameter`, `Text`, and comment nodes as structured source representation, not plain text.
