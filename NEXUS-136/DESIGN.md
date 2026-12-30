# NEXUS-136 design — concept-grounded acquisition

## Hypothesis

Language learning should be grounded in reusable learned concepts and in
HRL/Frontier participation, not only in sentence→frame transducer loss.
The NEXUS-136 experiment tests whether a learned concept memory + lexical
association + HRL grounding adapter improves objective discovery and native
execution on held-out compositions of seen concepts.

## Priorities from the owner

- Test both HRL modes: frozen native architecture and trainable variant.
- Budget 2048 updates per arm; two curriculum arms: concept-first vs direct.
- First domain: the existing formal native inventory/quantity/attribute/action
  domain with learned concepts (objects, colors, actions, temporal objectives).

## Corpus

`corpus136.py` generates:

- concept facts: identity/category/property/contrast/inverse;
- sentence/objective rows for current/initial queries and add/sub statements,
  with alternative action expressions and copyable quantities;
- study: all concept words, only 18 of 24 attribute-item pairs;
- development/examination: disjoint held-out attribute-item pairs composed of
  concepts already seen in study;
- native world/objective/expected-answer records are sealed and used only by
  the evaluator/native verification, not passed to inference.

## Model

- `ConceptMemory`: learned concept prototypes + relation/fact heads;
- `Factor136`: 128x2 transformer encoder over tokens; lexical head mapping token
  states to concept prototypes; action/item/attribute slot attention against
  concept prototypes; owner/quantity pointer heads;
- candidate generation top-k from model concept distributions;
- `HRLAdapter` (trainable mode only): reranks candidate objectives using
  concept embeddings, text state and candidate log-probabilities;
- native HRL/Frontier is used to execute/verify the selected objective; old
  native core weights remain frozen and `core.unchanged()` is required.

## Training

- `concept_first`: concept facts first, then simple forms, then alternate
  expressions and full composition;
- `direct`: all training rows uniformly from step 1;
- two HRL modes: `frozen` (no adapter; top model candidate) and `trainable`
  (new HRL grounding adapter trained jointly with ranking loss);
- 4 arms x 2048 updates; checkpoints at 256/512/1024/2048; development
  selection on objective exactness/native execution/native answer only;
- no training of historical native core weights; no external LLM.

## Evaluation

- cold separate-process exam on held-out concept compositions;
- metrics: candidate recall, selected objective exact, native execution,
  native answer correct; by action/template;
- 11 NEXUS-090R1 native access regressions and existing retention checks;
- historical core/checkpoint integrity;
- `promotion=NONE`; synthetic diagnostic only.
