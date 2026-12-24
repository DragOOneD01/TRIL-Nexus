# NEXUS-104 design notes

## Constraint

No transformer growth, no new weights. Base remains NEXUS-100R1 (dim 128,
2 layers), read-only.

## Hypothesis

NEXUS-103's planner only tried chunked greedy realizations and did not change
the exam result. A missing architectural element from historical 028R7 was
verification *inside* decoding: generation should explore multiple candidate
realizations and let the parser/critic select a verified one, rather than
generate one greedy sentence and check it afterwards.

## Mechanism

1. greedy realization from frozen base;
2. bounded reverse beam search (width 8) over the frozen realizer;
3. parser round-trip critic: accept only text whose `hypotheses(..., 'tril')`
   recovers the exact requested frame sequence;
4. rank verified texts by reverse NLL; fallback to greedy if none verify.

No phrase table, no hardcoded surface rules, no external LLM. Forward parsing,
calibration, top-k and HRL/Frontier authority remain those of 100R1.
