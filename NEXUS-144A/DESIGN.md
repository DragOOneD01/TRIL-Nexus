# NEXUS-144A design — read-only inventory and design input

Version line: NEXUS-144+ reserved for the natural-language problem; 144A is
read-only inventory/design only, no mechanism implementation and no training.

## Purpose

Before building autonomous hypothesis generation, inventory which existing
validated mechanisms can supply retrieval, hypothesis candidates, verification
planning, HRL selection, abstention and persistent memory, and identify what is
missing. The target cognitive flow is:

```text
unknown observation
  -> retrieve relevant concepts
  -> generate hypotheses through HRL
  -> plan verification
  -> native execution
  -> HRL Frontier selection / reconciliation
  -> acquire / revise / abstain
  -> persistent memory
```

NEXUS-144A does not implement this flow; it maps existing assets to each
stage and records gaps.

## Inventory contents (`inventory144a.py`)

Read-only scan of mechanisms across:
- concept-grounded language model: NEXUS-136R4/136R3 model, train helpers,
  corpus definitions;
- binding/lexical/associative memory: NEXUS-139/140 binding, NEXUS-118R1
  dynamic entity binding, NEXUS-079 semantic addressing, `nexus010` episodic
  memory/Journal/Index, NEXUS-078 grounded Engine, NEXUS-142/143 progressive
  reconcile/journals, NEXUS-141 consequence induction;
- Neural Cartography: NEXUS-083R2-B `cartography.py` (rectangle/displacement/
  context geometry) and `nexus019r1` geometry;
- HRL/Frontier/planning: `nexus021r1` contract graph/Composer, NEXUS-126
  `FrontierEvidenceSelector`, NEXUS-128 `LocalRelationalSelector`,
  `nexus039_frontier_core.FrozenFrontierEngine`, NEXUS-128R1 selector;
- competency acquisition/library: NEXUS-120 synthesis, NEXUS-122 whole-root
  library, NEXUS-123 deferred recovery, NEXUS-124 intermediate discovery,
  NEXUS-125/127 utility/relational selection;
- native VM/epistemic/recovery: `nexus015g`, `nexus015ir3`, `nexus012r6`,
  `nexus076r2`, `nexus076_e1`, NEXUS-090R1 access/gates, NEXUS-090R3 runtime;
- evidence streams/reports: NEXUS-142R2/143R1 probes and reports, NEXUS-140
  probes, NEXUS-136R4/128R3 reports, NEXUS-117R2 report;
- 16 NEXUS-136R4 checkpoint sidecar verification.

## Current capability vs gaps (summary)

1. **Unknown observation**: direct-frozen model parses substituted
   queries/utterances into candidate objectives; progressive streams provide
   structured observations. Gap: natural conversation extraction not
   implemented; observations are structured worlds + utterances + observed
   answers/finals.
2. **Retrieve concepts**: binding/alias journals, 010/078 associative memory
   and 079 AddressIndex, ConceptMemory prototypes, Neural Cartography
   diagnostics exist. Gap: no integrated native retrieval producing hypothesis
   candidates from an unknown observation; recent harnesses use predefined
   role surface lexicons.
3. **Generate hypotheses via HRL**: NEXUS-125-128 already have frozen HRL
   Frontier selection over evidence/relation graphs; NEXUS-128R3 reproduces
   external selection on 20 stages with 290 Frontier calls. Gap: hypothesis
   enumeration and graph-relation construction remain external Python harness
   code; native hypothesis generation not demonstrated.
4. **Plan verification**: HRL contract catalog/composer and NEXUS-078/090
   access/planning paths exist. Gap: no automatic native verification-plan
   generator for semantic hypotheses drawn from retrieval.
5. **Native execution**: native VM/Frontier executes and verifies objectives;
   integrity gates (core unchanged, 11 access regressions, retention) pass.
6. **HRL Frontier selection**: frozen selection works; reproduction does not
   show superiority. Causal audit (whether HRL discovers relations vs reads
   externally encoded match graph) is deferred to a separate audit.
7. **Acquire/revise/abstain**: pipeline-level concurrent hypotheses, narrowing,
   confirmation, contradiction retraction and no-commitment validated in
   NEXUS-142R2/143R1 and NEXUS-128R3. Gap: native core ownership of hypothesis
   generation/revision not demonstrated; general language abstention limited.
8. **Persistent memory**: 010/078/079 native memory primitives and isolated
   JSON journals exist. Gap: recent journals are harness files not unified
   with native 010/078 memory; autonomous memory-writing policy not defined.

## Proposed NEXUS-144B design (for separate owner approval, not implemented)

**Goal**: test a minimal bounded autonomous-hypothesis-generation loop using
reused mechanisms, without training historical core and without hardcoded
answer lookup.

Candidate approach:
- retrieval: use binding/lexical/ConceptMemory/address/cartography mechanisms
  to retrieve candidate concept anchors for an unseen observation;
- hypothesis generation: use a bounded contract catalog / competency
  mechanisms (HRL composer/Frontier or 124/128-style discovery) to produce
  explicit hypothesis candidates with provenance; no evaluator label in
  generation;
- verification planning: construct native verification contract/plan from
  retrieved hypotheses and public observations;
- native execution: frozen VM/Frontier executes candidate trials;
- selection/revise/abstain: reuse HRL Frontier selection/reconciliation with
  concurrent hypotheses, tie/no-reachable -> no commitment, contradiction ->
  retraction;
- persistent memory: write isolated journal and test cold reload;
- causal controls: compare against external enumeration baseline and include
  graph/relation permutation or ablation to test attribution (deferred audit
  can be prerequisite gate before any superiority claim).

**Acceptance criteria proposal**:
- all integrity/native gates unchanged (16 sidecars, core.unchanged, 11 access,
  retention);
- fresh unseen probes separated from study/dev; no gold labels in generation;
- exact behavior on answerable + abstention/contradiction cases, no forced
  wrong commits;
- provenance for every hypothesis, no hardcoded phrase-to-answer mapping;
- no external LLM/internet; human semantic audit remains pending; `promotion
  = NONE`;
- hypothesis generation must be demonstrably from reused mechanisms, not just
  renamed external enumeration.

## Scope of 144A

Read-only inventory script (`run.py`), static flow map, no inference/training/
network. `promotion = NONE`.
