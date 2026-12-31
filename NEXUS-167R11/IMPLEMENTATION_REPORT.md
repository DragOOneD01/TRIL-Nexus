# NEXUS-167R11 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

R11 Tier-1 semantic-vocabulary expansion 24→100 grounded concepts per
audited design, owner-selected variant 2: existing licensed ASDiv/MAWPS
train word-type chain (180 R6 learned word concepts) + transparent public
semantic curriculum; no external dictionaries/WordNet/Wiktionary/network.
Includes separate comparison against frozen R9 24-entry runtime on identical
fresh items, scaling metrics, and historical Transformer baseline reference
for future matched comparison (no head-to-head claim now).

## Files (all new, versioned; no earlier file edited)

- `tier1_runtime.py`: `Tier1SemanticLexicon` (100-entry journal version
  NEXUS-167R11; bound/consistent/conflict fail-closed; retract/restore;
  save/load; no plaintext words) and `Tier1ExamRuntime` dispatcher over
  frozen R9 SemanticRuntime/R8 structure runtime; selfcheck.
- `exams167r11.py`: builder for 100-concept lexicon curriculum (legacy 24
  exact preserved + 76 new atom/type assignments: entity 20/object 20/
  property 20/quantity 16/action 24) and fresh Tier-1 exam suite (new seed
  168110, refs t1p*/t1b*): structure control 20, recall 100, unseen 20,
  composition 60, bindings 40, claims true/false 25/25, reasoning 30
  (8 reconstruct unique, 4 repair unique, 9 ambiguous, 9 no-match); sealed
  gold; exact evaluator; `TIER1_FLOORS`; selfcheck.
- `run.py`: license/corpus/split manifest; frozen L/W/P/C/S/R10/audit parent
  verification; loads frozen chain R5→R9 and R9 24-entry legacy lexicon;
  builds Tier-1 suite; acquires 100-entry lexicon with measured acquisition
  time; legacy preservation/conflict/retraction probes; saves journal; hot
  Tier-1 predictions + grader; frozen R9 24-entry baseline predictions +
  grader on same public items; legacy grounded prediction compatibility and
  semantic-growth differences count; cold-reload child for Tier-1 journal
  without gold; frozen reload determinism; scaling metrics (load/predict/
  reload timings, journal bytes, tracemalloc peak, VRAM 0/NA); retenție
  L/W/P/C/S bit-identical + R10 baseline; frozen artifacts SHA-256;
  historical Transformer 164B/166B reference summaries read-only; lineage/
  core/checkpoints/access 11/11/retention gates; summary/REPORT/manifest/
  results.zip; `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Tier-1 acceptance floors (`TIER1_FLOORS`)

- T1 structure control `>=0.95` (Tier-1 and baseline)
- T1 recall `>=0.99`; unseen abstention `>=0.95`
- T1 composition `>=0.95`; bindings `>=0.90`
- T1 claims true/false `>=0.90`
- T1 reasoning unique/abstention `>=0.90`
- gains vs frozen R9-24 baseline `>=0.50` on recall/composition/bindings/
  claims/reasoning unique; false-accept `<=0.05`
- protocol: legacy 24 preserved; 100 entries bound; conflict/retraction fail-
  closed; legacy grounded predictions preserved; cold reload verified;
  frozen artifacts/retenție; no external dictionaries/network/training/LLM;
  no grammar discovery/semantic veto; promotion NONE.

## Transformer comparison stance

Historical Transformer baselines (164B/166B) are real-question evidence-
extraction/native-answer systems on the same ASDiv/MAWPS corpus/split/word-
type provenance. R11 Tier-1 exams are controlled opaque-semantic-lexicon
exams, so direct head-to-head numbers would be apples-to-oranges. R11 records
their read-only reference metadata/hashes and preserves matched provenance
for a future independent final R169 comparison; Transformer is not trained or
used at runtime here.

## Limits

Controlled Tier-1 semantic pilot over 180 learned word concepts (100
grounded, opaque typed atoms via public curriculum); no real-world dictionary
semantics and no grammar discovery claim. Scaling measurement is bounded to
symbolic explicit memory; VRAM 0/NA (no neural component); stop criteria for
later tiers remain per DESIGN_R11_SCALING.md. No training/neural encoder/
external adapter/LLM; no raw question text; promotion NONE; human semantic
audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R11\run.py --license-ack --out .\NEXUS-167R11\runs\tier1-semantic-v1
```
