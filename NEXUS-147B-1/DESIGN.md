# NEXUS-147B-1 design — phase-1 evidence planning + integrity ledger

Implements the approved B1 phase from `NEXUS-147A/DESIGN.md`; B2 (training/new
native operation/internet evidence provider) remains separate and requires its
own approved scope/budget.

## Scope B1

Frozen direct-frozen NEXUS-136R4 model + native VM + frozen HRL Frontier. No
training, no weight changes, no external LLM, no internet.

```text
request / observation
  -> native attempt / public state
  -> derive EvidenceNeed candidates from native issue/state only
  -> encode candidate -> goal structural edges
  -> frozen HRL Frontier predicts reachability; unique max selects
  -> bounded evidence acquisition (supplied fact/observation/correction)
  -> separate evidence integrity ledger
  -> return to original objective; native verification or honest UNKNOWN
```

## Evidence planning probes

- `missing_world_fact`: question `how many blue apples does aster have?` on
  empty world -> native missing-world issue -> need `missing_world_fact` vs
  clarification alternative -> HRL selects missing fact -> supplied fact
  `aster blue apples 6` -> ledger VERIFIED -> native answer 6.
- `ambiguity_resolution`: new attribute surface `drem`, observation 0 partial
  `{blue,green}`; need `distinguishing_observation` vs clarification -> HRL
  selects observation -> supplied observation 1 -> progressive reconcile
  `resolved_unique blue` committed -> held-out query `q-drem-pears` answer 4.
- `unsupported_unknown`:
  - aggregate `I have 1 pen and 1 paper. how many items I have in total?`
    represented by structured `required_operation=aggregate_total`, absent from
    `quant086.ROLE_ORDER/QUESTIONS` native schema -> need
    `missing_native_operation` vs clarification -> HRL selects -> supplied
    definition recorded in ledger -> remains UNKNOWN/no arithmetic (honest
    phase-1 boundary; NL grounding + new native operation/training in B2).
  - `zup` category unknown observation -> `category_unknown` -> need
    `category_evidence_request` vs clarification -> HRL selects -> definition
    recorded but not executable equivalence -> remains UNKNOWN/no commit.
- `contradiction_resolution`: question `how many blue apples does aster have?`
  with two conflicting facts (5 vs 7) -> ledger INVALID contradiction -> need
  `resolve_contradiction` -> HRL selects -> withdrawal evidence `ev-corr`
  withdraws `ev-c2` -> final states `ev-c1`/`ev-corr` VERIFIED, `ev-c2`
  withdrawn -> native answer 5.

## Evidence integrity ledger (`evidence_integrity147b.py`)

Separate audit layer; states:
- `VERIFIED`: hash matches content, claim matches content, source declared,
  references present, no cycle/contradiction;
- `UNVERIFIED`: hash missing, source missing/unknown, missing reference;
- `MISSING`: referenced record absent;
- `INVALID`: hash mismatch, content-claim mismatch, circular reference,
  active contradiction.

Withdrawals remove targets from active evidence before contradiction checks.
Hash integrity is not truth; independent/external verification remains separate.
Fixtures cover all four states, including circular reference and contradiction.

## HRL selection honesty

Candidate evidence needs and candidate->goal structural edges are constructed
by transparent external Python harness code; frozen HRL Frontier predicts
reachability and selects unique maximum; ties/no reachable -> no selection (no
Python fallback). This is a bounded diagnostic; reproduction/selection is not
a superiority claim and native core hypothesis generation is not claimed.

## Gates / acceptance

- 16 NEXUS-136R4 sidecars unchanged, `core.unchanged()`, checkpoint hash,
  11/11 access regressions, native retention, frozen HRL config/calls;
- all probe checks across missing fact, ambiguity, unsupported, contradiction;
- unsupported probes produce no fabricated answer;
- all integrity fixtures and all four states observed;
- persisted evidence/plans/ledger contain no `expected`/`gold`/`heldout` keys;
- cold reload fresh process matches recomputed ledger/state;
- taxonomy fields, promotion NONE.

## Out of scope B1

Natural-language grounding for aggregate/meta dialogue, new native operation,
training/curriculum, internet evidence provider, CellBoundary code/dependency.
These are proposed for B2/B3 with separate owner approval.
