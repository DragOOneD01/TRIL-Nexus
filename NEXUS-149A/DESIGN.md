# NEXUS-149A — Academy Phase B design (independent general competencies)

## Parent / lineage correction

Primary model is the latest validated direct-frozen **NEXUS-136R4** concept
lineage (`NEXUS-136R4/runs/concept-acquisition-v1/arms/direct-frozen/step-2048.pt`).
NEXUS-090R4 was only a historical secondary route in 148B; it is not the
primary model going forward. Historical VM/HRL/memory modules are reused
read-only as generic infrastructure.

## What 148B told us

Zero-shot GSM8K diagnostic (50 hash-fixed official train rows; test untouched):
- `nexus136r4`: 0/50, 43 `abstained` (`unresolved_argument_binding`),
  7 `parse_failure`; fast (~0.018s/problem);
- `nexus090r4`: 0/50, 50 abstained; slow (~9.8s/problem).
Interpretation: no integrated general math problem solver; missing
language-to-structure interface, extended arithmetic operations, and
multi-step planning/composition.

## Phase B direction — general competencies, not benchmark fitting

No training on GSM8K test/diagnostic; no benchmark-specific rules, parser,
lookup, hidden solver, external LLM or internet oracle. Curriculum independent
of GSM8K; results measured later on the unchanged diagnostic/exam.

1. **Math-language interface (new versioned module)**
   - raw problem text -> quantities, entities, relations, target query and
     proposed operations, with provenance and fail-closed abstention.
   - learned grounding from general curriculum; bounded explicit schema allowed
     only as interface, never answer lookup.
2. **Extended native arithmetic operations (new versioned extension)**
   - mul/div/fractions/ratios/unit conversion implemented as a new versioned
     operation module/evaluator; historical native core untouched.
   - native verification/selfchecks, missing inventory/underflow fail closed.
3. **Multi-step planner / working memory**
   - state updates, goal decomposition, intermediate results, verification,
     rollback and error recovery; HRL/Frontier remains authority; evidence
     needs from 147B-1 reused.
4. **Semantic grounding / new concept acquisition**
   - independent curriculum for lexical/quantity/operation concepts; reuse
     145B/146R2/147D observability and evidence integrity; no synthetic-only
     claims.
5. **Evaluation & audit**
   - same 148B diagnostic subset excluded from training; per-case observability
     and recomputation; preregistered gates/validity; sealed official GSM8K
     test only once after freeze.

## Proposed NEXUS-149B bounded first increment

- Implement general math-language probe + extended arithmetic operation
  extension + independent curriculum generator/evaluator (dev split) without
  touching GSM8K data.
- Train only new isolated modules/checkpoints on independent curriculum; retain
  historical checkpoints and retention gates.
- Re-run 148B diagnostic unchanged; report improvement honestly; final test
  sealed.
- Budget: bounded training on owner GPU; exact update cap fixed before run;
  early-stop dev utility reused; promotion NONE; human audit pending.
