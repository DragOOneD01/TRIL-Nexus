# NEXUS-094 implementation report

## Status of this delivery

This is a code, study, protocol and owner-command delivery. The coding agent
did not run training, examination, interaction or any functional Python
command. No NEXUS-094 result is claimed here; the owner's run will populate
`summary.json`, `training.json`, `cold-exam/summary.json` and the per-case
artifacts. Promotion remains `NONE`.

## Parent and reuse

- Structural parent: NEXUS-093, selected owner-run checkpoint
  `NEXUS-093/runs/owner-run-v1/step-2048.pt`
  (SHA-256 `5af2dab7412c5fca57bb5368afa862c497f17c83666d44b513f612a051b77767`).
- Reused by import, never edited: the 081/R9 pointer decoder and masking
  (`language093`, `translator081`, `learner091r2`), marginal pointer loss
  (`nexus028r9_model`), frozen 090R3 cognition/Frontier, 087 dialogue,
  010 memory, 093 grounding helpers and all historical retention artifacts.
- Only the new translator weights are trained. Vocabulary expansion starts
  fresh AdamW moments; historical modules remain frozen.

## Implemented files

| File | Responsibility |
|---|---|
| `language094.py` | `Translator094`: complete-sequence reverse realization, sequence NLL support, bounded beam hypotheses, `analyze`, expanded vocabulary copy-from-parent |
| `lessons094.py` | Disjoint study/development/reverse-development/sealed exam, social/contrast/claim supervision, dynamic exam records, custody and overlap checks |
| `cognition094.py` | `Contact094`: calibrated commitment, always-on `request_access`, full-sequence realization/roundtrip, scoped grounding, dimension and provenance records, historical integrated route preservation |
| `train094.py` | 093 checkpoint loader with SHA/ancestry checks, dev metrics, dev-only calibration, bounded training, checkpoints/resume, stagnation stop, memory reporting |
| `exam094.py` | Oracle preflight (including mutation/empty evidence and reverse transport), native/integrated cold exam, dynamic controls, retention and gates |
| `run.py` | Owner entry point: protected pins, manifest/source capture, preflight/train/exam/interactive/reopen, cold child process, archive and report |

## Changes relative to NEXUS-093

1. **Generalization study**: expanded social, identity, competency, limitation,
   memory, contrast, correction and ambiguous material with disjoint surfaces.
2. **Argument-independent `@claim` supervision**: broad claim keys, all five
   statuses, single and 2-5 frame claim sequences, dynamic exam records whose
   literal id must be transported at runtime. Real inventory keys keep truthful
   statuses in study.
3. **Full-sequence realization**: one reverse decode over the complete frame
   sequence instead of per-frame joining, with greedy roundtrip verification.
4. **Reconsideration/calibration**: greedy + beam candidates scored with the
   translator's own teacher-forced bidirectional NLL; threshold selected on
   development only with explicit preference for clean (zero false-positive)
   committing thresholds. The threshold decides commitment only and never
   blocks Frontier access or discards the original utterance.
5. **Failure handling**: unsupported readings preserve the utterance, call
   `request_access`, use the historical integrated route when independently
   supported evidence exists, and otherwise abstain/clarify. Separate fields
   record structural validity, intention correspondence, evidence availability,
   reasoning correctness (exam-graded), realization fidelity and semantic
   commitment.
6. **Route-separated evaluation**: native and integrated routes are scored and
   written separately; metrics distinguish raw greedy accuracy, committed
   accuracy, grounded behavior, semantic false positives, justified/unjustified
   abstentions, historical execution/use, multi-frame coherence, unseen
   argument realization, restart persistence, isolation and historical
   linguistic/native retention.
7. **Integrity fix in the owner entry point**: `run.py` now verifies the 093
   manifest against its true parent (092R1 C step 512) and pinned 093 source
   hashes, preserves every manifest-pinned digest instead of overwriting it
   with a current hash, pins `PARENT` explicitly to the selected checkpoint
   digest, and only adds runtime pins for paths the 093 manifest did not cover.
8. **Study truthfulness fix**: the second authored claim surface for the four
   native inventory keys repeats the truthful status rather than teaching a
   contradictory status about a real runtime record.

## Justification

The 093 audit showed that the runtime could ground and execute correct frames
when given them, while the translator failed on social generalization,
forward misparse reconsideration and multi-frame/`@claim` realization. Fixing
only the exam would hide the defect; replacing the cognitive runtime would
discard validated competencies. NEXUS-094 therefore keeps the backbone frozen
and improves the advisory translator and commitment/realization interface in a
new versioned layer, while making every failure mode visible in the report.

The calibration signal is not a new confidence classifier: it reuses the
existing pointer translator's own teacher-forced forward/reverse objective.
The zero-false-positive preference is justified by the exam's strict
false-positive gate and by the owner's rule against presenting an unsupported
reading as a committed interpretation. Because the threshold is applied after
`request_access` and only controls frame commitment, it cannot veto native
evidence.

## Known limitations and risks

- The study and exam are authored synthetic controls, not a human language
  benchmark. Passing synthetic gates would not establish open-ended English
  competence or justify production promotion.
- The parent 093 checkpoint had very weak social/identity/limits behavior; the
  expanded study may still underfit or overfit authored surfaces. Forward
  generalization and dynamic literal copying may fail on unseen paraphrases.
- Development-only threshold selection can still be too permissive or too
  conservative on the sealed exam. If the model's bidirectional support does
  not separate correct from incorrect readings, abstention/false-positive
  gates will fail honestly.
- Beam search is bounded (width 3 during analysis) and uses heuristic
  length-normalized ranking; it may miss a correct alternative.
- The integrated route preserves historical 090R3 behavior, including its
  known unresolved P6 probe and historical linguistic regressions. A change
  that fixes a new surface may still regress an old one; the retention files
  report exact case ids.
- Realization relies on the copy mechanism generalizing to runtime literals.
  The dynamic controls test this, but a failure is possible and is reported
  rather than patched with a lookup table.
- Interactive and reopen modes depend on the owner's local paths and session
  folder; all paths must remain children of `NEXUS-094/runs`.
- No independent human examination exists in this release (`UNAVAILABLE`).

## Next decision

Run the owner commands in `README.md` in fresh folders, inspect the cold exam
and retention reports, and decide whether a future version should expand the
study, revise calibration, or address a specific failure family. Do not promote
from this synthetic report automatically.
