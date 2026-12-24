# NEXUS-003 — Progressive Neural Growth & Consolidation (PNGC)

Version 0.3.0. Independent experimental rank-growth architecture. Existing NEXUS-001 and NEXUS-002 files and checkpoints are unchanged. No Sophontic or external pretrained weights.

## Model
- 1024 internal dimensions, 8 physical blocks, 16 heads, MLP width 4096, context 1024, 260-byte vocabulary. Native factors from initialization: no dense projection matrix is ever allocated.
- Initial rank 128 per projection; each accepted cycle adds another rank-128 residual branch, up to 512 total in this pilot (sum of ranks is an upper bound on effective matrix rank, not a guarantee of rank or dense-equivalent capacity).
- Binary ±1 forward, FP32 master factors and normalized latent scales with straight-through gradients during plastic learning. No full Joint-ITQ reproduction, and no progressive dense pretraining.
- Consolidation freezes embeddings, norms, biases, factors, scale vectors and branch gates; signs become uint8-packed bit tensors. New branch starts with a zero scalar gate, preserving the original function. Its factor gradients become available once the gate moves away from zero.
- FrozenProduct custom autograd saves packed bits/scales only, unpacks factors locally in FP32 for forward and recomputes them for input gradients in backward. This is not a native binary GEMM. Activations and temporary FP32 buffers still occupy memory; runtime can increase as branches accumulate. Old factors and non-factor weights are excluded from AdamW. Scales and embeddings remain FP32.
- Consolidation is lossless relative to the already-binary forward, not quantization of arbitrary full-precision weights.

## Protocol
G0 is the original symbol-copy/position school. G1 adds first/last of triples; G2 adds before/after a middle anchor; G3 adds second/third of quadruples. New stages use disjoint unordered tuple groups for train/dev/exam and distinct wording for form holdouts. Tuples are sampled from A–P. Reversal and paired questions are included. Each stage has 1200 train prompts. G0 has 112 dev/160 exam; G1–G3 each have 96 dev/144 exam. All prompts are disjoint across the four curricula. This is a narrow synthetic task, not language pretraining.

Default: 1024 updates per stage, batch 8, AdamW LR 3e-4, clipping 1.0, gate every 128 updates. G1+ have 50% new examples, 50% replay sampled across prior lessons. Fixed deterministic schedule per stage, shared with control. No exam used in selection. All gates evaluate current and older dev sets. G0 requires >=50% aggregate dev (not a mastery claim). Later stages require >=50% current dev AND strictly more correct new-dev answers than the pre-growth model AND no lost previously-correct prior-dev prompts. `--max-losses` relaxes the last rule explicitly; do not change it mid-run. Best eligible checkpoint chosen by new score, fewer losses, more recovered old answers, then earliest tie. Training always spends the configured stage budget; the selected checkpoint may be earlier. If no eligible candidate or consolidation parity fails, no new checkpoint is committed, and growth stops. Last committed selected.pt remains available. No automatic retry or width expansion in this pilot. OOM in a growth/control stage is recorded and ends that arm; incomplete stage is not used as a matched budget. `--resume` after recorded OOM does not retry it. Nonfinite/parity exceptions stop with the last committed checkpoint intact.

Before growth and consolidation compare all current/prior dev prompt logits (max absolute difference <=1e-6, all argmax equal), and greedy validation predictions including EOS. Reference logits reside on CPU instead of keeping a duplicate GPU model. Record transition and train/eval CUDA allocated/reserved peaks separately. The fixed-rank control starts at the highest completed attempted growth rank, all factors active, same schedule and stage budgets; select best eligible, otherwise best unconstrained and continue. Both arms reset AdamW each stage. Control can have a larger rank than the last accepted generation if growth rejected the last candidate. Control differs in parameterization (one factor branch vs sum) and initialization, so not an isolated comparison of freezing alone. Exam runs after both arms lock their selections. Candidate and selected (if committed) predictions saved for all prior/current exams. Exact greedy, EOS required.

## PowerShell (from TRIL-Nexus)

Use the already working PyTorch environment (or Nexus .venv if PyTorch installed there).

```powershell
& "F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe" .\nexus003.py --device cuda --audit-only
& "F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe" -m unittest discover -s tests -v
& "F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe" .\nexus003.py --device cuda --run .\runs\NEXUS-003
& "F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe" .\nexus003.py --resume --run .\runs\NEXUS-003
```

Atomic `resume.pt` overwritten at each gate; includes active model, optimizer, RNG, counters, best and fallback candidates. Resume restores saved configuration; same source hashes, environment and dataset required. `--stop-after 128` can test planned interruption (omit on resume). `selected.pt` is a committed model snapshot, packed for growth, and `candidate.pt` is the diagnostic pre-consolidation checkpoint. These are local files. Keep them if continuing development. The report ZIP contains JSONs, predictions, source, hashes; no actual weights. Send `runs/NEXUS-003_report_<timestamp>_<suffix>.zip`. Reserve at least 8 GB disk for control, candidate and atomic checkpoint files. Do not delete earlier runs when extracting.

`--small --device cpu` is a small test configuration (width 64, two blocks, rank 8 increments). `--generations` accepts 1–4. The project is not yet a self-growing production model; this pilot establishes the mechanism and measures its limitations.
