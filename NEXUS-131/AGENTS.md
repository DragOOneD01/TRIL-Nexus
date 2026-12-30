# NEXUS-131

Language-component diagnostic: parser vs reverse/realizer.
Root TRIL-Nexus instructions apply; NEXUS-120..130R1 and all earlier artifacts
remain read-only.

- Evaluates frozen NEXUS-115 parse and NEXUS-116R1 composed checkpoints
  independently on fresh in-contract probes.
- Separates:
  - parser semantics on gold text (original and hybrid structural mask);
  - reverse/realizer surface fidelity from gold frame (greedy and beam);
  - composed roundtrip behavior and component error attribution.
- No training, no optimizer updates, no loss/gradient-as-evidence, no external
  LLM, no HRL substitution for language components.
- Gold frames are scoring-only; mask/parser/reverse inference never receives
  gold.
- New outputs go under fresh `NEXUS-131/runs` folders. Promotion remains
  `NONE`.
