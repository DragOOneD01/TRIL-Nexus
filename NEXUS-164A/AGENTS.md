# NEXUS-164A

164A Cognitive Integration: frozen 162A weights + existing HRL/native
competences around the semantic model, no new training. Root TRIL-Nexus
instructions apply; all earlier versions/runs/checkpoints read-only.

- Arms on same real salt=NEXUS-158A dev/sealed rows (single-op and sealed full):
  - A: 162A top-1 baseline with frozen threshold;
  - B: A + HRL typed_binding (structural/type binding over top-k candidates);
  - C: B + verify_repair (native execution verification/recovery over typed
    candidates);
  - D: full 8-contract HRL loop (`recall`, `soft_feedback`, `acquire_program`,
    `typed_binding`, `verify_repair`, `frontier`, `cost_vm`, `formal_vm`) +
    memory journal; schedule resolved by frozen HRL Composer graph/paths
    (`nexus021r1.graph` + `composer.paths`); frontier abstains on close
    candidate tie instead of arbitrary choice;
  - E: structured evidence spec reference (curriculum graph -> 157A synthesis
    strict gap guard -> 152B J1-J8 -> native 151/VM).
- Metrics: correct/wrong/active abstentions/exact; recovery of initially wrong
  or abstained cases vs regression of initially correct; transitions;
  operand/candidate justification stats; HRL planner calls/order; memory
  hits/entries. No raw question text stored.
- No weight updates/training; no SVAMP/GSM8K training; official GSM8K test
  sealed; no external LLM/Colab; `--license-ack`; honest protocol gates vs
  capability; `promotion = NONE`. Outputs under `NEXUS-164A/runs`.
