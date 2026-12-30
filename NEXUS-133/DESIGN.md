# NEXUS-133 design — transfer beyond the contract-v3 study surface

## Question

Does the frozen NEXUS-132 model preserve its behavior and fine-relation
meaning when inputs move beyond the exact study templates and predicate
lexemes?  This is a diagnostic, not a promotion and not a new training run.

## Frozen assets

Read-only NEXUS-132 run `runs/contract-v3-v1`:

- `parse-step-0512.pt` — Stage-A parse anchor / verifier;
- `reverse-step-0512.pt` — active reverse checkpoint.

Sidecar SHA-256 is verified before and after; the frozen historical core is
checked unchanged.  No optimizer or weight update is performed.

## Probe families

1. **In-domain controls**: all 56 v3 templates, two fresh rows each, canonical
   verbs, fresh entity/constraint/quantity vocabularies disjoint from NEXUS-132
   splits and probes.
2. **Held-out combination**: fresh negative `which` containment rows for
   `@enclosure` (the NEXUS-132 held-out combo).
3. **Unseen lexemes**: unseen English verbs mapped to the eight relations in
   an evaluation-only rubric.  Probe templates keep canonical syntax so the
   variable is lexical relation realization, not syntax.
4. **Unseen-lexeme contrast pairs**: same roles/quantity/template, different
   unseen relation verb; tests relation distinction.
5. **Paraphrases** with canonical verbs:
   - benign extra word before predicate or trailing phrase;
   - hard extra word between verb and quantity; trailing words in a `how many`
     question (these deliberately move the structural predicate position).
6. **Ambiguity** probes: container/person subjects with polysemous predicates;
   no single contract reading is assumed, so these are not scored as ordinary
   exactness and expose forced commitment / lack of abstention.
7. **Multi-relation** probes: two clauses with two fine relations; contract-v3
   component emits one frame only, so these expose the single-frame boundary.

## Metrics

- parser variants: `structural` (primary NEXUS-132 mask), `entity_mask`
  (study entity mask), `raw_no_mask` (no mask);
- parse exact, relation exact, constraints exact, arguments exact;
- greedy and beam realization verified by the frozen Stage-A anchor parser;
- relation exact, lexeme preserved, exact text;
- contrast-pair both-exact and distinctness;
- out-of-contract forced commitments and attempted abstention support;
- human semantic audit CSV with pending labels.

No loss/gradient is evaluated or used.  Human semantic labels remain pending
and are not replaced by parser confidence.

## Why HRL Frontier is deferred

NEXUS-133 isolates the language-transfer variable.  Calling HRL Frontier here
would confound parser/realizer transfer with Frontier evidence selection and
recovery.  The Frontier handoff protocol is specified in `HRL_NEXT.md` for
NEXUS-134, after NEXUS-133 results are available.
