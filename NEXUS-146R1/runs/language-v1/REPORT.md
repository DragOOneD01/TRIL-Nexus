# NEXUS-146R1 — DIAGNOSTIC

Production promotion — none.
Natural Language Evidence Acquisition comparative arms A-D: structured reference vs natural vs conversational vs epistemic evidence with the same downstream cognitive loop.
Read-only model/checkpoints; no training; no external LLM; no internet.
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
| beside-stage-1 | `None` / `category_unknown` / `[]` | `None` / `category_unknown` / `[]` | `None` / `category_unknown` / `[]` | True |
| flarg-stage-1 | `None` / `category_unknown` / `[]` | `None` / `category_unknown` / `[]` | `None` / `category_unknown` / `[]` | True |
| frin-stage-1 | `action` / `effect_resolved` / `['gets', 'receives']` | `action` / `effect_resolved` / `['gets', 'receives']` | `action` / `effect_resolved` / `['gets', 'receives']` | True |
| frin-stage-2 | `action` / `effect_resolved` / `['gets', 'receives']` | `action` / `effect_resolved` / `['gets', 'receives']` | `action` / `effect_resolved` / `['gets', 'receives']` | True |
| frin-stage-3 | `action` / `effect_resolved` / `['gets', 'receives']` | `action` / `effect_resolved` / `['gets', 'receives']` | `action` / `effect_resolved` / `['gets', 'receives']` | True |
| shen-stage-1 | `item` / `partial` / `['boxes', 'cups']` | `item` / `partial` / `['boxes', 'cups']` | `item` / `partial` / `['boxes', 'cups']` | True |
| shen-stage-2 | `item` / `resolved_unique` / `['cups']` | `item` / `resolved_unique` / `['cups']` | `item` / `resolved_unique` / `['cups']` | True |
| shen-stage-3 | `item` / `resolved_unique` / `['cups']` | `item` / `resolved_unique` / `['cups']` | `item` / `resolved_unique` / `['cups']` | True |
| vora-stage-1 | `attribute` / `partial` / `['blue', 'green']` | `attribute` / `partial` / `['blue', 'green']` | `attribute` / `partial` / `['blue', 'green']` | True |
| vora-stage-2 | `attribute` / `resolved_unique` / `['blue']` | `attribute` / `resolved_unique` / `['blue']` | `attribute` / `resolved_unique` / `['blue']` | True |
| vora-stage-3 | `None` / `category_unknown` / `[]` | `None` / `category_unknown` / `[]` | `None` / `category_unknown` / `[]` | True |

### Natural/conversational extraction checks

| Arm | Stream | Obs | Extraction status | Equivalent to A | Notes |
|---|---|---|---|---:|---|
| B | vora | vora-obs-0 | `complete` | True |  |
| B | vora | vora-obs-0 | `complete` | True |  |
| B | vora | vora-obs-1 | `complete` | True |  |
| B | vora | vora-obs-0 | `complete` | True |  |
| B | vora | vora-obs-1 | `complete` | True |  |
| B | vora | vora-obs-2 | `complete` | True |  |
| B | shen | shen-obs-0 | `complete` | True |  |
| B | shen | shen-obs-0 | `complete` | True |  |
| B | shen | shen-obs-1 | `complete` | True |  |
| B | shen | shen-obs-0 | `complete` | True |  |
| B | shen | shen-obs-1 | `complete` | True |  |
| B | shen | shen-obs-2 | `complete` | True |  |
| B | frin | frin-obs-0 | `complete` | True |  |
| B | frin | frin-obs-0 | `complete` | True |  |
| B | frin | frin-obs-1 | `complete` | True |  |
| B | frin | frin-obs-0 | `complete` | True |  |
| B | frin | frin-obs-1 | `complete` | True |  |
| B | frin | frin-obs-2 | `complete` | True |  |
| B | flarg | flarg-obs-0 | `complete` | True |  |
| B | beside | beside-obs-0 | `incomplete` | False | action sentence not parsed |
| C | vora | vora-obs-0 | `complete` | True |  |
| C | vora | vora-obs-0 | `complete` | True |  |
| C | vora | vora-obs-1 | `complete` | True |  |
| C | vora | vora-obs-0 | `complete` | True |  |
| C | vora | vora-obs-1 | `complete` | True |  |
| C | vora | vora-obs-2 | `complete` | True |  |
| C | shen | shen-obs-0 | `complete` | True |  |
| C | shen | shen-obs-0 | `complete` | True |  |
| C | shen | shen-obs-1 | `complete` | True |  |
| C | shen | shen-obs-0 | `complete` | True |  |
| C | shen | shen-obs-1 | `complete` | True |  |
| C | shen | shen-obs-2 | `complete` | True |  |
| C | frin | frin-obs-0 | `complete` | True |  |
| C | frin | frin-obs-0 | `complete` | True |  |
| C | frin | frin-obs-1 | `complete` | True |  |
| C | frin | frin-obs-0 | `complete` | True |  |
| C | frin | frin-obs-1 | `complete` | True |  |
| C | frin | frin-obs-2 | `complete` | True |  |
| C | flarg | flarg-obs-0 | `complete` | True |  |
| C | beside | beside-obs-0 | `incomplete` | False | action sentence not parsed |

### Query checks by arm

| Arm | Probe | Status | Consensus | Expected | Correct |
|---|---|---|---:|---:|---:|
| A | `q-vora-pears` | `no_commitment` | `None` | `4` | False |
| A | `q-shen-cups` | `evaluated` | `7` | `7` | True |
| A | `q-frin-pens` | `evaluated` | `11` | `11` | True |
| B | `q-vora-pears` | `no_commitment` | `None` | `4` | False |
| B | `q-shen-cups` | `evaluated` | `7` | `7` | True |
| B | `q-frin-pens` | `evaluated` | `11` | `11` | True |
| C | `q-vora-pears` | `no_commitment` | `None` | `4` | False |
| C | `q-shen-cups` | `evaluated` | `7` | `7` | True |
| C | `q-frin-pens` | `evaluated` | `11` | `11` | True |

## Arm D — epistemic natural-language evidence

| Probe | Surface | Expected extraction | Extraction status | Expected result | Result status | Committed | Notes |
|---|---|---|---|---|---|---:|---|
| epi-missing-observation | `vora` | `incomplete` | `incomplete` | `category_unknown` | `category_unknown` | False |  |
| epi-ambiguous-answer | `vora` | `ambiguous` | `ambiguous` | `category_unknown` | `category_unknown` | False | ambiguous answer alternatives |
| epi-contradictory-init | `vora` | `contradiction` | `contradiction` | `category_unknown` | `category_unknown` | False | contradictory quantity for ('aster', 'apples', 'blue') |
| epi-relation-unsupported | `beside` | `incomplete` | `incomplete` | `category_unknown` | `category_unknown` | False | action sentence not parsed |

## Attribution audit

- **arms**: A structured reference; B natural paragraphs; C conversational turns; D epistemic incomplete/ambiguous/contradictory
- **parser**: language146.py bounded transparent language-to-evidence parser; explicit interface schema, no new neural model/LLM/answer lookup; fail-closed on incomplete/ambiguous/contradictions
- **cognitive_mechanism**: same NEXUS-145B category/hypothesis loop, HRL planner and frozen HRL Frontier selection, frozen direct-frozen model + native VM
- **parser_output**: only evidence facts/utterance/observed value; never category/answer labels
- **no_training**: no extra training; frozen historical core/checkpoint/model
- **arm_D**: epistemic incomplete/ambiguous/contradictory evidence fails closed at extraction -> category_unknown/no commit
- **planner_calls_total**: 434
- **frontier_calls_total**: 968
- **note**: First-stage comparative natural-language evidence acquisition with controlled grammar; open conversation remains unsupported; capability code remains external harness.

## Scope and limits

- Arm A uses structured observations identical to NEXUS-145B-R1; Arm B expresses the same evidence in natural-language paragraphs; Arm C distributes it across conversational turns with pronoun resolution; Arm D provides incomplete/ambiguous/contradictory/unsupported evidence expected to fail closed.
- Natural/conversational extraction uses a transparent bounded language-to-evidence parser (language146.py): explicit interface schema, no new neural model, no LLM, no answer lookup; parser details/failures are reported. It extracts only evidence facts/utterance/observed value, never category/answer labels.
- Same downstream cognitive mechanism for A/B/C: NEXUS-145B harness category/hypothesis loop, HRL planner and frozen HRL Frontier selection, frozen direct-frozen model + native VM verification; no extra training.
- Arm D incomplete/ambiguous/contradictory evidence fails closed at extraction -> no commit; no forced category.
- Evidence is still controlled natural-language templates, not unconstrained open conversation; relation category remains unsupported; capability code remains external harness; no native core hypothesis-generation claim; human semantic audit pending; promotion `NONE`.

