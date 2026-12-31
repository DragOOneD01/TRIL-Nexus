# NEXUS-160AR1

Fix release for NEXUS-160A audit-script false negatives. Root TRIL-Nexus
instructions apply; NEXUS-160A and all earlier versions/runs/checkpoints
read-only.

- 160A report had two false failures in audit logic, not repository findings:
  1. `_scan` only counted functions/classes, so top-level assignment
     `CATALOG` in `nexus021r1.py` appeared missing (`all_expected_symbols_present=False`);
     R1 records top-level Assign/AnnAssign names too.
  2. successor seq2seq architecture flags looked up `scans` (target-only), so
     `seq2seq_successors_detected=False`; R1 stores per-successor
     `TransformerEncoderLayer/TransformerDecoderLayer/ConceptMemory/HRLAdapter`
     flags directly from successor scans and uses them.
- All substantive 160A findings remain: 136R4=100% cold exam 4 arms,
  Factor136 = encoder+ConceptMemory+pointer+HRLAdapter (no decoder), 144B
  diagnostic frozen direct-frozen 0 training, 145B-R1/146R2 PASS/VERIFIED,
  149+ CharMathSeq2Seq seq2seq line, 158/159 plateau.
- Read-only static audit only; no training/inference/GSM8K/external LLM;
  fresh outputs under `NEXUS-160AR1/runs`; `promotion = NONE`.
