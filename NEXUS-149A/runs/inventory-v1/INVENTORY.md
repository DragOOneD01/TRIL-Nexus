# NEXUS-149A — Academy Phase B inventory/design input

- Components scanned: `25`
- All present: `True`
- All markers OK: `True`
- All 16 NEXUS-136R4 sidecars unchanged: `True`
- Baseline artifacts present: `True`
- Parent checkpoint: `32540e9f0e7ecb7336644cf808f3e90da38074f4f25f7576941a985d3c4b5ea9`

## Lineage

Primary parent is the latest validated direct-frozen NEXUS-136R4 lineage (checkpoint step-2048). NEXUS-090R4 was only a historical secondary route in 148B and is NOT the primary model for Academy Phase B. Historical VM/HRL/memory mechanisms are reused read-only as generic infrastructure.

## GSM8K baseline

- `{'score': '0/50 both routes; 100% abstention', 'route_136r4': '43 unresolved_argument_binding + 7 parse_failure', 'diagnosis': 'no general math-language interface, extended arithmetic, or multi-step planner integrated'}`

## Phase B targets

- general math-language interface: raw text -> quantities, entities, relations, goal, operations (independent curriculum)
- extended versioned native arithmetic operations: mul/div/fractions/ratios/units with native verification
- multi-step planner/working memory with verification, rollback, evidence need and error recovery (HRL/Frontier authority)
- semantic grounding/new concept acquisition from independent material
- same frozen GSM8K diagnostic after training; test only after freeze

## Non-negotiable

No fitting to GSM8K/test/diagnostic; no benchmark-specific rules, parser, lookup or hidden solver; no external LLM/internet at eval; train general competencies from independent curriculum; publish honest development-stage results including 0/low scores.

