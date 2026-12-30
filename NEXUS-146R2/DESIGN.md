# NEXUS-146R2 design

## Motivation

NEXUS-146R1 passed arms A-D with `vora/shen/frin/flarg/beside` and controlled
natural templates. R2 tests whether the same mechanism transfers to **new
invented surfaces** and **unseen bounded paraphrases**, still with no training,
no LLM and no internet. After R2 the owner can run a live bounded
"first contact" interactive session with direct questions.

## Experiment arms

| Arm | Content |
|---|---|
| A reference | structured observations, same common format, no role field |
| B natural | same evidence in unseen natural paraphrases |
| C conversational | same evidence across successive turns with they/she pronouns |
| D epistemic | incomplete, ambiguous, contradictory or unsupported evidence |

New surfaces and reference streams:

- `glim` (attribute): partial {blue,green} -> resolved_unique {blue} ->
  contradiction -> category_unknown + retraction;
- `tora` (item): partial {boxes,cups} -> resolved_unique {cups} -> confirmed;
- `nax` (action): effect_resolved `add`, surfaces {gets,receives};
- `fep` (unknown): category_unknown, no commit;
- `bex` (relation control): category_unknown, no commit.

## Unseen natural/conversational variations (B/C)

- inventory verbs: owns / holds / keeps; `started with`; singular item words
  (`one blue apple`, `one blue box`, `one blue cup`) normalized to corpus
  plurals;
- answer cues: `The answer is ...`, `The total is ...`, `That gives ...`;
- final cues: `now`, `afterwards`, `finally`, `in the end`;
- sentence orders: question first, answer before question, split inventory;
- pronouns: `they` / `she` resolved to last owner; `do they have` normalized
  to `does <owner> have`;
- number words up to 99 (`ninety nine`) and digits.

## Language-to-evidence interface (`language146r2.py`)

Transparent bounded schema adapter (not a learned model, not an LLM, not an
answer lookup). It extracts only observation facts, canonical utterance and
observed value; normalizes bounded paraphrases to frozen-model canonical
templates; never reads expected category/answer labels. Fail-closed on
incomplete, ambiguous or contradictory input. `detect_surfaces` is a live-only
heuristic to find candidate new words in typed text (experiment arms pass the
surface explicitly).

## Downstream mechanism (A/B/C identical)

NEXUS-145B harness loop: category hypotheses {attribute, item, action,
relation, unknown_concept} with no role field; candidate retrieval from public
observation worlds / frozen action lexicon; frozen model parse of substituted
utterance + native VM verification; HRL contract planner schedule; frozen HRL
Frontier candidate-local selection; journal + query checks (`q-glim-pears`
refused, `q-tora-cups` correct, `q-nax-pens` correct); cold reload in a fresh
process for A/B/C.

## Acceptance / rejection

- capability_result=PASS only if all R2 gates pass: inventory/markers, all 16
  sidecars, core unchanged, native access 11/11, retention, frozen HRL config
  and calls, A/B/C stage checks, B/C supported extraction complete+equivalent,
  A/B and A/C outcome match on all stages, D extraction status + no commit,
  query checks all arms, cold reload matches/fresh/unchanged, journals without
  answer/expected keys; else PARTIAL.
- provenance_status=VERIFIED only if inventory/checkpoint/core integrity pass;
  else UNKNOWN. promotion stays NONE.
- Any failure of a gate is reported honestly in REPORT.md; no promotion.

## Live first contact (`first_contact.py`)

Bounded interactive prompt with session state:
- journal (committed category entries), observations per surface, last result
  per surface (for progressive partial/resolved/retracted behavior);
- remembered world facts per owner (from inventory statements and evidence),
  used for direct questions and for completing conversational evidence when a
  later turn omits the inventory;
- last owner context for pronoun resolution across turns;
- commands /help /examples /state /reset /quit; transcript saved as JSONL and
  final LIVE_REPORT.md + summary.json + journal.json.
Queries use native VM evaluation; acquired surface queries use consensus over
compatible surfaces (attribute/item) or action substitution + native execution
(action). Unknown/partial/retracted surfaces are refused (no forced answer).
Out-of-grammar input is refused with extractor notes.

## Limits

Controlled bounded grammar, not open conversation; relation category remains
unsupported; capability/hypothesis code remains external harness; no native
core hypothesis-generation claim; no training; human semantic audit pending;
`promotion = NONE`; live session is exploratory (`capability_result = NOT_RUN`).
