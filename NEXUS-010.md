# NEXUS-010 v0.10.0 — Associative Episodic Memory

## Hypothesis
An external, versioned, content-addressed memory can supply novel graph contexts to the frozen NEXUS-009 cognitive pipeline, with no change to the four trained checkpoint files. This is a first memory experiment, not a natural-language semantic memory or a learned Engram reproduction.

## Design
- CPU-resident journal: immutable revisions per identity, stable 128-dimensional bipolar key, explicit tombstones, latest active version only in each rebuilt index. JSONL persistence and reload. Deleted content is logically excluded, not securely erased from the journal.
- Keys are synthetic, with 32 shared family bits and 96 random identity bits. They are assigned independently of graph content. A cue contains 128, 64 or 32 observed bits. Four conditions: clean (128, 0 flips), partial (64, 0), noisy (64, 6), severe (32, 6).
- Masked dot product is agreement on observed bits; two best similarities and margin. Four retrieval controls: exact, unconditional nearest, calibrated score/margin, and hybrid (exact complete identifiers, calibrated incomplete cues). The protocol defines complete keys as uncorrupted. Threshold grid fitted on separate Dev keys for each capacity and observed-bit count, maximizing known retrieval with zero Dev wrong accepts. No exam thresholds or answers enter the index. False accepts under partial cues are possible.
- Each replica holds 32 distinct queried graph contexts plus filler contexts, 8 queried records with older revisions, 128 logically deleted records, 128 never-stored identifiers. Active capacities 128, 1024, 8192; smaller indices are nested. At maximum size the FP32 key matrix takes 4 MiB, excluding Python objects, journal, temporary scoring tensors, and model resources. Linear exhaustive scan, not ANN. Filler keys unique; filler graph payloads are synthetic and not separately excluded from historical graph hashes.
- The 009 generator produces new target graphs, excluding all prior target graphs including the two 009 exams. No answers stored in memory payloads. Retrieved context plus query operations/start/goal only enters the frozen HLR, verifier, rollback and Frontier/controller pipeline. An oracle-context baseline receives the proper context directly. If memory rejects, pipeline abstains. Unknown/deleted probes evaluate retrieval, not downstream cognitive processing. Known-context probes test clean and one committed injected error for each cue condition.
- Two independent exam replicas, default seed 130201. Pilot seed 130101 was inspected before finalizing hybrid policy; it is not the final exam. 128 question presentations per replica (32 graph groups). 1,152 retrieval probes per replica, 4 policies x 3 capacities = 13,824 retrieval evaluations; 1,280 pipeline evaluations per replica; 30,208 combined records by default. No model fitting. Four original checkpoint hashes verified before and after.

## Fixed gates (largest capacity, each replica)
Exact clean retrieval 100%; hybrid clean 100%; hybrid noisy retrieval >=95%; zero hybrid wrong accepts across all cue conditions; clean integrated joint accuracy >=95% for each perturbation mode; noisy integrated joint accuracy >=90% for each mode. Severe recall is stress-only, but false accepts still fail the strict gate. Joint accuracy requires correct memory identity/revision, full typed trace, and correct distance. Gates are not tuned on final exam.

## Run (PowerShell, from TRIL-Nexus root)
```
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py .\nexus010.py --device cuda --audit-only
& $py -m unittest discover -s tests -p test_nexus010.py -v
& $py .\nexus010.py --device cuda --run .\runs\NEXUS-010
& $py .\nexus010.py --device cuda --run .\runs\NEXUS-010 --resume
```
Same four checkpoints as 009, pinned hashes inherited. `--small` uses random width-64 models for technical validation only. Resume at completed replica boundaries, with configuration and prediction/journal hash checks. `--audit-only` uses random full-size weights. The report ZIP contains manifest, summaries, full prediction and journal JSONL, and source files; it does not contain trained checkpoints.
