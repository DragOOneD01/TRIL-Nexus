# NEXUS-149B

Academy Phase B foundation: independent general math curriculum + extended
exact arithmetic extension + zero-shot probe of latest frozen NEXUS-136R4.
Root instructions apply; all earlier versions/runs read-only.

- No training in 149B; no GSM8K/test/diagnostic access; no benchmark fitting.
- Extended versioned arithmetic extension: exact Fraction add/sub/mul/div/
  frac_of/multi-step with fail-closed div0 selfchecks; historical core untouched.
- Independent general math curriculum (add/sub/mul/div/fraction/units/multi-step)
  with train/dev/exam splits, unique hashes, gold/curriculum targets separated
  from runtime questions; independent of GSM8K.
- Zero-shot probe of frozen NEXUS-136R4 on curriculum exam documented honestly.
- Next: NEXUS-149C trains new general competency modules on this curriculum;
  external GSM8K diagnostic re-run unchanged; final test sealed until freeze.
- Taxonomy fields; `promotion = NONE`; human semantic audit pending.
- New outputs under fresh `NEXUS-149B/runs`.
