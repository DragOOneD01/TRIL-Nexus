# NEXUS-164AR1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Bug fixed

NEXUS-164A failed at import: `ModuleNotFoundError: No module named
'nexus021r1'`. Root modules live in repository ROOT, which was not in
`sys.path`. R1 copies 164A files into NEXUS-164AR1, adds `str(ROOT)` to
`_order` (after dependency dirs), updates the local `model164a` provenance
assertion and version/folder guard to NEXUS-164AR1, requires fresh output.
Logic unchanged; failed 164A folder preserved.

## Logic

Frozen 162A checkpoint threshold + candidate top-k enumeration; arms A baseline,
B typed_binding, C verify_repair, D full 8-contract HRL loop + memory journal
with HRL Composer graph/paths schedule and frontier tie abstention, E
structured evidence spec reference; metrics include accepted correctness,
active abstentions, transition recovery/regression vs A, HRL stats, planner
calls; historical lineage/core/access/retention gates; no training/weights
updates/SVAMP-GSM8K training/official test/LLM/Colab; `promotion = NONE`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-164AR1\run.py --device cuda --license-ack --out .\NEXUS-164AR1\runs\cognitive-integration-v1
```
