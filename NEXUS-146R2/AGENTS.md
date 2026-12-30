# NEXUS-146R2

Unseen-surface / unseen-phrasing generalization after NEXUS-146R1, plus a
bounded live first-contact session harness. Root TRIL-Nexus instructions apply;
NEXUS-120..146, 146R1 and all earlier artifacts/runs remain read-only.

- **Experiment arms A-D** (fresh surfaces never used before):
  - glim (attribute), tora (item), nax (action), fep (unknown), bex (relation);
  - Arm A reference: structured observations (common format, no role field);
  - Arm B natural: unseen paraphrases (owns/holds/keeps, started with,
    singular item words, the total is / that gives, afterwards / finally /
    in the end, question-first and answer-before-question orders, do they
    have -> does owner have);
  - Arm C conversational: same evidence across turns with they/she pronouns;
  - Arm D epistemic: incomplete, ambiguous, contradictory, unsupported ->
    expected fail-closed / no commit.
  - Same downstream cognitive mechanism for A/B/C: NEXUS-145B
    category/hypothesis loop, HRL planner, frozen HRL Frontier selection,
    frozen direct-frozen model + native VM; no extra training.
- **Live first-contact** (`first_contact.py`): interactive bounded prompt where
  the owner types teaching evidence, inventory statements and direct questions
  (acquired or known words). Uses the same frozen model/loop/Frontier and the
  same transparent bounded language interface; refuses out-of-grammar input
  fail-closed with notes, never fabricates.
- **Transparent language interface** (`language146r2.py`): explicit bounded
  schema adapter (not a learned model, not an LLM, not an answer lookup); it
  only extracts facts/utterance/observed evidence and normalizes bounded
  paraphrases to frozen-model canonical templates; never reads expected labels.
- No training, no checkpoint changes, no external LLM, no internet.
- All 16 NEXUS-136R4 sidecars, `core.unchanged()`, NEXUS-090R1 access (11) and
  native retention checked read-only by the experiment; live session checks
  inventory/markers and checkpoint/core integrity at start and end.
- Taxonomy fields `capability_result`, `provenance_status`, `promotion`;
  `promotion` remains `NONE`; live session is exploratory (`NOT_RUN` for
  capability, no sealed exam); human semantic audit pending.
- New outputs use fresh folders under `NEXUS-146R2/runs`.
