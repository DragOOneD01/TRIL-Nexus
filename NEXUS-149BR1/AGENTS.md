# NEXUS-149BR1

Fix for NEXUS-149B foundation selfcheck failure. Root TRIL-Nexus instructions
apply; NEXUS-149B and earlier artifacts/runs read-only.

- R1 fixes `math_runtime149b.evaluate` to accept scalar int/float/Fraction
  literals in expression nodes (previous code rejected nested scalar a/b).
- R1 fixes `curriculum149b.build_curriculum` to deterministically reject hash
  collisions across/within splits so all question hashes are unique; fixes
  singular unit wording.
- No training, no GSM8K/test/diagnostic access, no benchmark fitting; zero-shot
  probe on independent curriculum remains unchanged logic; historical artifacts
  untouched; promotion NONE.
- New outputs under fresh `NEXUS-149BR1/runs`.
