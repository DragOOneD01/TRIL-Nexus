# NEXUS-095R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training, examination
or any functional Python command. The owner runs the command in `README.md`.

## Fix relative to NEXUS-095

NEXUS-095 arm A/C aborted during replay reverse supervision because some legacy
corpus texts contain tokens (for example a quantity from prior context) that are
neither in the formal operation source nor in the model vocabulary. NEXUS-095R1
uses the existing differentiable teacher-forced reverse objective with the
existing `@unk` fallback for legacy replay only:

- study forward/reverse supervision remains strict;
- legacy replay forward remains strict;
- legacy replay reverse OOV tokens map to `@unk`;
- no runtime phrase table, hardcoded answer or new dependency is introduced.

The same safe replay rule is used for A, B and C so the comparison remains
matched. Model architectures and the sealed examination are unchanged.

## Integrity

Historical 093/094/094R1/094R2/095 sources are pinned in `run.py`; the weight
parent remains the NEXUS-093 owner-run step-2048 checkpoint. Promotion remains
`NONE`; failures are reported honestly.
