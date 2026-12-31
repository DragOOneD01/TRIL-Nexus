# NEXUS-152B

Bounded semantic-grounding justification pilot (component-level; public
structured evidence graphs). Root TRIL-Nexus instructions apply; all earlier
versions/runs read-only.

- Scope honesty: 152B validates the J1–J8 semantic-justification layer given
  PUBLIC structured evidence graphs (entities/quantities/roles/relations/goal/
  distractors/conflicts) alongside fresh independent natural-language math
  questions. Raw-language-to-evidence extraction is NOT implemented yet;
  exposed 50-row GSM8K diagnostic is NOT used; official GSM8K test untouched.
- New modules: `evidence152b.py` (fresh independent evidence-annotated cases,
  contrast candidates structurally valid/executable but semantically wrong,
  gap probes missing quantity/conflict/missing relation/missing goal),
  `grounding152b.py` (J1–J8 justification predicate checker, evidence_need,
  link_map, record hash, native execution only for JUSTIFIED; no gold),
  `run.py` (component evaluation + optional frozen 151 proposal arm filtered
  by justification + historical integrity/access/native retention gates).
- Frozen NEXUS-149FR1/150/151 checkpoints verified unchanged; no training,
  no weight/threshold/core change, no external LLM/internet oracle, no hidden
  solver, no benchmark-specific rules.
- Gates: selfchecks; fresh eval hashes unique/disjoint from prior nlsynth;
  evidence consistency; >=2 executable wrong contrast candidates per case;
  justified target acceptance 100%; contrast false accepts 0; gap probes
  active abstention with evidence_need 100% and expected status; trace hash;
  proposal arm executed/only justified/no false accepts; lineage/checkpoint/
  core/access/native retention integrity; exposed diagnostic unused; test
  unaccessed; `promotion = NONE`; human semantic audit pending.
- New outputs under `NEXUS-152B/runs`.
