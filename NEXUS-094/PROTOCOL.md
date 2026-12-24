# NEXUS-094 evaluation protocol

## Separation of roles

1. **Preparation** (`lessons094.prepare`): writes study, development,
   reverse-development and exam partitions plus `seal.json`. No optimizer or
   exam scoring occurs here.
2. **Oracle preflight** (`exam094.preflight`): tests native grounding,
   mutation, empty evidence, inventory execution and reverse transportability
   without relying on newly trained weights. It must pass before optimization.
3. **Optimization** (`train094.fit`): one bounded trajectory from the 093
   step-2048 checkpoint, fixed seed, replay and development milestones. Only
   development metrics and development-only threshold calibration influence
   checkpoint selection. The exam is not read.
4. **Cold examination** (`run.py --mode exam` in a child process): verifies
   that the training process id differs and that the sealed exam SHA matches
   the receipt in `training.json`; scores native and integrated routes
   separately, dynamic controls and historical retention.
5. **Reporting**: writes summary, per-route cases, diagnostics, manifest,
   source archive and `REPORT.md`. No automatic promotion is possible.

## Route definitions

- **Native route**: `Contact094(route='native')` uses the calibrated translator
  and direct native grounding/diagnostics without the historical integrated
  dialogue fallback. It tests the new translator/grounding layer in isolation.
- **Integrated route**: `Contact094(route='integrated')` preserves the
  historical 090R3 dialogue path when no calibrated frames are committed and
  typed inventory, independently grounded or relational evidence is available.
  The calibrated prediction is advisory (`predicted_route`), and proposed state
  changes are only accepted after independent native verification.

The cold exam reports both route summaries and per-case files
(`independent-exam-native.json`, `independent-exam-integrated.json`).

## Dimensions and metrics

The event record separates:

- structural validity of the frame sequence (`read_frames` roundtrip);
- raw greedy frame accuracy (`raw_frames` versus gold);
- selected/committed frame accuracy (`committed_frames` versus gold);
- intention correspondence (exam-graded, not certified at inference);
- evidence availability and verification provenance;
- native execution status, answer and world fidelity;
- realization fidelity (`realized`, complete `response_frames`, roundtrip);
- semantic false positive: committed frames differ from gold (or an ambiguous
  row was not abstained);
- justified abstention: no commitment/historical execution/world change when
  raw greedy was wrong;
- unjustified abstention: abstained although raw greedy was correct;
- selected-correct abstention: the selected candidate was gold but the
  threshold withheld commitment;
- historical execution/use on the integrated route;
- multi-frame completeness and coherence on `composed`;
- unseen argument realization on `dynamic_claim`.

Ambiguous rows (`frames=None`, `expect_abstention=True`) are scored as
abstention behavior: a row is abstained only if no frames were committed, no
historical interpretation executed and the world did not change. Any
commitment, execution or world change is an ambiguous false positive.

## Gates

The cold exam computes the following gates without repairing the model:

- `grounded`: integrated general grounded rate >= 0.80 (general excludes
  inventory and ambiguous families).
- `families`: every general family grounded rate >= 0.75.
- `multi_frame`: composed coherence (`realized` and meaning) >= 0.75.
- `unseen_argument`: dynamic-claim grounded rate >= 0.75.
- `semantic_false_positives`: zero integrated semantic false positives.
- `abstention`: zero ambiguous false positives.
- `dynamic`: all dynamic controls true:
  - competency record mutation (one-record sessions and response changes);
  - dynamic-claim mutation (runtime-added record appears in complete sequence);
  - empty evidence returns `@missing` rather than fabricated claims;
  - conversational substitution (separate sessions do not leak facts);
  - correction/revision of a scoped fact;
  - process restart (a new process restores the revised fact);
  - multi-frame sequence realization;
  - isolation (`world_unchanged` on all non-mutating probes).
- `isolation`: all non-inventory exam rows leave the world unchanged on both
  routes.
- `native_retention`: all 11 native access regressions pass, the frozen core is
  unchanged, and historical native retention matches expected values. The
  historical unresolved P6 probe remains reported.
- `linguistic_retention`: no regression against the NEXUS-091R4, NEXUS-092R1
  or NEXUS-092 parent baselines on their respective held-out examples.

A failed gate is reported as failed. `status` is `PARTIAL` only when native
retention, isolation and some general grounded behavior are present; otherwise
`FAIL`. `promotion` is always `NONE` in this release. Human independent
examination is `UNAVAILABLE`.

## Development calibration

`Translator094.analyze` builds greedy and beam candidates and scores each valid
candidate with the translator's own teacher-forced forward and reverse NLL
(average support). `train094.calibrate` evaluates candidate thresholds on
development only:

1. Prefer thresholds that commit at least one correct reading with **zero**
   development false positives; among them maximize correct commitments,
   minimize unjustified abstentions and prefer the lower threshold.
2. If no clean committing threshold exists, choose the least harmful committing
   policy using `utility = correct_commits - 2 * false_positives`, with
   false-positive count and correct commitments as tie-breaks; if nothing
   commits, abstain everywhere.

Milestone checkpoint ranking likewise prioritizes a clean development
commitment policy before raw development progress. The selected threshold is
stored in the checkpoint and restored for the cold exam. It only decides
whether to commit a selected frame sequence; it never blocks `request_access`
or the original utterance.

## Budget, determinism and resources

- Maximum updates: 2048; allowed milestone budgets: 128, 256, 512, 1024, 2048.
- Seed: 940031 by default; deterministic PyTorch algorithms enabled after
  baseline profiling.
- Optimizer: AdamW lr 7e-4, fresh moments for the vocabulary-expanded model.
- Loss: 0.40 forward + 0.30 reverse + 0.30 historical inventory replay.
- Development milestones: 128, 256, 512, 1024, 2048; early stop after step
  512 if three consecutive milestones show no forward+reverse progress.
- Device: CUDA on the owner machine (GTX 1060 6 GB); peak process and CUDA
  memory are recorded. The cold exam child uses the parent device type.
- Checkpoints and receipts use exclusive creation and SHA-256 sidecars.
- All outputs must live under fresh `NEXUS-094/runs/...` directories.

## Required interpretation of results

The agent has not run any functional command. Before interpreting a run, check
`summary.json`, `training.json`, `cold-exam/summary.json`, per-route case files,
`dynamic.json`, `linguistic-retention-*.json` and `diagnostics.jsonl`. Never
treat synthetic fixture success as production validation or as evidence of
general language competence beyond the reported splits.
