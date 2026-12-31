# NEXUS-167R9 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Implement the owner-run `NEXUS-167R9-AUDIT` Stage-S semantic-layer design
over the frozen Stage L→W→P→C chain: separate grounded semantic lexicon
journal, semantic composition over frozen R8 structures, semantic claim
verification, semantically constrained reconstruction/repair, separate
contribution measurement vs structure-only/lesions, retention of all prior
competences, no grammar discovery claim, no semantic authority veto.

## Files (all new, versioned; no earlier file edited)

- `semantic_runtime.py`: `SemanticLexicon` (concept→typed atom/type/evidence
  journal; bound/consistent/conflict fail-closed, retraction/restore,
  save/load, no plaintext words) and `SemanticRuntime` (word-form→concept via
  frozen chain→lexicon; semanticize frozen R8 structure meta trees to typed
  semantic trees with binds; claim verification word_type/bound with
  verified True/False and explicit no_commitment; semantically constrained
  reconstruction/selective repair using frozen R8 reconstruct/verify_repair
  per candidate + semantic requirement; structure-only lexicon=None returns
  structure control only and abstains on semantic blocks; selfcheck).
- `exams167r9.py`: independent Stage-S suite builder + sealed gold + exact
  evaluator + `STAGE_S_FLOORS` + selfcheck. Public semantic teaching stream
  for 24 selected R6 concepts (8 entity/8 object/4 quantity/4 action atoms,
  provenance evidence ids); ungrounded/unknown words for abstention. Blocks:
  S0 structure control `60`; S1 recall `24` + unseen `20`; S2 composition
  `60`, bindings `60`, variants `50`; S3 claims true `30` / false `30` /
  unresolved `20`; S4 reconstruct unique `25` / ambiguous `20` / nomatch `15`
  and repair unique `20` / ambiguous `15` / nomatch `10` (S4 structurally
  ambiguous by construction; semantic requirement disambiguates). Public
  contains inputs only, no gold/concepts; no raw question text.
- `run.py`: license-gated corpus/split manifest; frozen L/W/P/C + audit parent
  verification; loads frozen chain (R5 space → R6 word memory → R7 phrase
  runtime → R8 structure runtime); builds suite; teaches lexicon identical
  stream; conflict + retraction/restore probes; saves lexicon journal;
  hot predictions + grader for with_semantic and structure_only; causal
  ablations lexicon_lesion (entity/object/quantity retracted) and
  no_semantic_bind; cold-reload children for both arms without gold;
  read-only retention re-execution of Stage L/W/P/C original public exams
  bit-identical + SHA-256 of all frozen artifacts before/after; historical
  lineage/core/checkpoints/access 11/11/retention gates; summary/REPORT/
  manifest/results.zip; `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Acceptance / rejection (`STAGE_S_FLOORS`)

- S0 structure control `>=0.95` for both with_semantic and structure_only.
- S1 recall with `>=0.95` and gain vs structure-only `>=0.50`; unseen
  abstention with/structure-only `>=0.95`.
- S2 composition with `>=0.95`; bindings/variants with `>=0.90`; gains vs
  structure-only `>=0.50`.
- S3 true accept / false rejection / unresolved abstention with `>=0.90`;
  gains vs structure-only `>=0.50`.
- S4 reconstruct/repair unique with `>=0.90` and gains vs structure-only
  `>=0.50`; reconstruct/repair abstention with/structure-only `>=0.90`.
- false-accept `<=0.05` across arms/blocks.
- Causal ablations: lexicon lesion drops S1 recall and S2 composition
  `>=0.50` while S0 structure control stays `>=0.95`; no-semantic-bind drops
  S2 bindings `>=0.50`.
- Protocol gates: parents/audit verified; all L/W/P/C competences retained
  bit-identically; frozen artifacts unchanged; lexicon entries bound,
  conflict fail-closed, retraction roundtrip; cold reload both arms;
  integrity/lineage/core/access/retention; no training/LLM/network/raw
  question text; no grammar discovery claim; no semantic authority veto;
  `promotion=NONE`.

## Limits

Controlled bounded semantic pilot: 24 learned word concepts are assigned
opaque typed semantic atoms via a public curriculum (no real-world dictionary
meanings); semantic composition maps frozen structural trees to typed
semantic trees; claims/requirements verified against composed semantics with
abstention; evaluator gold sealed. No grammar discovery claim; semantic layer
is a revisable reading only, not an authority/veto over HRL/Frontier/evidence;
no training/neural encoder/external adapter/LLM. Prior L/W/P/C competences
retained; human semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R9\run.py --license-ack --out .\NEXUS-167R9\runs\stage-s-semantics-v1
```
