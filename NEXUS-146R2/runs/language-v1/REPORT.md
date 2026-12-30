# NEXUS-146R2 — DIAGNOSTIC

Production promotion — none.
NEXUS-146R2 unseen-surface / unseen-phrasing generalization: structured reference vs natural paraphrases vs conversational turns vs epistemic evidence with the same downstream cognitive loop.
Read-only frozen model/checkpoints; no training; no external LLM; no internet.
capability_result — `PASS`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Step A — inventory snapshot

- Components scanned: `31`
- All components present: `True`
- All interface markers found: `True`
- All 16 checkpoint sidecars unchanged: `True`

## Checkpoint

- `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136R4\runs\concept-acquisition-v1\arms\direct-frozen\step-2048.pt`; step `2048`; integrity `True`; unchanged after `True`.
- Historical core unchanged: `True`.

## HRL configuration

- Frontier engine: `nexus039_frontier_core.FrozenFrontierEngine`; frozen: `True`; new parameters: `0`; weight updates: `0`
- Frontier calls total (A/B/C evidence phases): `968`
- HRL planner calls total (A/B/C): `434`

## Integrity, extraction and arm gates

- Historical core unchanged: `True`
- All 16 checkpoint sidecars intact: `True`
- NEXUS-090R1 access: `11`/`11`
- Native retention match: `True`
- HRL Frontier frozen config valid: `True`
- HRL Frontier invoked: `True`
- HRL planner invoked: `True`
- Arm A stage checks: `True`
- Arm B stage checks: `True`
- Arm C stage checks: `True`
- Arm B supported extraction complete: `True`
- Arm B extraction equivalent to A: `True`
- Arm C supported extraction complete: `True`
- Arm C extraction equivalent to A: `True`
- Arms A/B outcome match: `True`
- Arms A/C outcome match: `True`
- Arm D extraction statuses matched: `True`
- Arm D no commit: `True`
- Query checks A/B/C: `True`
- Cold reload matches A/B/C: `True`
- Cold reload fresh process: `True`
- Journals contain no answer/expected keys: `True`

## Arm A/B/C comparison by stage

| Stage | A category/status/surfaces | B category/status/surfaces | C category/status/surfaces | A=B=C |
|---|---|---|---|---:|
| bex-stage-1 | `None` / `category_unknown` / `[]` | `None` / `category_unknown` / `[]` | `None` / `category_unknown` / `[]` | True |
| fep-stage-1 | `None` / `category_unknown` / `[]` | `None` / `category_unknown` / `[]` | `None` / `category_unknown` / `[]` | True |
| glim-stage-1 | `attribute` / `partial` / `['blue', 'green']` | `attribute` / `partial` / `['blue', 'green']` | `attribute` / `partial` / `['blue', 'green']` | True |
| glim-stage-2 | `attribute` / `resolved_unique` / `['blue']` | `attribute` / `resolved_unique` / `['blue']` | `attribute` / `resolved_unique` / `['blue']` | True |
| glim-stage-3 | `None` / `category_unknown` / `[]` | `None` / `category_unknown` / `[]` | `None` / `category_unknown` / `[]` | True |
| nax-stage-1 | `action` / `effect_resolved` / `['gets', 'receives']` | `action` / `effect_resolved` / `['gets', 'receives']` | `action` / `effect_resolved` / `['gets', 'receives']` | True |
| nax-stage-2 | `action` / `effect_resolved` / `['gets', 'receives']` | `action` / `effect_resolved` / `['gets', 'receives']` | `action` / `effect_resolved` / `['gets', 'receives']` | True |
| nax-stage-3 | `action` / `effect_resolved` / `['gets', 'receives']` | `action` / `effect_resolved` / `['gets', 'receives']` | `action` / `effect_resolved` / `['gets', 'receives']` | True |
| tora-stage-1 | `item` / `partial` / `['boxes', 'cups']` | `item` / `partial` / `['boxes', 'cups']` | `item` / `partial` / `['boxes', 'cups']` | True |
| tora-stage-2 | `item` / `resolved_unique` / `['cups']` | `item` / `resolved_unique` / `['cups']` | `item` / `resolved_unique` / `['cups']` | True |
| tora-stage-3 | `item` / `resolved_unique` / `['cups']` | `item` / `resolved_unique` / `['cups']` | `item` / `resolved_unique` / `['cups']` | True |

### Natural/conversational extraction checks

| Arm | Stream | Obs | Extraction status | Equivalent to A | Notes |
|---|---|---|---|---:|---|
| B | glim | glim-obs-0 | `complete` | True |  |
| B | glim | glim-obs-0 | `complete` | True |  |
| B | glim | glim-obs-1 | `complete` | True |  |
| B | glim | glim-obs-0 | `complete` | True |  |
| B | glim | glim-obs-1 | `complete` | True |  |
| B | glim | glim-obs-2 | `complete` | True |  |
| B | tora | tora-obs-0 | `complete` | True |  |
| B | tora | tora-obs-0 | `complete` | True |  |
| B | tora | tora-obs-1 | `complete` | True |  |
| B | tora | tora-obs-0 | `complete` | True |  |
| B | tora | tora-obs-1 | `complete` | True |  |
| B | tora | tora-obs-2 | `complete` | True |  |
| B | nax | nax-obs-0 | `complete` | True |  |
| B | nax | nax-obs-0 | `complete` | True |  |
| B | nax | nax-obs-1 | `complete` | True |  |
| B | nax | nax-obs-0 | `complete` | True |  |
| B | nax | nax-obs-1 | `complete` | True |  |
| B | nax | nax-obs-2 | `complete` | True |  |
| B | fep | fep-obs-0 | `complete` | True |  |
| B | bex | bex-obs-0 | `incomplete` | False | action sentence not parsed |
| C | glim | glim-obs-0 | `complete` | True |  |
| C | glim | glim-obs-0 | `complete` | True |  |
| C | glim | glim-obs-1 | `complete` | True |  |
| C | glim | glim-obs-0 | `complete` | True |  |
| C | glim | glim-obs-1 | `complete` | True |  |
| C | glim | glim-obs-2 | `complete` | True |  |
| C | tora | tora-obs-0 | `complete` | True |  |
| C | tora | tora-obs-0 | `complete` | True |  |
| C | tora | tora-obs-1 | `complete` | True |  |
| C | tora | tora-obs-0 | `complete` | True |  |
| C | tora | tora-obs-1 | `complete` | True |  |
| C | tora | tora-obs-2 | `complete` | True |  |
| C | nax | nax-obs-0 | `complete` | True |  |
| C | nax | nax-obs-0 | `complete` | True |  |
| C | nax | nax-obs-1 | `complete` | True |  |
| C | nax | nax-obs-0 | `complete` | True |  |
| C | nax | nax-obs-1 | `complete` | True |  |
| C | nax | nax-obs-2 | `complete` | True |  |
| C | fep | fep-obs-0 | `complete` | True |  |
| C | bex | bex-obs-0 | `incomplete` | False | action sentence not parsed |

### Query checks by arm

| Arm | Probe | Status | Consensus | Expected | Correct |
|---|---|---|---:|---:|---:|
| A | `q-glim-pears` | `no_commitment` | `None` | `4` | False |
| A | `q-tora-cups` | `evaluated` | `7` | `7` | True |
| A | `q-nax-pens` | `evaluated` | `11` | `11` | True |
| B | `q-glim-pears` | `no_commitment` | `None` | `4` | False |
| B | `q-tora-cups` | `evaluated` | `7` | `7` | True |
| B | `q-nax-pens` | `evaluated` | `11` | `11` | True |
| C | `q-glim-pears` | `no_commitment` | `None` | `4` | False |
| C | `q-tora-cups` | `evaluated` | `7` | `7` | True |
| C | `q-nax-pens` | `evaluated` | `11` | `11` | True |

## Arm D — epistemic natural-language evidence

| Probe | Surface | Expected extraction | Extraction status | Expected result | Result status | Committed | Notes |
|---|---|---|---|---|---|---:|---|
| epi-missing-answer | `glim` | `incomplete` | `incomplete` | `category_unknown` | `category_unknown` | False |  |
| epi-ambiguous-answer | `glim` | `ambiguous` | `ambiguous` | `category_unknown` | `category_unknown` | False | ambiguous answer alternatives |
| epi-contradictory-init | `glim` | `contradiction` | `contradiction` | `category_unknown` | `category_unknown` | False | contradictory quantity for ('aster', 'apples', 'blue') |
| epi-relation-unsupported | `bex` | `incomplete` | `incomplete` | `category_unknown` | `category_unknown` | False | action sentence not parsed |

## Attribution audit

- **arms**: A structured reference (new surfaces glim/tora/nax/fep/bex); B natural paraphrases with unseen wording/order/cues; C conversational turns with they/she pronouns; D epistemic incomplete/ambiguous/contradictory
- **parser**: language146r2.py bounded transparent language-to-evidence parser/interface; explicit schema, no new neural model/LLM/answer lookup; normalizes bounded paraphrases to frozen-model canonical templates; fail-closed on incomplete/ambiguous/contradictions
- **cognitive_mechanism**: same NEXUS-145B category/hypothesis loop, HRL planner and frozen HRL Frontier selection, frozen direct-frozen model + native VM
- **parser_output**: only evidence facts/utterance/observed value; never category/answer labels
- **no_training**: no extra training; frozen historical core/checkpoint/model
- **arm_D**: epistemic incomplete/ambiguous/contradictory evidence fails closed at extraction -> category_unknown/no commit
- **planner_calls_total**: 434
- **frontier_calls_total**: 968
- **note**: Second-stage generalization with new invented surfaces and bounded unseen natural paraphrases; open conversation remains unsupported; capability code remains external harness.

## Scope and limits

- R2 uses new invented surfaces never used in NEXUS-145B/146/146R1: glim (attribute), tora (item), nax (action), fep (unknown), bex (relation); Arm A is the structured reference for these new streams.
- Arm B expresses the same evidence with unseen natural paraphrases (owns/holds/keeps, started with, singular item words, the total is / that gives, afterwards/finally/in the end, different sentence orders, do they have). Arm C distributes the same evidence across conversational turns with they/she pronouns. Arm D provides incomplete/ambiguous/contradictory/unsupported evidence expected to fail closed.
- Natural/conversational extraction uses the transparent bounded language-to-evidence interface language146r2.py (explicit schema, no new neural model, no LLM, no answer lookup); it extracts only evidence facts/utterance/observed value and normalizes bounded paraphrases to frozen-model canonical templates.
- Same downstream cognitive mechanism for A/B/C: NEXUS-145B harness category/hypothesis loop, HRL planner and frozen HRL Frontier selection, frozen direct-frozen model + native VM verification; no extra training.
- Arm D incomplete/ambiguous/contradictory evidence fails closed at extraction -> no commit; no forced category.
- Evidence is still controlled bounded natural language templates, not unconstrained open conversation; relation category remains unsupported; capability code remains external harness; no native core hypothesis-generation claim; human semantic audit pending; promotion `NONE`.

