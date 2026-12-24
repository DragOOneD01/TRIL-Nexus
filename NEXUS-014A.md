# NEXUS-014 — TRIL Academy / 014A Semantic Placement Examination

Version 0.14.0. Read-only placement, not an education stage or promotion. The next
stage starts at the earliest missing or weak prerequisite, not at a WordNet
classification score. No architecture changes or newly allocated trainable
parameters. All earlier source files and runs remain unchanged.

## Run (from TRIL-Nexus)

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py .\nexus014a.py --device cpu --audit-only
& $py .\nexus014a.py --device cuda --run .\runs\NEXUS-014A
```

Full run requires the previous NEXUS-013DA/R1/R2/R3/R4 run directories or
hash-verified report ZIPs, the local 013DA WordNet archive, the four exact 009
core checkpoints and the 011 factorized parser with its manifest/training hash.
By default source discovery starts at `runs`: a local run with summary.json
is preferred; otherwise recursively search for a unique matching ZIP (identical
copies deduplicated by SHA-256). `--reports PATH` changes the discovery root.
Use `--013dar1-report PATH` etc. to disambiguate. Use `--wordnet PATH` if needed.
No network, no automatic training, no overwrite of an existing output run.

Report-only diagnostic mode explicitly skips fresh neural graph execution and
the 011 parser/core; it does not silently substitute exact graph solving:

```powershell
& $py .\nexus014a.py --device cpu --reports .\runs --reports-only --run .\runs\NEXUS-014A-REPORTS
```

## Class sequence

0 placement/retention, 1 lexical grounding, 2 conceptual properties, 3 semantic
association, 4 relational understanding, 5 grammatical grounding, 6 contextual
understanding, 7 compositional language, 8 autonomous vocabulary acquisition,
9 reading comprehension, 10 language generation. Each class records measured
probes and missing interfaces. NOT_TESTED and PARTIAL are not mastery. The
first class needing work is reported; no class is promoted by this program.
Later class curricula must train only on Train, select only on Dev, and use
an untouched Exam with held-out examples/groups, individual retention and
counterfactual pair metrics. Placement examples must not be used as a blind
final exam. Generalization and memory readout must be distinguished. The
reference checkpoint stays immutable; future candidates can be plastic.

## Evidence and comparisons

- Primary: real R1 composition checkpoint, without category labels supplied by
  teacher memory; compare R2 without and with its original teacher memory.
- R1 and R2 repeat the complete 4480-item historical foundation examination.
- Teacher-authored controlled probes (known anchors, short descriptions, triple
  focus/negation/composition, ambiguous contexts and nonce names). Same-token
  reversal pairs are scored jointly, not merely by average accuracy. Exact
  text overlap against loaded curricula is reported; these are not guaranteed
  unseen concepts or a blind corpus. Teacher memory may make lexical-category
  classification trivial; the memory-free primary is therefore essential.
- Parameter-free cosine readout of native semantic head: description to one of
  eight known names from the same category, and synonym/contrast rankings.
  The candidate list is supplied as part of the task. This probes the geometry
  of the existing encoder, not a trained concept identity or antonym decoder.
- R4 cached evidence is replayed only on the identical historical R4 text,
  verifying exact predictions. Never considered a fresh natural exam.
- Full mode reconstructs the original training-only labelled lexical memory
  and public WordNet graph. Actual HLR/Frontier checkpoints supply bounded
  R4 adaptive verification; no gold target synset ID or class enters inference.
  R4's selective policy remains unchanged, even if it abstains on every case.
- Full mode reuses 011 factorized parser and its controlled roster/segmentation
  contract; runs 010 exact episode retrieval and 008 recovery/006 adaptive
  reasoning through the existing 011 pipeline on new controlled graphs.
  This is not a general language parser or semantic memory key learner.
- Neural Cartography uses actual R8 hooks, CKA, effective rank and class-centered
  coactivation. Associations are descriptive, not causal findings. No permanent
  inhibition, no neuron selection for training.

## Reuse decisions

R3 PASS+ADVANTAGE; R4 ADVANTAGE+EFFICIENCY but failed education. R1 is the
predeclared foundational checkpoint, R2/R4 remain evidence comparators. R3
weights were used in R4 initialization historically; R3 itself is not separately
run in this stage. R8 instrumentation is useful for diagnosis, not a proven
accuracy improvement. 009/011 and 010/008/006 reuse is actual in full mode only.
REPLAY and exact ACL rollback are preserved for later controlled education;
ALI remains a diagnostic candidate. JEPA, NCM, ALI/ACL learning policies and
Homeostasis were not proven superior and are not defaults. SNI and PNGC remain
available, not enabled. 012 investigation and 013A external acquisition remain
available for relevant later tasks; no claim of automatic transfer.

Outputs: summary.json, class_plan.json, placement_predictions.json,
identity_association.json, historical_retention.json, cartography.json,
manifest.json, and (full mode) graph_evidence.json, controlled_parser.json,
controlled_cognitive_pipeline.json. `execution_pass` means the diagnostic ran,
not that the model passed an educational class. `promotion_authorized` is false.
