# NEXUS-109R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Fix

NEXUS-109 defined `HELD_OUT` in template order `(relation, intent, structure,
polarity)` while `combo()` compares `(intent, relation, structure, polarity)`,
so the exam check raised `Held-out combination missing from exam`. NEXUS-109R1
defines `HELD_OUT` in combo order and adjusts study filtering accordingly,
reusing NEXUS-109 model/training code with checkpoint version `NEXUS-109R1`.

Promotion remains `NONE`.
