# LAD/FBD XML Graph Analysis

Use these rules when analyzing or modifying TIA Portal LAD/FBD exported XML.

## Core Model

- `FlgNet` contains optional `Labels`, required `Parts`, and optional `Wires`. Preserve this order.
- `Parts` is the node inventory; it does not define execution order by itself.
- `Wires` defines actual logic connectivity.
- `Access` nodes represent variables, constants, symbols, data types, or addresses.
- `Part` nodes represent contacts, coils, boxes, timers, compares, MOVE instructions, and similar logic elements.
- `Call` nodes represent block calls.
- `IdentCon UId="x"` connects a wire to an `Access` node.
- `NameCon UId="x" Name="pin"` connects a wire to a named pin of a `Part` or `Call`.
- All endpoints inside one `Wire` share the same logic node; multiple endpoints can mean fan-out or parallel branches.
- `OpenCon` is an open pin and must not be treated as downstream logic.

## Required Analysis Workflow

1. Identify each `SW.Blocks.CompileUnit` and read its title/comment as documentation only.
2. For each `FlgNet`, build `UId -> Access`, `UId -> Part`, and `UId -> Call` maps.
3. Decode each `Access` into a readable symbol, constant, data type, or address.
4. Decode each `Part` by `Name`, `UId`, template values, negation, disabled ENO flags, and instance data.
5. Parse `Wires` into endpoint groups.
6. Reconstruct logic by tracing named pins and known instruction semantics.
7. For every output or action, identify enabling path, source values, target variables, and branch dependencies.

Do not infer LAD/FBD behavior from XML text order, nearby constants, network titles, or comments.

## Common Pin Semantics

- `Eq`: `pre` enable, `in1`/`in2` comparison inputs, `out` result.
- `Contact`: `in` left logic input, `operand` condition, `out` right logic output; `Negated Name="operand"` means inverted contact.
- `TON`: `IN` timer input, `PT` preset time, `Q` done output, `ET` elapsed time.
- `TP`: `IN` pulse input, `PT` pulse time, `Q` pulse output, `ET` elapsed time.
- `Move`: `en` execution enable, `in` source value, `out1` destination. `DisabledENO="true"` does not disable the MOVE action.
- `PBox`: `in` logic input, `bit` edge memory bit, `out` pulse output. Reusing the same edge memory bit across steps can suppress later pulses.
- `SCoil`: `in` set condition, `operand` set target.
- `RCoil`: `in` reset condition, `operand` reset target.
- `Coil`: `in` coil condition, `operand` assigned target.

## Sequence Logic in LAD/FBD

For initialization, automatic, manual, or station sequences, reconstruct writes to step variables first:

- `Move.out1` connected to a sequence variable.
- `Move.in` connected to the next-step value.
- `Move.en` connected to the transition condition.
- `SCoil`, `RCoil`, or `Coil` connected to boolean step or action flags.

Report transitions in concise form:

```text
Step N + condition(s) -> SequenceVariable := TargetStep
```

Example:

```text
Eq(current step, 0) + Initializing + TON.Q -> Move.en
Move.in = 1000
Move.out1 = #InitializingSequence
```

means:

```text
Step 0 + Initializing + TON done -> #InitializingSequence := 1000
```

## Editing Constraints

- Preserve `UId` values, pin names, `Parts`/`Wires` relationships, network boundaries, comments, titles, XML namespaces, and element order.
- Do not convert LAD/FBD XML to SCL unless explicitly requested.
- Before editing connectivity, inspect `SW.PlcBlocks.LADFBD_*.xsd`, `SW.PlcBlocks.Access_*.xsd`, and existing nearby network patterns.
