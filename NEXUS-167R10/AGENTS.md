# NEXUS-167R10

Integrated L/W/P/C/S diagnostic baseline over the frozen NEXUS-167R9 runtime
(read-only chain R5→R6→R7→R8→R9). Diagnostic only; root TRIL-Nexus
instructions apply; all earlier versions/runs/artifacts read-only; no earlier
file edited.

- **~100 fresh diagnostic items** in `exams167r10.py`, seeded independently,
  with new structure ref-id prefixes (`rp*`/`rb*`) and fresh unseen/
  ungrounded word samples; verified disjoint from R9 public exam payloads.
- **Blocks / failure taxonomy**:
  - D1 lexical unknown (~15): unknown/non-letter words → abstain expected;
    overaccept attributed to Stage-W lexical knowledge;
  - D2 known-word semantic gap (~15): known R6 words ungrounded in R9
    lexicon (word + structure queries) → abstain expected; overaccept
    attributed to Stage-S lexicon coverage (not reasoning);
  - D3 semantic claims (~20 true/false): word/bound semantic claims →
    verified True/False; failure attributed to semantic relation
    interpretation;
  - D4 semantic composition (~20: hierarchy/binds/case variants): exact
    semantic tree; failure attributed to composition;
  - D5 semantic-constrained reasoning (~20: reconstruct/repair unique +
    ambiguous/no-match): reasoning/verification failure taxonomy;
  - D6 structural control (~10): frozen R8 structure composition; failure
    attributed to structural foundation.
- **No promotion threshold**: `capability_result=DIAGNOSTIC_ONLY`,
  `status=DIAGNOSTIC_COMPLETE` when protocol/integrity gates pass (not based
  on accuracy), `promotion=NONE`; writes `diagnostic-baseline.json` for R11+.
- **Frozen baseline integrity**: L/W/P/C/S competences re-executed read-only
  on original public exams with bit-identical predictions; all frozen
  artifact SHA-256 checked before/after; fresh reload of frozen chain/lexicon
  must reproduce deterministic predictions; no tuning, no training, no new
  semantic entries, no external adapter/LLM/network/raw question text;
  historical lineage/core/checkpoints/native-access 11/11/retention gates
  read-only; human semantic audit pending.
- **Scope honesty**: current runtime has 24 opaque typed semantic atoms over
  180 learned word concepts; this diagnostic measures current-layer behavior
  and failure attribution, not general English/reasoning competence.
