# PLC Sequence Debugging

Use this workflow whenever analyzing initialization, automatic, manual, reset, homing, station, module, or similar sequence logic.

## Mandatory First Pass

Before explaining cylinders, motors, sensors, timers, alarms, or comments:

1. Identify candidate control-state variables: `InitializingSequence`, `RunningSequence`, `ManualSequence`, `ParallelStepNum`, `SubStep`, `BranchStep`, station/HMI status sequence fields, local/static shadow sequence variables, and boolean step flags.
2. Find all writes to each candidate variable:
   - SCL/STL/AWL assignments.
   - LAD/FBD `Move.out1` connected to a step variable.
   - `Coil`, `SCoil`, or `RCoil` writes for boolean step flags.
   - synchronization writes between local variables and HMI/status fields.
   - indirect or indexed writes if arrays are used.
3. Determine the actual controlling variable. Treat HMI/status step fields and local/static step variables as different signals until a synchronization network proves the relationship.
4. Reconstruct actual transitions from assignments or LAD/FBD wiring.

## Required Transition Format

Report confirmed transitions like this:

```text
Step N + condition(s) -> SequenceVariable := TargetStep
```

For LAD/FBD transitions, prove:

- current-step comparator, such as `Eq.in1` and `Eq.in2`;
- transition-enable path into `Move.en` or equivalent write enable;
- next-step value connected to `Move.in`;
- target variable connected from `Move.out1`.

Never infer a transition from compile-unit order, network title order, nearby constants, or common sequence templates.

## Required Reachability Review

For each confirmed or titled/commented step, produce a compact table-like review:

```text
Step:
  Incoming:
  Outgoing:
  Actions:
  Reachability:
```

Check:

- start-step bypass;
- sequence `0` or first active step jumping directly to `1000`, `9999`, `Complete`, `Done`, or another end state;
- no incoming transition;
- no outgoing transition;
- completion step reached too early;
- branches that rejoin incorrectly;
- dead-end or self-loop steps without documented intent;
- titled/commented steps with no confirmed incoming transition.

If the start step jumps directly to a completion/end step, report that as the highest-priority finding before other issues. Do not analyze intermediate step actions as active until they have proven incoming transitions.

## Variable and Branch Checks

- For multiple writes to the same step variable, prove whether enable paths are mutually exclusive before calling it a bug. If exclusivity depends on physical sensors rather than logic, report it as a robustness risk.
- For `Temp` variables used in branching, verify assignment before use in every scan and path. Call it a retention bug only if the logic requires cross-scan memory or if a path uses the temp without current assignment.
- For edge blocks and helper bits, check reused memory bits, reset behavior, and step-specific enable conditions.

## Finding Order

Order findings by execution impact:

1. Fatal/blocking: start jumps to completion, expected steps unreachable, no path to action step, wrong sequence variable written, safety/interlock bypassed.
2. Major: unassigned temp variable in branching, step with no exit, stale latch/edge dependency, mutually exclusive commands that can remain set.
3. Medium: broad timeout logic, HMI status mismatch, missing reset or unclear recovery.
4. Minor: inconsistent comments/titles, readability, naming.

Always distinguish actual executed logic proven from code/XML, intended logic inferred from titles/comments, and assumptions requiring project search, TIA Portal compile, or online verification.
