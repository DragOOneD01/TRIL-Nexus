# NEXUS-091R4 — Operation Discrimination & Semantic Completeness

## What was measured

Phase A is stored in runs/phase-a-v1/phase-a.json. The R3 selected checkpoint scored 0/6 on development transitions even under teacher forcing. In the six development compositions, the decoder chose EOS at the second operation, with median probability 0.9202 at that boundary. The R3 terminal checkpoint still scored 0/6 on transition operation identity and ended early on 5/6 compositions. The training input fit within 24 tokens, and the complete formal targets including EOS fit within 15 tokens. Init, add, sub, current and initial are distinct ordered targets. The audit found no deterministic truncation, mask or omitted-label defect. It recorded mixed forward/reverse gradient alignment, with some negative component measurements and several near zero or positive. This limited sample does not isolate gradient interference as a cause.

The original R3 B sampler showed only 18 transitions in 256 instances. R4 uses the same archived 2,014 certified lessons and the same shuffled exposure for all three arms. It keeps two work examples per update and restores the original AdamW state at a learning rate of 0.0003. The control's batched objective matched the original loss to within 2.98e-8 on the parity probe. B adds training-only operation and role weighting of 0.30 and 0.20. C adds later-operation coverage and EOS penalties of 0.35 and 0.25 at verified nonterminal boundaries. A, B and C retain the existing Academy/R9 architecture, with no new classifier. The selected artifacts for matched-v1 and pilot-v1 have identical hashes under the same seed. This reproduces the first seed. Confirmation with another seed remains unmeasured.

The study preserves the original 010/087 memory, native typed role binding, Frontier verification, 090R3 recovery and evidence handling. R9's existing operation logits and pointer head supply auxiliary supervision directly. The historical recurrent Soft Feedback and native binding remain available for reconsideration. They supply no new externally verified role labels for this controlled comparison.

## Saved development results

All three arms completed 1,024 additional updates. Each saw 2,048 examples and 43,453 target tokens, including 522 transition examples. The matched-v1 run recorded 250.61 seconds overall, with 257,048,064 bytes allocated at the Torch CUDA peak and a peak process working set of 1,058,541,568 bytes. Gradient norms and each scheduled checkpoint are saved.

| Arm and development-selected step | Declarations | Transitions | Standalone questions | Compositions | Objectives recalled | Composition early EOS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A at +256 | 6/6 | 3/6 | 6/6 | 0/6 | 12/12 | 0/6 |
| B at +256 | 6/6 | 3/6 | 6/6 | 0/6 | 12/12 | 0/6 |
| C at +512 | 6/6 | 3/6 | 6/6 | 0/6 | 12/12 | 0/6 |

At +128, transitions were 1/6, 2/6 and 2/6 in A, B and C. C already recalled all six compositional objectives and stopped early in zero cases. At the same stage, A stopped early in two and B in three. The advantage disappeared by +256. At selected checkpoints all three arms gave 15/24 exact readings and 12/24 exact reverse readings. The dominant remaining composition failure is an internal operation substitution. For example, the expected init, init, current became init, add, current. The study corpus mainly teaches declaration, transition and objective sequences. The development compositions require a second independent declaration, so the results expose a transfer gap even after sequence termination improves.

## Conclusions available before the cold exam

1. The extended control improved transitions and objective recall over R3. More updates and changed exposure both occurred across versions, so the evidence does not isolate undertraining as the sole cause.
2. Explicit operation weighting had an early gain on transitions. It showed no persistent advantage over the matched control.
3. Coverage weighting removed early EOS sooner. All arms later stopped early in zero development compositions, and all still failed exact compositional semantics.
4. Development shows transfer to separate lexical forms for declarations and questions. A cold reserved partition and route-separated evaluation are prepared. Broader independent human-authored generalization is unverified.
5. Post-training Frontier access and the five retention suites are prepared for the owner-run examination. This report does not count them as passed in R4.
6. Development alone does not establish improved communication without the historical fallback. The cold run separates raw learner, typed learner-to-Frontier execution, historical interpretation and integrated fallback. Prior warehouse and apple exchanges remain labelled regressions.
7. Type discrimination and composition merit bounded follow-up on the existing corpus. Scaling corpus size is unsupported by these matched development results.

The initial diagnostic and training processes were launched before the final owner-only execution rule in the repository instructions was read. Their artifacts are preserved. The cold examination, any additional seed and interaction are owner-run. No new teacher request or curriculum generation was made.

## Owner command for cold examination and combined archive

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-091R4\finish091r4.py --device cuda --fit-dir .\NEXUS-091R4\runs\pilot-v1 --out .\NEXUS-091R4\runs\pilot-v1-cold
~~~

The same command runs the new process and exports NEXUS-091R4_source_results.zip inside the cold run folder. The archive includes Phase A, selected metrics, all saved training checkpoints via the original run archive, post-training results and source.

## Owner interactive command

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-091R4\run.py --mode interactive --device cuda --checkpoint .\NEXUS-091R4\runs\pilot-v1\A\step-0256.pt --out .\NEXUS-091R4\runs\contact-v2
~~~

Arm A wins the predeclared tie by ordering. This is diagnostic, with the historical interpreter and Frontier authority preserved. If the cold results establish a meaningful auxiliary advantage, confirm it with an additional seed before a strong architectural claim. The training entry point accepts --seed 91442 and fresh output paths.
