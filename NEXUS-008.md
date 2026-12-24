# NEXUS-008 — Autonomous Neural Recovery (v0.8.0)

## Hypothesis
An independent learned local-transition verifier, combined with explicit rollback and bounded repair, can detect and repair committed incorrect intermediate decisions while preserving correct ones. Compare with simple HLR self-agreement, unconditional restart, and a standalone verifier. Do not equate oracle coverage or fault tolerance with general autonomous reasoning.

## Protocol
- Freeze NEXUS-007 REPLAY (exact SHA256 from the uploaded 007 report). The source package and checkpoint are not modified. A new 27,761-parameter verifier (R5 architecture, newly trained) learns binary validity of individual directed transitions; both directions, including symbols with no valid continuation. HLR is not trained. Train and calibration labels derive from the graph; no expected trace or corruption index is passed to the recovery policy.
- Graphs are functional in both directions (in/out-degree <=1); chains, cycles, and independent distractor components. Train/Dev depths 1,2,3. Exam depths 1,2,3,4,6,8,12,15. Both directions; Dev/Exam two presentation orders. Graph-level split and exact historical exclusion (23,858 graphs reconstructed through 007). Vocabulary A-P; requested depth is public. HLR candidate vocabulary restricted to A-P.
- Initial trajectory: HLR greedy discrete feedback. Clean or one/two committed replacements (capped by depth), sampled using a seed of public context; each replaces the current predicted symbol with another symbol, then feeds the committed symbol to the next hop. The intervention need not be incorrect relative to gold if the original prediction was wrong; report actual errors separately. Recovery is never given the intervention location.
- Seven policies: accept; unconditional restart; self-agreement audit+rollback; verifier-only audit (abstain on failure); learned audit+rollback with HLR top-1; learned audit+rollback with HLR top-4 reranking; standalone verifier (all 16 candidates, starts from original query). The learned audit finds the first rejected step and preserves its prefix. Repair recomputes only the suffix. If no candidate passes verification or budget is exhausted, abstain. No truth label in the policy.
- Budgets 0,2,4,8,15 additional proposal steps; accept and audit-only use budget 0. There are 81 policy/mode/budget combinations. Separate logical HLR calls and verifier candidate scores. All initial traces consume the same number of proposal steps per task. The benchmark precomputes all local HLR and verifier scores, shared across policies. Cache building is measured separately; logical calls are NOT measured speedups or online executions. The recovery policy is hand-designed, not learned end-to-end.
- Verifier training: 1024 AdamW updates, batch 64, lr .002; BCE with positive weight 15. Checkpoint and threshold chosen solely from Dev local transition balanced accuracy (tie-break fewer false positives). No exam feedback.
- Metrics by mode, policy, budget, depth, direction, family and ID/OOD: final accuracy, full path accuracy, actual wrong-to-right, correct-to-noncorrect (includes abstention), false reject, first error localization, unresolved errors, abstentions, logical proposal/verification costs. Initial path vs final-answer metrics are separate because paths can reconverge.
- Acceptance: compare to the HLR clean and corrupted baselines; require recovery of actual wrong paths, zero clean-path regression if possible, no unsupported answer on exhausted budget. Neural verifier must beat self-agreement/restart and justify its cost. If standalone matches/exceeds it, no special advantage from the hybrid is demonstrated. No automatic promotion.

## Run (PowerShell; one command per physical line)
```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py .\nexus008.py --device cuda --audit-only
& $py -m unittest discover -s tests -p test_nexus008.py -v
& $py .\nexus008.py --device cuda --run .\runs\NEXUS-008
& $py .\nexus008.py --device cuda --run .\runs\NEXUS-008 --resume
```
Default checkpoint root `runs` and path `NEXUS-007/replay/selected.pt`. Audit uses random weights. `--small` uses random small HLR and is not a cognitive result. Resume requires the original configuration. Report contains manifest, verifier training/calibration, per-mode metrics, full per-case JSONL, source hashes and source snapshot; no model weights.

## Limits
Synthetic unambiguous local transitions, known hop count, restricted vocabulary, one training/exploration seed. No arbitrary branching recovery, no autonomous stopping depth, no natural-language evaluation, no learned rollback policy. Existing 007 checkpoint is frozen; prior modules are not retrained or re-examined here. Full CUDA experiment requires the user's trained checkpoint.
