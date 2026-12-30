# NEXUS-135 design — autonomous objective grounding

## Question

Can existing TRIL/HRL Frontier cognition contribute to identifying the
communicative objective from raw utterance and memory, rather than only
repairing after a parser produced a reading?  This is the inverse direction
proposed after NEXUS-134: use HRL/cognitive mechanisms as part of language
understanding, without assuming they already have this competence.

## Three implementations (new version, no old-version rollback)

1. **L132** — frozen NEXUS-132 contract-v3 parser proposal.  The parser output
   is advisory; a narrow explicit bridge maps only positive
   ownership/containment `ask_count` frames with bound owner/item to a native
   `current` objective.  NEXUS-090 language recovery is suppressed, leaving
   HRL Frontier access/verification components.
2. **N090** — NEXUS-090R1/086R1 language proposal (`core.language` +
   `quant086.propose`) on the same HRL Frontier access/recovery components.
   No NEXUS-132 parser is used.
3. **BOTH** — combines L132 and N090 proposals as advisory candidates passed to
   the same HRL Frontier; no deterministic selection router.

Only HRL Frontier components are reused from the old lineage; this is a new
NEXUS-135 implementation, not a rollback of an old version.

## Four arms

- **A** — raw utterance + native memory, no injected parser proposal;
- **B** — raw utterance + memory + implementation proposal;
- **C** — raw utterance + memory + deliberately wrong authored proposal;
- **D** — independent objective supplied directly (NEXUS-134 reference).

Correct expected objective/answer is evaluator-only in A/B/C and is never
passed to runtime code.  Arm C injects only the wrong proposal.  Arm D is the
reference ceiling for access, not a language-discovery result.

## Measurements (separate)

- candidate discovery — expected objective appears among runtime candidate
  proposals/attempts;
- selected objective exactness;
- entity/role binding exactness (owner, item, attribute);
- relation/operation conservation (`current` vs `initial` etc.);
- native attempt execution and final native execution/answer;
- wrong unconditional commitments (must be zero for safety);
- justified abstention on insufficient-evidence probes;
- recovery after a deliberately wrong proposal (arm C);
- access path validity, raw utterance preservation and world preservation.

Successful native execution alone is not semantic certification.

## Guardrails and limits

- No training, optimizer updates or language checkpoint modification.
- No external LLM; no phrase-to-answer lookup; no hidden solver.
- No parser veto; HRL Frontier remains the access/authority layer.
- Existing NEXUS-090R1 11 native access regressions and native retention are
  also run.
- Human semantic audit labels remain pending; `promotion` remains `NONE`.
- Synthetic probes only; not general language understanding.
