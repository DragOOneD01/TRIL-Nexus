# NEXUS-130 design — pair-invariance causal repair

## Question

Does the NEXUS-116R1 `pair_invariance` defect causally affect training
outcomes, or is the model behavior insensitive to it?

## Design

Fresh prepared dev/exam split (excluding prior prepared surfaces); frozen
NEXUS-115 study and source checkpoints; 256 updates default; same initial
source reverse checkpoint, optimizer, losses except the controlled arm
difference; cold exam separate process.

Arms:
- A original buggy invariance on random parse batch;
- B no invariance on matched random parse batch;
- C correct partner invariance on paired batches;
- D deranged partner invariance on the same paired batches as C;
- E no invariance on the same paired batches as C/D.

Matched causal comparisons:
- A vs B: buggy term vs no term under identical random sampling;
- C vs D: correct vs wrong partner pairing under identical paired batch;
- C vs E: correct term vs no term under identical paired batch.

B vs C changes both pairing and batch composition and is interpreted only as
an overall regime contrast.

## Evaluation

- dev selection metrics from the common checkpoint-selection rule;
- fresh cold exam in separate child process;
- parse exact/novel, realization faithful, contract/fidelity, open-lexeme
  probes, gates, checkpoint integrity and historical core unchanged.

No historical files touched; promotion `NONE`.
