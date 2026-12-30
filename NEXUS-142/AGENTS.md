# NEXUS-142

Progressive semantic differentiation by cumulative evidence + explicit
pipeline-vs-HRL attribution audit, on direct-frozen NEXUS-136R4 (read-only).
Root TRIL-Nexus instructions apply; NEXUS-120..141 and all earlier artifacts
remain read-only.

- **Step A**: read-only inventory + NEXUS-141 attribution/competence audit;
  all 16 NEXUS-136R4 checkpoint sidecars checked.
- **Representation honesty**: current direct-frozen action lexicon represents
  only `add` (`gets`/`receives`) and `sub` (`loses`/`eats`); no commercial
  payment/buying/finding concept is represented; broader relation contracts are
  separate and not integrated here. Compatible hypotheses are retained
  non-exclusively.
- **Progressive evidence**:
  - `maves`: stage0 no evidence (underdetermined, 4 candidates) -> stage1
    increase -> `{gets,receives}` add -> stage2 confirmation -> stage3
    contradictory decrease observation -> `inconsistent`, provisional
    commitment retracted;
  - `vorns`: 3 cumulative decrease observations -> `{eats,loses}` sub
    confirmed;
  - `zaps`: immediate inconsistent observation -> no commitment.
- **Attribution controls**:
  - `external` arm: Python runs probe -> reconcile -> finalize directly
    (`controller_calls = 0`);
  - `hrl_planned` arm: frozen HRL contract planner (`nexus021r1.graph` +
    native `composer.paths`) selects those same capability operations;
  - both arms: hypothesis enumeration/update logic is external Python
    capability code; frozen model/VM executes and verifies candidates. Native
    HRL hypothesis generation is **not** claimed.
- **Queries**: temporary stage-2 `maves` journal answers the provisional
  query; final journal refuses `maves` after contradiction and answers
  `vorns` queries; cold reload uses final journal only.
- No training, no checkpoint modification, no external LLM, no internet.
- Expected stage outcomes/answers are evaluator-only and absent from journal.
- All 16 checkpoint sidecars, `core.unchanged()`, NEXUS-090R1 access (11) and
  native retention checked read-only.
- `promotion` remains `NONE`; human semantic audit remains pending.
- New outputs use fresh folders under `NEXUS-142/runs`.
