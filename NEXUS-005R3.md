# NEXUS-005R3 — Hierarchical Latent Representation

Version 0.5.3. Independent L3 binding diagnostic, inspired by hierarchical representation rather than reproduction of NCM. All earlier source files unchanged. No external weights, symbolic inference solver, gold-derived slot selection, learned tokenizer or VQ-VAE.

## Design
Five matched core arms start from the exact same binary factorized GrowthNexus weights (fresh, no foundation checkpoint). Each has 8 physical blocks, width 1024, 16 heads, MLP width 4096, context 1024, rank 128, vocabulary 260, 18,335,776 trainable parameters. Every arm predicts a single symbol by full-vocabulary cross-entropy, using argmax over all 260 logits. Unlike R2 this is classification, not autoregressive answer/EOS generation. No alphabet masking. This isolates the binding question, but scores are not directly comparable with R2; no L0–L2 retention or text generation claim.

- raw_tagged: original R2 canonical prompt with neutral numeric prefix, query last.
- raw_simple: same prompt minus numeric prefix, query last.
- raw_query_first: no numeric prefix, query first.
- segmented: relation boundaries and query supplied by task generator. Two shared blocks independently encode each `R:A>B` relation and a role-tagged `Q:A` query; six remaining causal blocks integrate latent slots. Padded relation slots are masked. No answer index is provided.
- hierarchical: same local encoder. First cosine-similarity soft read from all relation slots, using query latent (scale sqrt(width)); two blocks refine query with coarse read, then second soft read of original slots; last four blocks decode fine read and refined query. No explicit equality comparison of input symbols, no attention target supervision, no extra trainable projections. All eight blocks used, local encoder reused per slot. Permutation invariance of the clean HLR architecture is by construction (not evidence of learned invariance). The two structured arms differ in topology, not simply presence of one attention layer. Segmentation is an externally supplied inductive bias, not autonomous abstraction.

## Data and budget
R2 six-query contrastive group design (two base queries, two permutations, added distractor, edited relation); each update uses one six-row group, no replay. Same semantic streams, 1024 updates per arm by default; exact graph splits via previous generator's hash partition. Excludes 826 graph hashes from R1/R2 validation/exam. New seed offset for dev/exam sampling. Individual edges/symbols may recur, graph splits exclude complete edge sets, not all subgraphs. 32 Dev groups (192 prompts), 64 Exam groups (384 prompts). All arms train fixed budgets, same AdamW LR 3e-4; evaluation every 128 updates. Select by Dev gate, then number of full groups correct, then overall correct; earliest exact tie. Mastery requires >=90% per intervention category AND >=90% complete groups, on two consecutive gates. No exam used for selection. Single seed; equal updates/parameters/examples, not FLOPs or token counts. No test of paraphrase generalization in this narrow diagnostic.

## Ablation and perturbation
HLR exam includes uniform-read ablation (both soft reads replaced with uniform weights; same checkpoint). Attention alignment to the queried edge is measured offline only, including coarse/fine transitions; alignment is not proof of causal reasoning. If and only if HLR reaches two mastery gates, run two additional 256-update arms from the selected HLR weights with fresh optimizers and matched new training stream. One clean, one with a 25% chance per example of replacing coarse read with a uniformly sampled observed relation latent; may accidentally select correct edge. Fine read still has all original slots and query. Both refinement checkpoints selected on clean Dev. Clean, uniform and random coarse-replacement exam results, including accuracy on wrong-injection subset and paired changes vs clean. If not mastered, skip corruption/refinement. No oracle used to choose injection. Fine read need not be the only information path; no claim that recovery is autonomous error detection. Corruption path is different from real-world reasoning errors.

## PowerShell (from TRIL-Nexus)

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py .\nexus005r3.py --device cuda --audit-only
& $py -m unittest discover -s tests -p test_nexus005r3.py -v
& $py .\nexus005r3.py --device cuda --run .\runs\NEXUS-005R3
& $py .\nexus005r3.py --resume --run .\runs\NEXUS-005R3
```

Atomic resume at each evaluation, including optimizer and best checkpoint. `--stop-after 128` pauses each active arm at next gate, omit on resume. Completed arms reused after checkpoint SHA256 check. `--small --device cpu --steps 2 --eval-every 1 --dev-groups 2 --exam-groups 2` mechanical smoke only. `--refine-steps 0` disables additional training, not the conditional corruption diagnostic. Keep checkpoints on disk; report only JSON + sources, no weights. Reserve several GB for checkpoints. OOM in one arm is recorded and other arms continue; no performance guarantee on Pascal. Resume uses original manifest and source hashes; do not change configuration in an existing run. Report `NEXUS-005R3_report_<timestamp>_<suffix>.zip`.
