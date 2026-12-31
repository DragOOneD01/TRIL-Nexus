# NEXUS-169A

**R169-A — harder native independent exam** (synthetic arm only), over the
frozen `NEXUS-167R12R1` native discovery runtime (generator / public-state
verifier / frozen HRL Frontier selector, unmodified). Root TRIL-Nexus
instructions apply; all earlier versions/runs/artifacts read-only; no earlier
file edited. `promotion=NONE`; real-language matched Transformer arm is
reserved for R169-B and is not part of this version.

- **Harder fresh suite** (`exams169a.py`, sealed gold, no raw third-party
  text): 64 query items in six categories:
  - `H1_heldout_combinations` 12: new names/objects/quantities and direction
    reversal within learned gave/received frames;
  - `H2_multi_event_composition` 8: two-event single utterances;
  - `H3_ambiguity_context` 12: ambiguous unknown observation (must abstain),
    conflict on `plim` (old commitment must not be silently kept), and
    context-dependent `vorn` red/blue events;
  - `H4_counterfactual_update` 8: same-surface swapped-direction update
    (should remap or abstain safely) + restore;
  - `H5_unknown_acquisition` 12: two unknown verbs (`plim`,`torg`) before
    observation abstain; after observations reuse unseen names/objects/
    quantities; new length-7 passive construction observation/query;
  - `H6_false_accept_guards` 12: invalid quantity/object slots, distractor
    extra token, missing slots.
- **Runtime under test is frozen R12R1**: base primary + paraphrase discovery
  uses frozen HRL Frontier (CPU default; config/hashes/calls recorded);
  observations drive `observe_acquire`/`retract`; no runtime modification,
  no new architecture/training/external adapter/LLM/network/external solver.
- **Honest scoring**: category mastery floors and overall floor are
  **capability mastery**, separate from protocol gates. Protocol gates cover
  selfchecks, chain/R12R1/audit169 verification, 63 recorded parent hashes,
  L/W/P/C/S/R10/R11 Tier-1/2/3/4 + R12R1 bit-identical retention, frozen
  SHA-256 unchanged, HRL frozen/checkpoints/calls, safety behaviors
  (conflict/ambiguous/new-context not fabricated), controls/ablations, cold
  reload, lineage/core/checkpoints/native-access/native-retention,
  `promotion=NONE`.
- **Mandatory controls** (`controls169a.py`): hand-coded schema baseline (H1),
  selection-only fixed-list baseline (H1), random/shuffled states,
  language-only, causal role ablations (remove declared role primitive),
  no-observation ablation on H5; reported separately from runtime results.
- **Scope limits**: R169-A tests harder synthetic compositional/ambiguity/
  multi-event/counterfactual/unknown/false-accept behavior; failures on
  categories current runtime cannot perform are real capability findings,
  not protocol failures. No real-language matched comparison here; no general
  grammar discovery claim; no semantic authority veto; human audit pending.
