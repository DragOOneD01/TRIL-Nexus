# NEXUS-005 — Neural Pyramid 4–2–1

Version 0.5.0. Independent topology experiment, initialized from scratch; no external model or existing checkpoint is modified. NEXUS-003 growth, NEXUS-004 recurrence and existing source files remain unchanged. No consolidation or recurrent passes in this experiment.

## Architecture
Both arms: byte vocabulary 260, width 1024, 16 heads, context 1024, 8 physical binary-factorized blocks, rank 128, MLP width 4096, 18,335,776 trainable parameters. Identical initial tensors, matched minibatch stream, AdamW settings, update counts and token counts. Binary forward with FP32 master factors and straight-through gradients as in G0 of NEXUS-003.

Sequential: B0 -> B1 -> B2 -> B3 -> B4 -> B5 -> B6 -> B7.
Pyramid: B0 stem; B1–B4 consume the stem independently; B5 consumes mean(B1,B2), B6 consumes mean(B3,B4); B7 consumes mean(B5,B6). Final norm and tied token head. Eight block calls in both arms, longest path four vs eight. Branches have full causal prefix access, not partitioned token windows. Their specialization is a hypothesis, not enforced or demonstrated. Branch execution is sequential on the same GPU in this implementation, not separate CUDA streams. No routing, branch pruning, adaptive inference or Latent Link active. Arithmetic mean fusion has no learned parameters. Identical nominal block workload does not establish identical runtime or exact FLOPs. The comparison isolates this topology as a bundle (branching, fusion and shorter serial path), not those effects individually.

## School
Four fixed stages (1, 2, 4, 8 directed hops). Each graph has a chain of n+1 edges and a disconnected two-edge distractor chain; random start offset 0 or 1, shuffled edges; target can be internal or terminal. 300 unique training graphs, 12 dev graphs and 32 exam graphs per depth. Graph edge sets are disjoint between splits; each dev/exam graph has both canonical and unseen wording, hence paired rather than independent cases. All training graph prompts use the canonical form; the original copy/position school retains its original holdouts. Total train/dev/exam prompts: 2400/208/416. Gold computed by following actual directed edges. No exam used in training or selection. Fresh synthetic school, not directly score-comparable to NEXUS-004. Unseen wording may be harder because it is not trained; canonical graph holdout is the primary relation diagnostic.

Default 384 updates per stage (1536 per arm), batch 4, LR 3e-4. Stage 1: 75% current hop, 25% foundation; later: 50% current hop, 25% earlier hop depths, 25% foundation. Stages advance by budget, not mastery; a zero score at an earlier level remains visible and invalidates claims of mastery. Same deterministic stream hash checked across arms. All stages evaluated on current and earlier Dev plus foundation. Both final checkpoints fixed before exam. No test-time answer hints or forced alphabet; exact greedy byte + EOS. Teacher-forced first answer byte, teacher-forced EOS, greedy first byte, termination, target NLL and full predictions also reported to diagnose the collapse seen in 004. Teacher-forced EOS sees the true answer byte and is diagnostic only. Paired cross-arm improvements/regressions are comparative, not self-correction. One seed is exploratory.

## PowerShell
From TRIL-Nexus after extracting over prior source (do not delete runs):

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py .\nexus005.py --device cuda --audit-only
& $py -m unittest discover -s tests -p test_nexus005.py -v
& $py .\nexus005.py --device cuda --run .\runs\NEXUS-005
```

Resume: `& $py .\nexus005.py --resume --run .\runs\NEXUS-005`.
Optional shorter run: `--stage-steps 256 --eval-every 256` on a fresh directory, not mixed with default. `--small --device cpu` is a mechanical test configuration. `--stop-after 384` tests interruption at a checkpoint boundary; remove it on resume. Source, data, config and environment checked on resume. Keep at least 2 GB free for atomic checkpoints. `resume.pt` overwritten at gates; `selected.pt` is the final fixed checkpoint. CUDA OOM is reported; completed arms remain intact. JSON report includes measured PyTorch allocator peaks, elapsed time including Dev, paired metrics and source hashes; allocator reserved memory can include cached allocations from earlier work and does not equal total device usage. No weights in report. Send `NEXUS-005_report_<timestamp>_<suffix>.zip`.
