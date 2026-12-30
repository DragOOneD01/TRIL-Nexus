# NEXUS-139 design — Steps A, B, C with direct-frozen

## Starting point

NEXUS-137/138 selected `direct-frozen` (NEXUS-136R4 direct curriculum, frozen
native core, no trainable adapter) as the stable winner on harder diagnostics.
Both tests exposed two missing capabilities: in-context acquisition of a new
surface/form and justified abstention. NEXUS-139 follows the approved A/B/C
direction without retraining and without modifying historical artifacts.

## Step A — read-only component inventory

`inventory139.py` checks presence, SHA-256 and interface markers for the
native components relevant to bounded acquisition and library reuse:
- NEXUS-136R4/R3 model + NEXUS-136 train helpers + corpus definitions;
- NEXUS-078 grounded acquisition Engine (journal, acquire/apply, abstention);
- NEXUS-090R1/R3 HRL/Frontier runtime, access and 11 access gates;
- native formal VM/IR, epistemic, memory, reconsideration, Academy modules;
- NEXUS-120/121/122 bounded synthesis/library experiments (design reference);
- historical public web/safe search modules (not invoked; not an oracle).

It also records all 16 NEXUS-136R4 checkpoint sidecar checks.

## Step B — bounded contextual lexical binding

`probes139.py` has six episodes. Each gives an explicit definition context
(`X means Y.`, where `Y` is in the model vocabulary and `X` is OOV) and a
calibration query/world. `binding139.acquire_binding`:
1. requires exactly one unknown surface across definition + calibration query;
2. collects candidate concept words from known tokens in the definition;
3. substitutes each candidate into the calibration query, parses it with the
   frozen direct-frozen model, and executes it natively with HRL/Frontier;
4. persists only a unique natively executable alias with provenance and
   calibration trace (no held-out answer storage).

Held-out reuse queries are evaluated on 12 queries before binding (baseline),
after binding, and in a cold child process after reloading only the journal.

## Step C — bounded alias-library reuse

`stepc139.py` gives five chain definitions that refer to Step B aliases
(`azure means cobalt.`, `presents means gains.`, `containers means crates.`,
`pale means amber.`, `handbags means totes.`). Without a library, each has two
unknown surfaces and remains unresolved. With the Step B library, aliases
resolve transitively and the calibration query is expanded, parsed by the
frozen model and verified natively; successful bindings extend the isolated
library. Eight held-out compositional queries combine multiple acquired
surfaces and are scored with no bindings (baseline), with the library, and
after cold reload.

This is a bounded lexical alias/library reuse test, not DreamCoder-scale
program synthesis or autonomous concept induction; it tests whether already
acquired lexical abstractions can be reused to acquire subsequent ones and
compose them.

## Gates and limits

All 16 NEXUS-136R4 checkpoint sidecars must stay intact; historical core must
stay unchanged; 11 NEXUS-090R1 access regressions and native retention are
checked read-only. No training, no external LLM, no internet; `promotion`
remains `NONE` and human semantic audit remains pending.
