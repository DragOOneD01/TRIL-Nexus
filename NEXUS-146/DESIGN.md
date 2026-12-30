# NEXUS-146 design — Natural Language Evidence Acquisition

Comparative experiment after NEXUS-145B-R1. Read-only frozen model/checkpoints/
core; no extra training first stage; no external LLM/internet; taxonomy fields;
`promotion = NONE`.

## Motivation

145B-R1 discovered semantic categories from structured observations. NEXUS-146
tests how much of the same mechanism is accessible when the same evidence is
presented as bounded natural language / conversational turns / epistemic
degraded evidence.

## Arms

| Arm | Evidence presentation |
|---|---|
| A reference | structured observations identical to 145B-R1 |
| B natural | natural-language paragraphs expressing the same facts |
| C conversational | facts distributed over successive turns with pronoun resolution |
| D epistemic | incomplete, ambiguous, contradictory or unsupported natural evidence |

## Natural language evidence format (bounded)

For query/attribute/item/unknown observations:
`"Aster has five blue apples, five green apples and two red apples. How many
vora apples does Aster have? The answer is five."`

For action observations:
`"Aster has five red apples. Aster frin three red apples. Aster now has eight
red apples."`

Conversational version distributes those sentences as turns and replaces
owner names with pronouns resolved from the previous turn.

Arm D examples:
- missing observed answer: incomplete;
- `The answer is five or two.` ambiguous;
- two different initial quantities for same inventory: contradiction;
- relation sentence without supported verifier: incomplete/unsupported.

## Language-to-evidence interface (`language146.py`)

Transparent bounded parser (explicit interface schema; not a new learned
model, not a hidden solver, not phrase-to-answer lookup). It extracts only:
- initial world facts (`init` operations),
- normalized question/action utterance (number words -> digits),
- observed answer/final quantity.

It never reads category/answer expected labels; expected fields are
evaluator-only checks. Number-word normalization is required because the
frozen direct-frozen model uses digit quantities. Pronoun resolution is
conversation-context state (`he/she/they` -> last owner). On incomplete,
ambiguous or contradictory input it fails closed and produces no commit.

## Downstream cognitive mechanism (same for A/B/C)

NEXUS-145B harness loop:
- category hypotheses `{attribute,item,action,relation,unknown_concept}` with
  no role field supplied;
- retrieval from public observation worlds / frozen action lexicon;
- native verification via frozen direct-frozen model + VM;
- HRL contract planner schedules generate -> retrieve -> verify ->
  select/reconcile;
- frozen HRL Frontier candidate-local selection groups full-goal candidates
  by category; one category -> category_resolved; none -> category_unknown;
- final journal + query checks (vora refused, shen correct, frin correct) +
  cold reload in one fresh child process for all three arm journals.

## Gates / expected results

- A/B/C stage outcomes equal on all stages; Arm B/C extraction complete and
  equivalent to A for supported streams (`vora`,`shen`,`frin`,`flarg`);
  `beside` extraction incomplete but stage outcome category_unknown matches A.
- Arm D extraction statuses exactly incomplete/ambiguous/contradiction/
  incomplete and all results category_unknown/no commit.
- Query checks all arms; cold reload matches; integrity/native gates.
- capability_result=PASS if all scoped gates pass else PARTIAL; provenance
  VERIFIED if inventory/checkpoint/core integrity pass; promotion NONE.

## Scope/limits

Controlled natural-language templates, not unconstrained conversation;
relation category unsupported; capability/parser code remains external harness
(no native core hypothesis-generation claim); human semantic audit pending.
