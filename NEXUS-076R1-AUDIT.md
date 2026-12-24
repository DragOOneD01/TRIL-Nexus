# NEXUS-076R1 competency and acquisition audit

The integrated parent is 015IR3 run 1797421359369708400 with 021R1 run 1797440035396950500. 075R3 run 1797693272612126400 is the inventory integration. E1 candidate 1797693895415101000 is a failed language experiment, not a parent for native weights. The R1 run manifest records exact native input identities from Runtime, the actual E1 checkpoint hash, and the audit source files.

| Competence and artifact | Original inputs and outputs | Original learning and potential participation |
|---|---|---|
| 005R6, nexus005r6.py, runs/NEXUS-005R6/soft_corrupt/selected.pt | Directed relation edges, symbol query, direction and hop count → recurrent symbol distributions | Hop targets, noisy retrieval and soft expected token embedding reinjected into the next query. Reuse for verified symbolic relations and continuous state updates. Its original weights never learned English tokens. |
| 005R7, nexus005r7.py, runs/NEXUS-005R7/frontier_deep/selected.pt | Graph and start/goal → Frontier features and distance evidence | Supervised graph targets and hierarchical read; loaded as the 009 head. With the 006 controller it supplies native reachability decisions for bounded cognitive contracts. |
| 007, nexus007.py, runs/NEXUS-007/replay/selected.pt | Typed edges, relation and direction → next symbol logits | Typed supervision with protected replay and distillation. Reuse for independently grounded relation paths, without assigning English meaning to synthetic edge types. |
| 008, nexus008.py, runs/NEXUS-008/verifier.pt | Functional graph, current node and candidate next node → learned edge-validity scores | Supervised valid/invalid edge training and calibrated rejection. Test a proposed transition against independently grounded relations, not against a graph constructed from that same proposal. |
| 009, nexus009.py, runs/NEXUS-009/summary.json | Typed graph, operations, committed trace and route goal → repaired trajectory and route status | Combines frozen 007, 008, 005R7 and 006. Reuses verification, rollback, bounded proposals and replanning. An adapter must supply actual native operations and evidence. |
| 010, nexus010.py, runs/NEXUS-010/summary.json | Bipolar cue, versioned typed payload and graph → ranked/exact record or abstention | No new learned weights in Journal/Index. Uses associative matching and calibrated confidence, plus revisions and deletion. An English cue must have independently established semantic usefulness before retrieval may inform decisions. |
| 015C, nexus015c.py, runs/NEXUS-015C-PROCEDURAL-LEARNING | Public typed graph, demonstrations and query → surviving programs and consensus endpoint | Learns procedural predictions and tests compatibility with observed demonstrations using frozen primitive decisions. Reuse consensus and evidence-driven elimination within a compatible finite hypothesis space. Its historical exhaustive program catalogue is unsuitable for open English candidate products. |
| 015G, nexus015g.py, runs/NEXUS-015G-AUTONOMOUS-ACQUISITION | Bounded formal definitions and expressions → native evaluation, acquired dependencies, execution trace | Imports source definitions on demand and uses HRL for branch selection. Can test consequences of a grounded interpretation. Computation success alone cannot establish that interpretation. |
| 015H, nexus015h.py, runs/NEXUS-015H-CURRICULUM-DISCOVERY/formal_memory.json | Discovered source notations and prior formal memory → new verified formal memory and acquisition trace | Discovers eligible operations, probes current competence, prioritizes dependencies, attempts transactional import and tests readiness before commit. This changes formal memory, not validated weights. |
| 015IR3, nexus015ir3.py, runs/NEXUS-015IR3-GLOBAL-INVESTIGATION | Scoped evidence and independent providers → quarantined or certified records and epistemic result | Uses the 010 journal with provenance and contradiction quarantine, preserving unknown. Reuse scoped ground truth and observations with their original certification. |
| 019R1, nexus019r1.py, runs/NEXUS-019R1-COMPOSITIONAL-CARTOGRAPHY-1797437664941403700 | Factorial donor relation activations → estimated unobserved relation activation and trajectory comparison | Frozen R6 activation arithmetic, no training or natural language mapping. Use held-out relation geometry as a separate transfer diagnostic. |
| 021R1, nexus021r1.py, runs/NEXUS-021R1-AUTONOMOUS-COMPOSITION-1797440035396950500 | Typed capability contracts, public state and goal → neural route scores and selected capability | Frozen Frontier routes over a graph of preconditions and effects. Suitable for choosing evidence gathering, verification and revision operators. The host still declares contract types, admissible evidence and stopping conditions. |
| Academy, nexus071r4r3_growth_grounder.py, runs/NEXUS-071R4R13-ACADEMY/selected.pt | Hashed lexical and orthographic features → contextual activations, token/sentence scores and directed relations | Learned contextual refinements from curriculum. E1 freezes its weights. Its activation can propose a binding, and its own output is not independent certification of that binding. |

## Mathematical acquisition implications

015H did not learn operators from a pile of result labels. It discovered executable definitions with explicit identities and provenance, probed whether each operation could already run, resolved prerequisites and tested a candidate memory transaction before committing it. A later exam used different operands. 015G supplied execution traces and actual failures. The transferable mechanism is acquisition from independent evidence, commit after verification, scoped recall and explicit uncertainty. English needs compatible independent witnesses, such as a prior certified observation or a second independently grounded demonstration. E1 has no such witness channel during interpretation. Its addition loss is algebraically identical to quantity cross entropy, and its modulo loss is a coarser quantity label. Neither tests interpretation conflicts against independent episode evidence.

## Ordered stop and correction

E1 treats strict group accuracy as both a hard acceptance metric and the minimum term in checkpoint selection. It was zero at every saved development measurement, so selection effectively ranked only the second term, positive execution accuracy. Final training loss was measured on one update batch. Original development and built-in exam vary grammar, entity names and objects together. None isolates a cause. R1 corrects the measurement and the degenerate selection rule on the same optimization trajectory, keeps the original loss for causal comparison and measures its redundancy. R1 also offers a fixed-subset owner-run optimization probe. This is the ordered diagnostic release. Phases C–G are deferred under the task's stop condition pending the measured effect. It contains no claim of cognitive recovery or translated English acquisition.

## Reproduced measurements

The saved E1 candidate scored 909/1390 on studied possession assertions and 12/105 in development. On the built-in exam it scored 3/144 on possession assertions, with 0 fully correct paraphrase groups. E1 counted two invalid bindings as successful rejections. The ownership head classified all 18 negative examples as possession. R1 reports exact binding, explicit non-ownership and invalid output individually. The selected E1 checkpoint came from update 300. The reported batch loss of 0.07756 came from update 600.

On matched diagnostic inputs, the saved model produced 52/64 correct bindings for studied wording, 45/64 when substituting new owner names, 23/64 with new objects, and 20/64 with both substitutions. Using new structures for studied facts, it scored 16/256, with owner accuracy 26/256. These generated controls show sensitivity to wording and vocabulary. The hash-bucket collision counts and representation cosine bands in the report are observational. Establishing causality for 019R1 would require a training ablation.

## Execution

Run the archived-candidate diagnosis without optimizer updates.

```powershell
.\.venv-neural\Scripts\python.exe -B .\nexus076r1.py --device cuda --mode diagnose
```

Run the owner-controlled follow-up with the fixed-subset probe and same-trajectory selector comparison. The first uses at most 80 updates. The second uses the original 600-update budget. Both arms of the selector comparison use identical snapshots from the second experiment. Only the development selector differs. The corrected selector averages end-to-end positive execution, explicit non-ownership and strict group accuracy. Checkpoint agreement is a valid result.

```powershell
.\.venv-neural\Scripts\python.exe -B .\nexus076r1.py --device cuda --mode all
```

Evaluate a separately supplied exam after checkpoint selection.

```powershell
.\.venv-neural\Scripts\python.exe -B .\nexus076r1.py --device cuda --mode exam --candidate '<full path to balanced.pt>' --exam-file '<full path to exam.jsonl>'
```

Each run saves summary.json and report.zip in a new directory under runs/NEXUS-076R1-DIAGNOSIS. Candidate checkpoints are separate from the report archive. The built-in exam remains generated. The report retains P6 and records the limited native probes separately from the English score. No result automatically promotes R1.

