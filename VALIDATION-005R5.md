# Validation 005R5
- Existing plus new unit tests: 48/48 PASS (25.622 s); 8 new tests.
- Default dataset generation: historical exclusions 14,086; train 4,800, Dev 2,160, Exam 2,160; disjoint hashes across splits.
- CPU full-width 1024/18,335,776 parameters, random weights, two mixed-size cases: clean exact equality; serial vs batch-8 maximum absolute logit difference 1.0728836059570312e-06; argmax equality.
- CPU reduced end-to-end: 216 Dev and 216 Exam rows, all six generator/mask arms, verifier, report and stage-level resume completed. Random weights and two verifier steps; not cognitive evidence.
- CUDA and original trained checkpoint inference not run here.
