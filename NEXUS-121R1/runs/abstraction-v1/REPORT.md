# NEXUS-121R1 — FAIL

Production promotion — none.
Acquisition order with real shared-subexpression abstraction library; native 015G VM only; no neural weights.
Teacher calls — 0; neural training updates — 0.

## Error

```text
Traceback (most recent call last):
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-121R1\run.py", line 362, in main
    arms[arm_name] = run_arm(arm_name, orders[arm_name], args.out, emit)
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-121R1\run.py", line 157, in run_arm
    reloaded_library, reloaded_mem = load_library(arm_folder / 'library.json')
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-121R1\synth121r1.py", line 233, in load_library
    raise ValueError(f'Definition hash mismatch for persisted abstraction: {name}')
ValueError: Definition hash mismatch for persisted abstraction: abs_01

```

## Summary

| Arm | Order | Solved | Holdout | Nodes | Seconds | Reused tasks | Abstractions | Persistence |
|---|---|---:|---:|---:|---:|---:|---:|---|

## Scope note

Abstractions are shared base subexpressions (size >= 2, containing `a`) extracted only after appearing in at least two distinct solved tasks; they are composed as reusable unary procedures, not stored as a lookup table of task answers. Some shared subexpressions can coincide with a task root, and this is exact structural sharing rather than full anti-unification or DreamCoder-scale library learning. This is a bounded synthetic acquisition-order experiment over a small typed grammar and the native 015G formal VM. It does not claim general program synthesis or neural geometric structures. Promotion remains NONE.

