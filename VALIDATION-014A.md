# Validation — NEXUS-014A v0.14.0

CPU, PyTorch 2.10.0+cpu. Real historical R1 composition, R2 direct candidate
and R4 investigation verifier loaded from SHA-256-checked report members.

- 7/7 014A unit tests passed.
- 192/192 combined 013 and 014A regression tests passed (185 prior + 7 new).
- 414 controlled placement category probes. 80 exact text overlaps are the
  intentional bare-word known anchor tests, not evidence of unseen-word mastery.
- Historical foundation R1 4480/4480; R2 4474/4480.
- Historical R4 fixed-budget prediction parity 375/375, accuracy 284/375.
- Parameter-free concept identity retrieval, eight candidates total: R1 9/50,
  R2 10/50. Alias and synonym-vs-contrast similarity ranking: 4/22, 8/22.
- Native R1/R2 category scores on 414 authored probes are in the report.
- Source archive hashes checked before and after placement. Model tensor digests
  unchanged. No education, no new parameters, no promotion.
- Neural graph path exercised with a reduced randomly initialized HLR/Frontier
  stack on four synthetic text cases; 8/16 graph distances, so this is a glue
  test only. Also exercised 011 compilation and the 010/008/006 execution path
  on four controlled documents in clean and injected-error modes; teacher
  labels used only for the test's compiler positive control, not a model score.
- Actual full neural graph run, 011 trained parser and CUDA are not validated
  here: the original WordNet archive and core/parser checkpoint files are not
  available in the uploaded reports. Full command requires the user's local runs.
- Placement recommendation: class 1 (Lexical Grounding). No class promotion.

Real CPU report: `NEXUS-014A_CPU_real_placement_report.zip`.
