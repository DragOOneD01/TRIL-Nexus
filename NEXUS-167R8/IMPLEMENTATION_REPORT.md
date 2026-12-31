# NEXUS-167R8 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Stage C after Stage L (R5R4), Stage W (R6) and Stage P (R7) passed:
hierarchical structure composition over the frozen Stage-P phrase runtime,
with mandatory causal comparison `with_stage_p` vs `without_stage_p` under
equivalent stream/evaluation, selective component reconstruction/repair, and
explicit retention re-execution of all earlier competences. Semantics is NOT
introduced here; it remains a separate future layer to be measured
independently.

## Files (all new, versioned; no earlier file edited)

- `structure_runtime.py`: `StructureConceptRuntime` shared by both arms.
  Schema: phrase leaves, ordered groups (>=2 children), explicit bind nodes
  referencing leaf word positions (1-based), partial `missing_phrase`
  placeholder / `None` word slots. `with_stage_p` resolves leaves via frozen
  Stage-P runtime; composes structures, `same_structure`, reconstructs
  partial structures from candidates against wildcard patterns,
  `verify_repair` with component-level tree distance and repaired-component
  ids (leaf ref_id or bind_id), fail-closed conflict. `without_stage_p` raw
  structure salted-SHA-256 memory only; no partial/verify. Journals store
  resolved structure concepts / raw hashes, never plaintext tokens; save/load
  exclusive; selfcheck.
- `exams167r8.py`: independent Stage-C suite builder + sealed gold + exact
  evaluator + `STAGE_C_FLOORS` + selfcheck. Vocabulary 180 word concepts
  (R6) + 150 known phrases (R7). Blocks: C1 recall `120` + unseen `30`
  (unknown leaf words + invalid binds); C2 composition `120` novel structures
  + variants `80` case-varied taught structures; C3 order/hierarchy `100`
  pairs (hierarchy bracketing, leaf order, same-structure case variants,
  bind target differences); C4 binding `80` structures with cross-phrase
  binds; C5 reconstruct unique `60` (word-slot 40 + missing-phrase 20) +
  ambiguous `25` + no-match `15`; C6 verify/repair valid `30`, word-typo
  `30`, selective leaf repair `30`, selective bind repair `25`, ambiguous
  `20`, uncorrectable `12`, unknown `12`. Public contains inputs only, no
  gold; no raw question text.
- `run.py`: license-gated corpus/split manifest; frozen Stage L/W/P parent
  verification (statuses, gates, mastery, promotion, R7-recorded parent
  artifact hashes, 180-word vocabulary coverage, 150-phrase coverage); builds
  suite; teaches both arms identical structure stream; conflict probes both
  arms; hot predictions + grader; causal ablations (`phrase_memory_only`,
  `no_word_repair`, `no_uppercase_associations`); cold-reload children for
  both arms without gold; retention re-execution of Stage L/W/P on original
  public exams vs stored cold predictions (bit-identical) + SHA-256 of all
  frozen artifacts before/after; historical lineage/core/checkpoints/access
  11/11/retention gates; writes summary/REPORT/manifest/results.zip;
  `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Acceptance / rejection (`STAGE_C_FLOORS`)

- C1 recall with/without `>=0.99`; unseen abstention with/without `>=0.95`.
- C2 composition with `>=0.95` and gain vs without `>=0.50`; variants with
  `>=0.95` and gain `>=0.50`.
- C3 order/hierarchy with `>=0.90` and gain `>=0.50`.
- C4 binding with `>=0.95` and gain `>=0.50`.
- C5 unique reconstruct with `>=0.90`; abstention with/without `>=0.90`.
- C6 valid/typo-repair/leaf-repair/bind-repair with `>=0.90`; abstention
  with/without `>=0.90`; false-accept `<=0.05` all blocks/arms.
- Causal ablations: phrase-memory-only drops C2 variants and C5 reconstruct
  `>=0.50`; no-word-repair drops C6 typo repair `>=0.50`; no-uppercase drops
  C2 variants `>=0.50`.
- Protocol gates: parents verified, all previous competences retained
  (Stage L/W/P re-execution bit-identical), frozen artifacts unchanged,
  structure conflict fail-closed, cold reload both arms, integrity/lineage/
  core/access/retention, no semantic layer, no training/LLM/network, no raw
  question text, `promotion=NONE`.

## Limits

Controlled symbolic hierarchical-structure pilot: explicit ordered trees
over known phrases with explicit bind nodes; structure meaning = resolved
ordered hierarchy of opaque word-concept tuples; no semantic roles/relations,
no grammar discovery, no semantic layer claim. The advantage of `with_stage_p`
is structural composition/binding/order-hierarchy/partial/selective-repair
reuse from frozen Stage-P/W/L competences, causally confirmed by ablations.
Semantics remains a separate future layer. Human semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R8\run.py --license-ack --out .\NEXUS-167R8\runs\stage-c-structures-v1
```
