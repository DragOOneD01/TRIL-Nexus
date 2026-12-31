# NEXUS-170-DESIGN-B — Native Implementation Gaps

**Design only; no implementation authorized; `promotion=NONE`.**

| Gap ID | Gap | Native evidence / current status | Blocker / required future work |
|---|---|---|---|
| G01 | Unified protocol adapter/envelope/validators absent | component callables only; evaluator mock is **test transport only**, not learner | Implement adapter + schema/lifecycle validator after joint approval |
| G02 | Reset/baseline declaration | fresh constructors/load; no reset API | define baseline manifest + fresh/declared reset; verify identity |
| G03 | Unified teach orchestration | L/W/P/C/S/Tier4 teach callables validated; no unified envelope | map joint items to native lessons; COGS raw text/LF→native stage mapping missing |
| G04 | Raw-English interface | no parser/extractor in validated chain; R169-B current chain 0/N unsupported/abstain; R12/L/W/P/C/S need explicit tokens/structures/observations | keep raw English unsupported/abstain unless approved new language front-end; no hidden parser |
| G05 | Text-only `observe` | evaluator draft passes surface text; native R12 needs public tokens + before/after inventory states | mark `surface_text` unsupported/abstain; adapter cannot fabricate structured state |
| G06 | Commitment registry/linked feedback | R12 conflict records but retains old commitment; R169-A 4 conflict false accepts; explicit `retract` exists; 090R1/090R4 separate references | future implementation of commitment IDs, conflict policy, reconsideration/recovery; do not claim current capability |
| G07 | Evidence accounting | no unified item-level offered/processed/consumed/rejected ledger; R12 journals only state/history | adapter evidence registry + rejection reasons + repeated/duplicate/contradiction/unsupported accounting |
| G08 | State hashing/manifest | per-stage journals versioned; no canonical global state hash/baseline manifest | agree canonical serialization/state hash; implement manifest and verify cold reload |
| G09 | Atomic save/reload/identity | per-component save/load and R12 cold child validated; no unified manifest/atomic multi-journal/identity enforcement | implement snapshot identity (session/arm/seed/core) + fail-closed reload |
| G10 | Multi-learner/session/arm isolation | per-runtime/journal/run-folder isolation only; HRL checkpoints immutable | explicit isolation namespace; cross-arm reference/state leak tests |
| G11 | Read-only examination enforcement | native query APIs not wrapped; no exam flag/state hash enforcement | adapter/isolated process + before/after hash equality; no journal writes |
| G12 | Inspect diagnostic-only allow-list | `journal()` exists; no inspect API | allow-list serialization/redaction; diagnostic outside learner decisions |
| G13 | Status taxonomy mapping | evaluator `transport_status`/`learner_outcome` vs learner `protocol_status`/`cognitive_outcome`; missing detailed insufficiency/contradiction/resource/execution/protocol violation semantics | implement joint status taxonomy + projection mapping + tests |
| G14 | HRL/Frontier integration | frozen HRL selectors/checkpoints verified; R12R1 uses HRL for candidate-local selection; not wired into educational loop/090R1/090R4 | preserve as cognitive backbone; call accounting/evidence-access tests; no overclaim causal language gains |
| G15 | Experimental arm scheduler/fairness | design only; COGS 280 supervised form–meaning pilot; unrestricted shuffle not prerequisite-verified; no native run | implement arm-neutral scheduler/exposure/resource accounting/paired seeds/legal constrained shuffle + retention |
| G16 | Historical NEXUS-156A defect | `NEXUS-156A/synthesis156a.py` fails AST parse (unmatched `)` line 356); excluded from functional dependency | future implementation needing pattern must create fresh corrected versioned file + AST/selfcheck; never edit/import old |
| G17 | Conformance separation | evaluator Tier 3 learner-integrity SKIPPED; mock proves protocol mechanics only | run actual native conformance only after approved adapter/implementation; report protocol vs cognitive separately |

## Source integrity / limits

- Evaluator Phase 14C pinned commit `0c8636b0fd1715235963206beb5262ac98781ff6`;
  `phase14c/` 45 files hashed in `SOURCE_MANIFEST.json`. Missing/unavailable
  sources would be listed as blockers; none required were inaccessible.
- Local learner-design inputs `NEXUS-170-DESIGN-A/` hashed in
  `SOURCE_MANIFEST.json`.
- R169-A/B are immutable maintainer-reported baselines; no re-execution or
  inference was performed here. Native conformance and cognitive evaluation
  remain NOT_RUN.
