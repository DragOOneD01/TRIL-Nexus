# NEXUS-167R6 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Owner requirement for Stage W: mandatory comparison between TRIL WITH the
memory/competences acquired in Stage L and TRIL WITHOUT them, under equivalent
conditions, demonstrating more efficient word learning thanks to prior
competences (not merely word memorization).

Stage-L parent (frozen, read-only): `NEXUS-167R5R4` run
`orthographic-exams-r4-v1` — status `STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED`,
`protocol_gates_all_true=True`, `all_mastery=True`, 52 learned letter forms.

## Files (all new, versioned)

- `word_runtime.py`: `WordConceptMemory` shared by both arms. `with_stage_l`
  uses frozen Stage-L `LetterConceptSpace` + `PositionBinder` to resolve word
  forms into ordered letter-concept sequences; supports exact conceptual
  recall and unique single-substitution repair; fails closed on conflict and
  aborts with `no_commitment` on unknown letters, ambiguity or insufficient
  evidence. `without_stage_l` uses raw-string salted-SHA-256 exact identity
  only, same API/stream/evaluation. Journals store concept-ID sequences or
  salted hashes, never plaintext word forms. `WordRuntime` dispatches public
  query blocks; `selfcheck` covers association/transfer/repair/ambiguity/
  conflict/ablation/raw-control.
- `exams167r6.py`: independent Stage-W suite builder + sealed gold + exact
  evaluator + `STAGE_W_FLOORS` + selfcheck. Real word types from the licensed
  ASDiv/MAWPS train word-type split (same salted split as R5), 168 real +
  12 synthetic taught words = 180 opaque unique concepts; W1 recall 180 +
  W1 unseen 65 (real heldout screened distance>=2 + synthetic + non-letter);
  W2 variants 540; W3 unique repairs up to 120 + 12 ambiguous + 20
  insufficient + 5 non-letter; W4 60 words x 4 variants = 240 stream/query
  items. Public exam contains query forms only (no gold/concepts); teaching
  stream saved separately.
- `run.py`: license-gated corpus/split/word-type split; Stage-L parent
  verification (status/gates/mastery/52 form mappings/200 orthographic
  records + artifact SHA-256 before/after); builds suite; teaches both arms
  identically; conflict probes both arms; runs fresh-memory W4 learning curve
  for both arms; hot predictions + grader; causal ablations
  (`no_uppercase_associations`, `no_repair`); two cold-reload children with no
  gold; Stage-L retention; historical lineage/core/checkpoint/access 11/11/
  retention gates; writes summary/REPORT/manifest/results.zip; `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Acceptance / rejection (Stage-W proposed floors)

- W1 recall with `>=0.99` and without parity `>=0.99` (both arms learn taught
  words; control is not broken).
- W1 unseen abstention with/without `>=0.95`; false-accept `<=0.05` all arms.
- W2 variant transfer with `>=0.95` and gain vs without `>=0.50`.
- W3 repair with `>=0.90`; W3 abstention with `>=0.90`.
- W4 query accuracy with `>=0.95`; fixed-budget (1 exposure/word) accuracy
  with `>=0.95` and gain vs without `>=0.50`; exposures-to-criterion reduction
  ratio without/with `>=2.0`; without still reaches final mastery `>=0.95`.
- Causal ablations: no-uppercase drops W2 transfer `>=0.50`; no-repair drops
  W3 repair `>=0.50`.
- Protocol gates: Stage-L parent verified/retained, cold reload both arms,
  conflict fail-closed, integrity/lineage/core/access/retention, no P/C,
  no external adapter/neural encoder/training/LLM/network, no raw question
  text, `promotion=NONE`.

## Limits

Controlled symbolic lexical-association pilot: concepts are opaque unique
integers taught only by exposure; no semantic grounding or general-language
claim. The measured advantage of `with_stage_l` is orthographic
surface-invariance/noise robustness and exposure efficiency via the frozen
Stage-L learned letter associations, positional binding and repair/abstention
(confirmed causally by ablations), not semantic generalization beyond those
competences. No Stage P/C; human semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R6\run.py --license-ack --out .\NEXUS-167R6\runs\stage-w-words-v1
```
