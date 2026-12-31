# NEXUS-167R11T3 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

R11 Tier-3 semantic-vocabulary expansion 500→1000 grounded concepts per
DESIGN_R11_SCALING.md, variant 2 (existing licensed ASDiv/MAWPS corpus +
transparent public curriculum; no external dictionaries/network). Tier-2
validated at 500 concepts over 600 learned words; Tier-3 requires further
lexical expansion to ~1200 word concepts and 1000 grounded semantic concepts
with new semantic types process/attribute/modifier/frame.

## Files (all new, versioned; no earlier file edited)

- `tier3_runtime.py`: `Tier3SemanticLexicon` (1000-entry journal version
  NEXUS-167R11T3; conflict fail-closed/consistent/retract/restore/save/load;
  no plaintext words) and `Tier3ExamRuntime` dispatcher over frozen R9
  SemanticRuntime/R8 structure runtime; selfcheck.
- `exams167r11t3.py`: builder for 1000-concept lexicon curriculum (legacy
  Tier-2 500 exact preserved + 500 new atom/type assignments: entity20/
  object20/property20/quantity16/action24 + relation40/category40/state40/
  context30 extensions + process80/attribute80/modifier70/frame20; total
  new 500) and fresh Tier-3 exams (seed 168130, refs t3p*/t3b*) total 1465
  items; sealed gold; exact evaluator; `TIER3_FLOORS`; selfcheck.
- `run.py`: license/corpus/split manifest; frozen parent verification
  (L/W/P/C/S/R10/R11 Tier-1/Tier-2 + recorded hashes); loads frozen chain
  and Tier-2 lexicon/word memory; expands lexical vocabulary (600 legacy
  Tier-2 preserved + up to 600 new real train word types; min 400) with
  measured acquisition time; builds Tier-3 suite; acquires 1000-entry lexicon
  with measured time, legacy/conflict/retraction probes; hot Tier-3
  predictions + grader; frozen Tier-2 500-entry baseline on same public
  items + grader; legacy Tier-2 grounded predictions under Tier-3 runtime
  (expected growth differences counted); cold reload child for Tier-3
  word+lexicon journals without gold; frozen reload determinism; scaling
  metrics Tier2→Tier3 (journal bytes, load/acquisition/predict latency,
  tracemalloc peak, VRAM 0/NA); retention re-execution L/W/P/C/S/R10/R11/
  Tier-2; frozen artifact SHA-256; historical Transformer 164B/166B read-only
  reference; lineage/core/checkpoints/access 11/11/retention gates; summary/
  REPORT/manifest/results.zip; `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Acceptance floors (`TIER3_FLOORS`)

- T3 structure control `>=0.95`; T3 recall `>=0.99`; T3 unseen abstention
  `>=0.95`; T3 composition `>=0.95`; T3 bindings `>=0.90`; T3 claims true/
  false `>=0.90`; T3 reasoning unique/abstention `>=0.90`; gains vs frozen
  Tier-2 baseline `>=0.50`; false-accept `<=0.05`.
- Protocol: ~1200 word concepts bound and legacy 600 preserved; 1000 lexicon
  entries bound and legacy 500 preserved; conflict/retraction fail-closed;
  legacy Tier-2 grounded predictions preserved; cold reload verified; frozen
  artifacts/retenție bit-identical; no external dictionaries/network/
  training/LLM; no grammar discovery/semantic veto; promotion NONE.

## Limits

Controlled Tier-3 semantic pilot over ~1200 learned word concepts (1000
grounded with opaque typed atoms via public curriculum, including new
process/attribute/modifier/frame types); no real-world dictionary semantics
and no grammar discovery claim. Historical Transformer reference remains
read-only; no head-to-head claim; matched comparison remains R169. Scaling
metrics explicit; VRAM 0/NA (no neural component); no training/neural
encoder/external adapter/LLM; no raw question text; promotion NONE; human
semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R11T3\run.py --license-ack --out .\NEXUS-167R11T3\runs\tier3-semantic-v1
```
