# NEXUS-128R3 — DIAGNOSTIC

Production promotion — none.
Revision of NEXUS-128: alternative candidate-local HRL Frontier selection solution for progressive evidence hypotheses; not NEXUS-144 (natural-language numbering reserved).
Read-only model/checkpoints and progressive streams; no training; no external LLM; no internet.
promotion — `NONE`.

## Step A — inventory and revision audit

- All components present: `True`
- All interface markers found: `True`
- All 16 checkpoint sidecars unchanged: `True`
- Full audit: `INVENTORY_STEP_A.md` and `inventory.json`

## Checkpoint

- `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136R4\runs\concept-acquisition-v1\arms\direct-frozen\step-2048.pt`; step `2048`; integrity `True`; unchanged after `True`.
- Historical core unchanged: `True`.

## HRL Frontier configuration

- engine: `nexus039_frontier_core.FrozenFrontierEngine`; frozen: `True`; new parameters: `0`; weight updates: `0`; graph capacity: `16`
- threshold: `[0.5, 0.5]`; unreach: `16`; abstain: `-1`
- Frontier calls total: `290`

## Integrity, stage and selection gates

- Historical core unchanged: `True`
- All 16 checkpoint sidecars intact: `True`
- NEXUS-090R1 access: `11`/`11`
- Native retention match: `True`
- HRL Frontier frozen config valid: `True`
- HRL Frontier invoked (controller/reachability calls > 0): `True`
- Stage status expectations matched: `True`
- Stage effect expectations matched: `True`
- Stage surface-set expectations matched: `True`
- Stage commit expectations matched: `True`
- Stage retraction expectations matched: `True`
- External baseline and HRL selection core results identical: `True`
- Final action queries correct/refused: `True`
- Final attribute/item queries correct/refused: `True`
- Journal contains no answer/expected keys: `True`

## Progressive stages — external baseline vs HRL Frontier selection

| Stage | Word | Role | Obs | Expected status | External status | HRL status | Compatible surfaces | Effects | Committed | Retracted | Arms match | HRL calls |
|---|---|---|---:|---|---|---|---|---|---:|---:|---:|---:|
| maves-stage-0 | `maves` | action | 0 | `underdetermined` | `underdetermined` | `underdetermined` | `['eats', 'gets', 'loses', 'receives']` | `[]` | False | False | True | 0 |
| maves-stage-1 | `maves` | action | 1 | `effect_resolved` | `effect_resolved` | `effect_resolved` | `['gets', 'receives']` | `['add']` | True | False | True | 8 |
| maves-stage-2 | `maves` | action | 2 | `effect_resolved` | `effect_resolved` | `effect_resolved` | `['gets', 'receives']` | `['add']` | True | False | True | 16 |
| maves-stage-3 | `maves` | action | 3 | `inconsistent` | `inconsistent` | `inconsistent` | `[]` | `[]` | False | True | True | 30 |
| vorns-stage-1 | `vorns` | action | 1 | `effect_resolved` | `effect_resolved` | `effect_resolved` | `['eats', 'loses']` | `['sub']` | True | False | True | 8 |
| vorns-stage-2 | `vorns` | action | 2 | `effect_resolved` | `effect_resolved` | `effect_resolved` | `['eats', 'loses']` | `['sub']` | True | False | True | 16 |
| vorns-stage-3 | `vorns` | action | 3 | `effect_resolved` | `effect_resolved` | `effect_resolved` | `['eats', 'loses']` | `['sub']` | True | False | True | 24 |
| zaps-stage-1 | `zaps` | action | 1 | `inconsistent` | `inconsistent` | `inconsistent` | `[]` | `[]` | False | False | True | 8 |
| zorb-stage-0 | `zorb` | attribute | 0 | `underdetermined` | `underdetermined` | `underdetermined` | `['blue', 'green', 'red', 'yellow']` | `[]` | False | False | True | 0 |
| zorb-stage-1 | `zorb` | attribute | 1 | `partial` | `partial` | `partial` | `['blue', 'green']` | `[]` | False | False | True | 8 |
| zorb-stage-2 | `zorb` | attribute | 2 | `resolved_unique` | `resolved_unique` | `resolved_unique` | `['blue']` | `[]` | True | False | True | 17 |
| zorb-stage-3 | `zorb` | attribute | 3 | `inconsistent` | `inconsistent` | `inconsistent` | `[]` | `[]` | False | True | True | 26 |
| quill-stage-0 | `quill` | item | 0 | `underdetermined` | `underdetermined` | `underdetermined` | `['apples', 'bags', 'boxes', 'cups', 'pears', 'pens']` | `[]` | False | False | True | 0 |
| quill-stage-1 | `quill` | item | 1 | `partial` | `partial` | `partial` | `['boxes', 'cups']` | `[]` | False | False | True | 12 |
| quill-stage-2 | `quill` | item | 2 | `resolved_unique` | `resolved_unique` | `resolved_unique` | `['cups']` | `[]` | True | False | True | 25 |
| quill-stage-3 | `quill` | item | 3 | `resolved_unique` | `resolved_unique` | `resolved_unique` | `['cups']` | `[]` | True | False | True | 38 |
| blims-stage-0 | `blims` | action | 0 | `underdetermined` | `underdetermined` | `underdetermined` | `['eats', 'gets', 'loses', 'receives']` | `[]` | False | False | True | 0 |
| blims-stage-1 | `blims` | action | 1 | `effect_resolved` | `effect_resolved` | `effect_resolved` | `['gets', 'receives']` | `['add']` | True | False | True | 8 |
| blims-stage-2 | `blims` | action | 2 | `effect_resolved` | `effect_resolved` | `effect_resolved` | `['gets', 'receives']` | `['add']` | True | False | True | 16 |
| blims-stage-3 | `blims` | action | 3 | `inconsistent` | `inconsistent` | `inconsistent` | `[]` | `[]` | False | True | True | 30 |

### HRL reachability at `maves-stage-1`

- HRL status: `HRL_TIE`; reachable counts: `[0, 1, 0, 1]`; goal count: `1`; full-goal candidates: `['gets', 'receives']`; tie: `True`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

### HRL reachability at `maves-stage-2`

- HRL status: `HRL_TIE`; reachable counts: `[0, 2, 0, 2]`; goal count: `2`; full-goal candidates: `['gets', 'receives']`; tie: `True`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

### HRL reachability at `maves-stage-3`

- HRL status: `HRL_TIE`; reachable counts: `[1, 2, 1, 2]`; goal count: `3`; full-goal candidates: `[]`; tie: `True`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

### HRL reachability at `vorns-stage-1`

- HRL status: `HRL_TIE`; reachable counts: `[1, 0, 1, 0]`; goal count: `1`; full-goal candidates: `['eats', 'loses']`; tie: `True`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

### HRL reachability at `vorns-stage-2`

- HRL status: `HRL_TIE`; reachable counts: `[2, 0, 2, 0]`; goal count: `2`; full-goal candidates: `['eats', 'loses']`; tie: `True`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

### HRL reachability at `vorns-stage-3`

- HRL status: `HRL_TIE`; reachable counts: `[3, 0, 3, 0]`; goal count: `3`; full-goal candidates: `['eats', 'loses']`; tie: `True`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

### HRL reachability at `zaps-stage-1`

- HRL status: `HRL_NO_REACHABLE_GOAL`; reachable counts: `[0, 0, 0, 0]`; goal count: `1`; full-goal candidates: `[]`; tie: `False`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

### HRL reachability at `zorb-stage-1`

- HRL status: `HRL_TIE`; reachable counts: `[1, 1, 0, 0]`; goal count: `1`; full-goal candidates: `['blue', 'green']`; tie: `True`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

### HRL reachability at `zorb-stage-2`

- HRL status: `HRL_SELECTED`; reachable counts: `[2, 1, 0, 0]`; goal count: `2`; full-goal candidates: `['blue']`; tie: `False`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

### HRL reachability at `zorb-stage-3`

- HRL status: `HRL_TIE`; reachable counts: `[2, 2, 0, 0]`; goal count: `3`; full-goal candidates: `[]`; tie: `True`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

### HRL reachability at `quill-stage-1`

- HRL status: `HRL_TIE`; reachable counts: `[0, 0, 1, 1, 0, 0]`; goal count: `1`; full-goal candidates: `['boxes', 'cups']`; tie: `True`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

### HRL reachability at `quill-stage-2`

- HRL status: `HRL_SELECTED`; reachable counts: `[0, 0, 1, 2, 0, 0]`; goal count: `2`; full-goal candidates: `['cups']`; tie: `False`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

### HRL reachability at `quill-stage-3`

- HRL status: `HRL_SELECTED`; reachable counts: `[0, 0, 1, 3, 0, 0]`; goal count: `3`; full-goal candidates: `['cups']`; tie: `False`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

### HRL reachability at `blims-stage-1`

- HRL status: `HRL_TIE`; reachable counts: `[0, 1, 0, 1]`; goal count: `1`; full-goal candidates: `['gets', 'receives']`; tie: `True`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

### HRL reachability at `blims-stage-2`

- HRL status: `HRL_TIE`; reachable counts: `[0, 2, 0, 2]`; goal count: `2`; full-goal candidates: `['gets', 'receives']`; tie: `True`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

### HRL reachability at `blims-stage-3`

- HRL status: `HRL_TIE`; reachable counts: `[1, 2, 1, 2]`; goal count: `3`; full-goal candidates: `[]`; tie: `True`
- Readout policy: HRL reachability counts; candidates reaching all goals retained non-exclusively; ties retained; no Python fallback

## Action query check (NEXUS-142R2 probes)

- Objective exact: 4/4
- Answer correct: 3/4
- No commitment: 0/4

| Probe | Status | Role | Expanded query | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---|---:|---:|---:|
| `q-maves-provisional` | `no_commitment` | action | `None` | `{}` | `None` | `10` | False |
| `q-vorns-pens` | `evaluated` | action | `john eats 2 red pens` | `{'eats': 7, 'loses': 7}` | `7` | `7` | True |
| `q-vorns-initial` | `evaluated` | action | `aster eats 3 green bags` | `{'eats': 8, 'loses': 8}` | `8` | `8` | True |
| `q-vorns-apples` | `evaluated` | action | `aster eats 2 red apples` | `{'eats': 4, 'loses': 4}` | `4` | `4` | True |

## Attribute/item query check (NEXUS-143R1 probes)

- Objective exact: 1/2
- Answer correct: 1/2
- No commitment: 1/2

| Probe | Status | Role | Expanded query | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---|---:|---:|---:|
| `q-zorb-pears` | `no_commitment` | attribute | `None` | `{}` | `None` | `4` | False |
| `q-quill-cups` | `evaluated` | item | `how many blue cups does aster have` | `{'cups': 7}` | `7` | `7` | True |

## Revision attribution

- **base_architecture**: NEXUS-128 candidate-local relational utility over frozen HRL Frontier
- **revision_role**: alternative solution for progressive evidence hypothesis selection; revision of NEXUS-128, not NEXUS-144
- **selection_owner**: frozen FrozenFrontierEngine (R7/R006) via LocalRelationalSelector
- **hypothesis_enumeration_owner**: external harness enumerates bounded role surfaces and evaluates native behavior on public observations
- **no_python_fallback**: HRL reachable-goal counts determine compatible set; no Python ranking/path-length encoding/fallback
- **tie_policy**: candidates reaching all goals retained non-exclusively; ties retained; no full-goal candidate -> inconsistent/no commitment
- **hrl_calls_total**: 290
- **stage_count**: 20
- **arms_result_match_all**: True
- **revision_audit**: {'base_architecture': 'NEXUS-128 candidate-local relational utility over frozen HRL Frontier', 'revision_role': 'alternative solution for progressive evidence hypothesis selection; revision of NEXUS-128, not a natural-language version', 'selection_owner': 'frozen nexus039_frontier_core.FrozenFrontierEngine (R7/R006 reachability) through LocalRelationalSelector', 'hypothesis_enumeration_owner': 'external harness enumerates bounded role surfaces and evaluates native behavior on public observations', 'no_python_fallback': 'selection readout uses HRL predicted reachable-goal counts; no Python ranking, path-length encoding or fallback', 'tie_policy': 'full-goal HRL ties are retained as a non-exclusive compatible set (revision for hypothesis selection) rather than force-selecting one', 'provenance_evidence': 'public observations only; expected evaluator labels are not passed to graph construction or HRL selection', 'version_boundary': 'NEXUS-144+ reserved for natural-language problem; this is NEXUS-128R3, a revision of the bounded NEXUS-128 architecture'}
- **note**: This tests NEXUS-128 candidate-local HRL Frontier selection as an alternative to external hypothesis selection; natural-language version 144+ untouched.

## Scope and limits

- This is NEXUS-128R3, a revision of NEXUS-128, not NEXUS-144; natural-language numbering from 144 onward is untouched.
- Hypothesis enumeration and native behavior trials remain external harness code (as in NEXUS-128); selection/reachability uses frozen HRL Frontier candidate-local relational graphs with no Python ranking/fallback.
- Candidate anchors are public observations reproduced by that candidate native behavior; goals are all public observation IDs; relations are public behavior-consistency links among reproduced observations. Expected evaluator labels are not passed to selection.
- Full-goal HRL ties are retained non-exclusively (revision readout for hypotheses); no full-goal candidate -> inconsistent/no commitment.
- R3 fixed final journal entries to include `effect_resolved` from the HRL stage result so NEXUS-141 action query evaluation receives complete hypothesis entries.
- Frozen HRL checkpoints, direct-frozen NEXUS-136R4 checkpoint and historical core are read-only; no training/LLM/internet; human audit pending; promotion `NONE`.

