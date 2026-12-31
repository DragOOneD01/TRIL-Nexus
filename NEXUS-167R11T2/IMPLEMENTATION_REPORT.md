# NEXUS-167R11T2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

R11 Tier-2 semantic-vocabulary expansion 100→500 grounded concepts per
DESIGN_R11_SCALING.md, variant 2 (existing licensed ASDiv/MAWPS corpus +
transparent public curriculum; no external dictionaries/network). Tier-1
validated at 100 concepts over 180 learned words; Tier-2 requires lexical
expansion for 500 concepts, implemented by expanding learned word concepts to
600 (legacy R6 180 exact preserved + 420 new real train word types) and
grounding 500 of them (legacy Tier-1 100 preserved + 400 new) including new
semantic types relation/category/state/context.

## Files (all new, versioned; no earlier file edited)

- `tier2_runtime.py`: `Tier2SemanticLexicon` (500-entry journal version
  NEXUS-167R11T2; conflict fail-closed/consistent/retract/restore/save/load;
  no plaintext words) and `Tier2ExamRuntime` dispatcher over frozen R9
  SemanticRuntime/R8 structure runtime; selfcheck.
- `exams167r11t2.py`: builder for 500-concept lexicon curriculum (legacy 100
  exact preserved + 400 new atom/type assignments: entity20/object20/
  property20/quantity16/action24 extensions + relation80/category80/state80/
  context60) and fresh Tier-2 exams (seed 168120, refs t2p*/t2b*) total 830
  items; sealed gold; exact evaluator; `TIER2_FLOORS`; selfcheck.
- `run.py`: license/corpus/split manifest; frozen parent verification
  (L/W/P/C/S/R10/R11 Tier-1 + recorded hashes); loads frozen chain and R11
  lexicon; expands lexical vocabulary to 600 word concepts (180 legacy
  preserved + 420 new real train word types) with measured acquisition time,
  saves word journal; builds Tier-2 suite; acquires 500-entry lexicon with
  measured time, legacy/conflict/retraction probes, saves lexicon journal;
  hot Tier-2 predictions + grader; frozen Tier-1 100-entry baseline on same
  public items + grader; legacy Tier-1 grounded predictions preserved under
  Tier-2 runtime (expected growth differences counted); cold reload child for
  Tier-2 word+lexicon journals without gold; frozen reload determinism;
  scaling metrics Tier1→Tier2 (journal bytes, load/acquisition/predict
  latency, tracemalloc peak, VRAM 0/NA); retention re-execution L/W/P/C/S/
  R10/R11 Tier-1; frozen artifact SHA-256; historical Transformer 164B/166B
  read-only reference; lineage/core/checkpoints/access 11/11/retention gates;
  summary/REPORT/manifest/results.zip; `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Acceptance floors (`TIER2_FLOORS`)

- T2 structure control `>=0.95`; T2 recall `>=0.99`; T2 unseen abstention
  `>=0.95`; T2 composition `>=0.95`; T2 bindings `>=0.90`; T2 claims true/
  false `>=0.90`; T2 reasoning unique/abstention `>=0.90`; gains vs frozen
  Tier-1 baseline `>=0.50`; false-accept `<=0.05`.
- Protocol: 600 word concepts bound and legacy 180 preserved; 500 lexicon
  entries bound and legacy 100 preserved; conflict/retraction fail-closed;
  legacy Tier-1 grounded predictions preserved; cold reload verified; frozen
  artifacts/retenție bit-identical; no external dictionaries/network/
  training/LLM; no grammar discovery/semantic veto; promotion NONE.

## Limits

Controlled Tier-2 semantic pilot over 600 learned word concepts (500 grounded
with opaque typed atoms via public curriculum, including new relation/
category/state/context types); no real-world dictionary semantics and no
grammar discovery claim. Historical Transformer reference remains read-only;
no head-to-head claim; matched comparison remains R169. Scaling metrics
explicit; VRAM 0/NA (no neural component); no training/neural encoder/
external adapter/LLM; no raw question text; promotion NONE; human semantic
audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R11T2\run.py --license-ack --out .\NEXUS-167R11T2\runs\tier2-semantic-v1
```
