# NEXUS-149CR2

Fix module-priority bug after NEXUS-149CR1 training. Root instructions apply;
all earlier artifacts/runs read-only.

- Diagnosis: 149CR1 loaded old NEXUS-149B `curriculum149b`/`math_runtime149b`
  because `curriculum149c` inserted `NEXUS-149B` ahead of `NEXUS-149BR1`.
  Consequences: `curriculum_unique=False` (old duplicate hashes) and all
  answers 0 despite 20 program_exact (old runtime rejected scalar literals).
- R2 preloads fixed `NEXUS-149BR1` modules and local fixed `curriculum149c.py`;
  asserts fixed module provenance; keeps CUBLAS env first; reuses NEXUS-149C
  runner read-only.
- No training/curriculum/model/gate design change; no GSM8K fitting; no test
  split; promotion NONE; fresh output folder.
