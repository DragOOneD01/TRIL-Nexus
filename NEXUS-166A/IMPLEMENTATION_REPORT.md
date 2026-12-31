# NEXUS-166A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Owner/ChatGPT direction: instead of improving another external parser
(164B/165A), investigate Native Cognitive Language Grounding inside TRIL. This
version is Phase-0 read-only interface audit + experimental design before any
HRL modification; 164B/165A remain comparative baselines (164B finished with
schema valid ~90%, exact evidence ~60–66%, end-to-end dev 60.5% / sealed 51.3%
/ SVAMP 10.7%, so no barrier break; 164A HRL arms A–D identical).

## Files

- `audit166a.py`: static AST/hash inventory of 136R3/136R4 ConceptMemory/
  HRLAdapter/Factor136, 136 trainer/corpus, 144B/145B/146 loops, binding139/140,
  induce143, Frontier/relational selectors, nexus021r1 8 contracts,
  quant086, 151/157A/162A interfaces; verifies anchor checkpoints (136R4
  direct-frozen, 162A, 164B) and prior summaries; checks design doc present;
  writes summary/interface-inventory/REPORT/results.zip; no training/inference.
- `DESIGN_166A.md`: hypothesis; audit requirements (shared cognitive
  representation vs separate neural space measured, not assumed); stages 1–6
  (words->concepts, expressions->relations, sentences->state transformations,
  composition, unseen combinations, new meanings via verbal explanation);
  causal retract/lesion/mask interventions; contrast/unknown/insufficient
  evidence probes; native verification/abstention; retention/integrity gates;
  acceptance/rejection criteria for future 166A-1.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Phase-0 only: no 166A-1 experiment or model change implemented yet. No
training/inference/GSM8K/LLM/Colab; no raw third-party text; `promotion = NONE`;
human semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-166A\audit166a.py --out .\NEXUS-166A\runs\arch-audit-v1
```
