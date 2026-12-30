# NEXUS-143R1 design

Minimal immutable probe-world fix for NEXUS-143.

## Cause

Native inventory planning (`NEXUS-086/quant086.py`, `plan_for`) enforces a
hard limit of 4 distinct inventory groups per world (`len(groups) > 4` raises
Unresolved). NEXUS-143 quill observation worlds and the quill query world had
6 groups (boxes, cups, apples, pears, bags, pens). Native execution therefore
failed for every quill candidate, making all quill stages `inconsistent` and
the retained query fail.

## Fix

R1 quill worlds contain 4 groups:
- obs0: boxes=5, cups=5, apples=2, pears=2, observed 5 -> partial
  `{boxes,cups}` (bags/pens absent -> native execution fails -> no match);
- obs1: boxes=2, cups=6, apples=1, pears=1, observed 6 -> `resolved_unique`
  `{cups}`;
- obs2: boxes=1, cups=4, apples=1, pears=1, observed 4 -> confirmed `{cups}`;
- query: boxes=3, cups=7, apples=1, pears=1 -> partial stage-1 `{boxes,cups}`
  diverges (3 vs 7), stage-2/final `{cups}` -> 7.

`zorb` and `blims` worlds unchanged (zorb already 4 groups; blims 1 group).
Protocol, attribution honesty and `promotion = NONE` unchanged; NEXUS-143 run
remains read-only/preserved.
