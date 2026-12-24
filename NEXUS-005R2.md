# NEXUS-005R2 — Contextual Binding & Discrimination

Version 0.5.2. Independent L3 intervention study, based on the NEXUS-005R sources. All existing files are unchanged. The previous report established that all three arms mastered L0–L2 and failed L3; this pilot tests whether training signal, not a new architecture, can resolve the bottleneck.

## Protocol

A single sequential binary rank-128 model (width 1024, 8 blocks, 16 heads, MLP width 4096, context 1024) is educated through L0–L2 from scratch. No pre-trained or external weights. The previous report contains no clean L2 weights, and its final checkpoints were trained on L3, so we do not use them. Use the same 005R foundation curriculum, seed and default 48 Dev cases/lesson. Require two consecutive evaluations with >=90% on every reached lesson; each lesson has <=768 updates. If the foundation fails, no intervention arms run. This foundation is shared, not trained independently three times.

Each intervention starts from exactly the same accepted foundation weights with a fresh AdamW optimizer. All use 1536 updates, batch 8, LR 3e-4, clipping 1.0, gate every 128 updates. Every batch contains six binding questions and two replay examples (L0–L2). The same deterministic stream, including order and replay, is used by all arms; hash recorded. Per-group cross-entropy uses equal per-example weighting. These are matched examples/updates, not exactly matched target tokens or compute. No curriculum beyond L3 in this pilot. Run the fixed budget even if a model passes early; record first mastery and final two-gate status. Final checkpoint, not best retrospective test score, is evaluated.

- conventional: ordinary answer + EOS cross-entropy on the matched grouped stream. This is not a replay of the exact old 005R stream, so use the paired arms here for attribution.
- contrastive: same cross-entropy + 0.5 times mean margin-ranking loss (margin 1.0 logit units) against all other destinations present in each graph. Negative identities are training annotations, never an inference mask. This tests hard-negative supervision, not a general contrastive embedding objective.
- explicit: same input, target `A>B;B` rather than `B` for an L3 query of A. The generated relevant edge precedes the final answer. Replay still uses ordinary single-symbol output. Full sequence is generated greedily without gold evidence. Score final correctness, evidence correctness, and joint correctness separately. Malformed strings or missing EOS fail. The additional supervision and target length differ, so this is not an isolated architecture or compute comparison; correct evidence is not proof of causal reasoning.

## Matched groups

Each group has a graph of two or three disconnected directed edges with unique symbols from A–P. Two distinct sources are queried in the same graph; both are queried after rotation of edge order; first query is repeated with an added independent distractor; first query is repeated with the relevant edge's destination edited. All underlying graphs (base, added, edited) must belong to the same semantic hash split used by 005R. Training is generated continuously; assessment groups have unique underlying graphs across groups. Exclude 538 graph hashes from prior 005R Dev/Exam predictions for the new L3 generator. The foundation Dev is intentionally the prior curriculum Dev; its fresh-seed retention exam can contain previously assessed atomic symbols/graphs. Novel-form exam is a paired wording-transfer diagnostic using the same new L3 exam facts, not an independent extra sample. No new L3 Dev/Exam prompts or labels used to update weights.

Default: 32 Dev groups (192 questions); 64 new L3 Exam groups (384 canonical + 384 alternate wording). Dev retention 144 questions; Exam retention 192 questions. Gate requires >=90% for each of four L3 intervention categories, >=90% all-six-correct groups, >=90% for each previous lesson, and (explicit arm) >=90% joint evidence-and-final correctness for each category. Two consecutive gates required. This is intentionally stricter than a pooled 90% accuracy threshold. Novel wording is not used for mastery gating.

Report query-switch correctness, permutation correctness/invariance, distractor preservation, counterfactual edit correctness, full group correctness, well-formed predictions, destination selection, empirical uniform-destination baseline, training peak CUDA allocated/reserved bytes, elapsed time, losses, token counts, hashes, and exact predictions. Exam is locked until the training phases complete. One seed and a narrow synthetic skill are insufficient for a general intelligence claim. A lack of improvement does not isolate a unique cause of the bottleneck.

## PowerShell (from TRIL-Nexus)

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py .\nexus005r2.py --device cuda --audit-only
& $py -m unittest discover -s tests -p test_nexus005r2.py -v
& $py .\nexus005r2.py --device cuda --run .\runs\NEXUS-005R2
& $py .\nexus005r2.py --resume --run .\runs\NEXUS-005R2
```

Do not change settings mid-run. Resume uses saved manifest, dataset/source hashes, torch version and GPU name. `--stop-after 128` requests pause at a gate (omit on resume). `--small --device cpu` is only a smoke configuration. Keep local `selected.pt` files and reserve several GB for atomic checkpoints. Report ZIP contains JSONs and sources, not weights. Send `NEXUS-005R2_report_<timestamp>_<suffix>.zip`. If a phase OOMs, its error is reported; unfinished phases can be retried on resume from the latest complete gate. No native binary GEMM or CUDA speedup claimed.
