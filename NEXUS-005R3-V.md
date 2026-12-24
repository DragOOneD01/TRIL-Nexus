# NEXUS-005R3-V — Replication & Latent Recovery Validation

Version 0.5.4. Independent validation of R3, not a new architecture or an SNI implementation. All 44 upstream files unchanged. Uses unmodified R3 phase and HLR architecture.

## Protocol
Default two new seeds 7 and 2027, each training paired Segmented and HLR arms from identical initial tensors and matched stream: 1024 AdamW updates, batch 6, LR 3e-4, validation every 128 updates. Same original mastery gate (all categories and all-six group accuracy >=90%, two consecutive passes). All selections Dev-only. If HLR passes, clean and 25% randomly corrupted refinement arms each receive 256 updates from its selected checkpoint. Fresh seeds, not continuation from seed 42. A common fresh standard exam has 64 groups / 384 prompts. `--hlr-only` omits Segmented controls explicitly, saving time but weakening comparison. No use of exam in training or selection.

The original report's source hashes (26), Dev/Exam hashes and checkpoint hashes are preserved in `nexus005r3v_reference.json`. The generator reconstructs the original R3 training/refinement graphs and checks the original Dev/Exam hashes. The union of these and earlier recorded excluded hashes is 4912 graph hashes. Train/Dev/Exam use the original semantic graph split; no overlap between splits. Historical exclusion does not claim to include every earlier experiment's train graphs. Common fresh exam and stress graphs do not overlap one another or the original R3 data. Distinct seeds may share some training graphs with each other. No novel-language or unseen-symbol claim.

## Stress test
12 independent graphs per size 2–8, 84 graphs, 840 queries: each source in both the original and reversed order. All edges are disjoint pairs over A–P. R3 training has at most 4 relations per prompt; 5–8 are out-of-distribution slot counts. These are one-hop retrieval tasks, NOT multistep reasoning. Report accuracy and complete graph/all-query accuracy separately per size; preserve individual predictions. Compare across models on the same questions. Random-destination baseline = 1/n. Graphs, not paired prompts, are independent units for uncertainty.

HLR evaluation conditions: clean; wrong (uniformly choose one non-target slot and replace the coarse read, every case deliberately wrong); coarse_zero (replace coarse vector with zeros); fine_uniform (force the second read to uniform attention); uniform_both. Wrong injection uses target index solely to choose an incorrect intervention in evaluation; clean inference does not access labels. Fine alignment and original coarse alignment recorded. In wrong condition, recorded coarse weights are the pre-injection weights, not the injected slot. All conditions use identical stress questions; wrong slot selection independent of eval batch size. Ablations are interventions on trained HLR, not trained matched single-read architectures. A high coarse_zero score suggests coarse information is dispensable under that perturbation; it does not prove a general mechanism of error detection. Evaluate recovery by size and compare clean/corrupt refinement arms. The wrong condition is stronger than R3's random injection, which could accidentally select the correct relation.

Replication criterion: both new seeds achieve mastery and fresh standard exam passes R3's gate. Independently inspect >=90% accuracy by size under clean and wrong conditions; report complete graph accuracy too. No claim of robustness until actual results. Not a statistical proof from only three seeds. Neither reasoning chains nor natural language nor L0–L2 retention tested.

## PowerShell from TRIL-Nexus
Use same environment as previous experiments. Original reference path defaults to `runs/NEXUS-005R3` and requires all three original selected.pt files with exact hashes. Original checkpoint files are read-only and not included in this archive. If you have moved the previous run, use `--reference-run` with its actual path. If original checkpoints are unavailable use `--no-reference`; new seeds still run. `--reference-only` tests only original models on the fresh exams (different output folder required for later full run). `--small` is CPU smoke config and omits reference automatically.

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py .\nexus005r3v.py --device cuda --audit-only
& $py -m unittest discover -s tests -p test_nexus005r3v.py -v
& $py .\nexus005r3v.py --device cuda --run .\runs\NEXUS-005R3-V
& $py .\nexus005r3v.py --resume --run .\runs\NEXUS-005R3-V
```

Optional reference-only run:
```powershell
& $py .\nexus005r3v.py --device cuda --reference-only --run .\runs\NEXUS-005R3-V-REF
```

Reserve several GB of disk for local weights and atomic optimizer checkpoints. Training and evaluation are sequential. --stop-after N pauses at next matching validation gate; omit on resume. Source/data/device config hashes and existing checkpoint hashes checked on resume. Exceptions stop execution; previous completed checkpoints remain. Report ZIP contains JSONs and sources, not weights. Send `NEXUS-005R3-V_report_<timestamp>_<suffix>.zip`. Preserve local `selected.pt` files.
