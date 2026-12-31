# NEXUS-169 — harder independent evaluation design (PROPOSAL ONLY)

Status: read-only audit/design after NEXUS-167R12R1. No R169 experiment implemented or executed; owner approval required; `promotion=NONE`.

## Why R12 is not enough

- R12R1 passed all 52 fresh query items (1.0) but was also 1.0 for the hand-coded schema and fixed-list selection-only baselines; removing one of three experiences still gave 1.0.
- The generator enumerated one consistent role-position map per construction; the pilot therefore demonstrates controlled generator/selector/verifier separation and retention, not hard discovery, compositional systematicity or real semantics.
- R12 is preserved as a positive protocol/retention pilot; harder tests must be pre-registered and sealed before looking at results.

## Harder independent evaluation proposal (R169)

All categories remain bounded and use public inputs; evaluator gold stays sealed. No external LLM/agent/solver at runtime, no network, no raw third-party question text in artifacts, no training/new architecture/dependency without separate approval.

1. **Held-out compositional splits (systematicity)** — withhold specific combinations of known primitives (roles, objects, directions, nested structures) from the curriculum rather than only renaming entities; test the withheld combinations, direction reversal, nested composition and distractor structures. Report per-split exact match and abstention.
2. **Ambiguity and context-sensitive sense** — one surface form with multiple candidate readings; observations/context select or underdetermine the reading. Require provisional hypotheses, active evidence gathering and safe abstention when evidence is insufficient; no parser/semantic veto over HRL access.
3. **Multi-step transfer and counterfactuals** — more than one state transition, reversals, contradictions, retractions, recomputed consequences and partial observations; compare rollback/retraction and cold reload.
4. **Unknown lexical/construction acquisition** — multiple unknown surface forms per session, noisy/conflicting observations, active `evidence_need` queries and reuse on unseen names/objects/quantities; separate acquisition from transfer.
5. **Noise, distractors and insufficiency** — irrelevant observations, decoy events, off-by-one quantities and cases designed to require abstention/false-accept tracking.
6. **Real-language independent held-out evaluation** — use the existing licensed ASDiv/MAWPS salted split and observed SVAMP regression protocol already used by 164B/166B, plus the separate exposed-50 diagnostic; keep official GSM8K test sealed and never train on SVAMP/exposed-50. Compare native frozen chain against historical Transformer 164B/166B read-only under a matched item set and clearly separate extraction vs end-to-end and synthetic vs real-language results. Matched comparison must be executed as its own arms with identical items/splits; no head-to-head claim from R12.

## Mandatory baselines and controls for R169

- frozen prior runtimes as baselines (R9 / Tier-4 / R12R1);
- hand-coded schema and selection-only fixed-list upper baselines (reported separately, never runtime components);
- random/shuffled states and language-only controls (must not invent verified meaning);
- causal ablations: remove role/evidence/context/experience, lesion semantic lexicon entries, disable repair/retrieval; report selective degradation, not just one all-or-nothing score;
- separate historical Transformer 164B/166B reference arms, read-only checkpoints/data provenance, no runtime dependency;
- cold reload from journals/checkpoints without gold; frozen artifact SHA-256 and native retention gates.

## Metrics and stop criteria (pre-registered)

- report every category separately: exact/correct, wrong, abstention, false-accept, evidence_need relevance, rollback/recovery, transfer to unseen items, cold reload;
- require a challenging category spread (no single saturated 100% suite presented as discovery); if all categories saturate even for baselines, classify the suite as too easy and do not claim discovery;
- fail honestly on any category below its pre-registered floor; keep protocol gates separate from `capability_result` (`PARTIAL`/`FAIL`), provenance `VERIFIED`/`UNKNOWN`;
- sealed exam opened only after checkpoints/selection/baselines are finalized; `promotion=NONE`; human semantic audit pending.

## Non-goals

- No hardcoded answers/target grammar table, no hidden symbolic solver, no external LLM/agent, no uncontrolled internet, no training/new architecture/new dependency without separate owner approval, no semantic authority veto; no claim of general grammar discovery from R12 or from a selection-only harness.
