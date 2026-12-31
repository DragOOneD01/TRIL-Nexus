# NEXUS-167R11T4 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

R11 Tier-4 final semantic-vocabulary expansion 1000→3000 grounded concepts
per DESIGN_R11_SCALING.md, variant 2 (existing licensed ASDiv/MAWPS corpus +
transparent public curriculum; no external dictionaries/network). Tier-3
validated at 1000 concepts over 1200 learned words; Tier-4 targets 3000
grounded concepts over 3000 learned word concepts, preserving all legacy
Tier-3 1000 mappings and 1200 word concepts; remaining real train word types
are used, with transparent synthetic lexical fill only if the licensed pool
is insufficient (count reported in artifacts/summary).

## Files (all new, versioned; no earlier file edited)

- `tier4_runtime.py`: `Tier4SemanticLexicon` (3000-entry journal version
  NEXUS-167R11T4; conflict fail-closed/consistent/retract/restore/save/load;
  no plaintext words) and `Tier4ExamRuntime` dispatcher over frozen R9
  SemanticRuntime/R8 structure runtime; selfcheck.
- `exams167r11t4.py`: builder for 3000-concept lexicon curriculum (legacy
  Tier-3 1000 exact preserved + 2000 new atom/type assignments extending all
  13 semantic types) and fresh Tier-4 exams (seed 168140, refs t4p*/t4b*)
  total 3715 items; sealed gold; exact evaluator; `TIER4_FLOORS`; selfcheck.
- `run.py`: license/corpus/split manifest; frozen parent verification
  (L/W/P/C/S/R10/R11 Tier-1/Tier-2/Tier-3 + recorded hashes); loads frozen
  chain and Tier-3 lexicon/word memory; expands lexical vocabulary to 3000
  word concepts (legacy 1200 preserved + real train word types + transparent
  synthetic fill if needed) with measured acquisition time; builds Tier-4
  suite; acquires 3000-entry lexicon with measured time, legacy/conflict/
  retraction probes; hot Tier-4 predictions + grader; frozen Tier-3
  1000-entry baseline on same public items + grader; legacy Tier-3 grounded
  predictions under Tier-4 runtime (expected growth differences counted);
  cold reload child for Tier-4 word+lexicon journals without gold; frozen
  reload determinism; scaling metrics Tier3→Tier4 (journal bytes, load/
  acquisition/predict latency, tracemalloc peak, VRAM 0/NA); retention
  re-execution L/W/P/C/S/R10/R11/Tier-2/Tier-3; frozen artifact SHA-256;
  historical Transformer 164B/166B read-only reference; lineage/core/
  checkpoints/access 11/11/retention gates; summary/REPORT/manifest/results.zip;
  `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Acceptance floors (`TIER4_FLOORS`)

- T4 structure control `>=0.95`; T4 recall `>=0.99`; T4 unseen abstention
  `>=0.95`; T4 composition `>=0.95`; T4 bindings `>=0.90`; T4 claims true/
  false `>=0.90`; T4 reasoning unique/abstention `>=0.90`; gains vs frozen
  Tier-3 baseline `>=0.50`; false-accept `<=0.05`.
- Protocol: 3000 word concepts bound and legacy 1200 preserved; 3000 lexicon
  entries bound and legacy 1000 preserved; synthetic fill count recorded if
  any; conflict/retraction fail-closed; legacy Tier-3 grounded predictions
  preserved; cold reload verified; frozen artifacts/retenție bit-identical;
  no external dictionaries/network/training/LLM; no grammar discovery/
  semantic veto; promotion NONE.

## Limits

Controlled Tier-4 semantic pilot over 3000 learned word concepts (3000
grounded with opaque typed atoms via public curriculum, extending all 13
types); real train word types used plus transparent synthetic lexical fill
only if licensed pool insufficient; no real-world dictionary semantics and no
grammar discovery claim. Historical Transformer reference remains read-only;
no head-to-head claim; matched comparison remains R169. Scaling metrics
explicit; VRAM 0/NA (no neural component); no training/neural encoder/
external adapter/LLM; no raw question text; promotion NONE; human semantic
audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R11T4\run.py --license-ack --out .\NEXUS-167R11T4\runs\tier4-semantic-v1
```
