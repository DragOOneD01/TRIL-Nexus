# NEXUS-146

Natural Language Evidence Acquisition comparative experiment (arms A-D).
Root TRIL-Nexus instructions apply; NEXUS-120..145B-R1 and all earlier
artifacts/runs remain read-only.

- **Arm A — reference**: structured observations identical to NEXUS-145B-R1.
- **Arm B — natural**: same evidence expressed in natural-language paragraphs.
- **Arm C — conversational**: same evidence distributed across successive
  conversational turns with pronoun resolution.
- **Arm D — epistemic**: incomplete, ambiguous, contradictory or unsupported
  natural-language evidence; expected fail-closed / no commit.
- Same downstream cognitive mechanism for A/B/C: NEXUS-145B category/hypothesis
  loop, HRL contract planner, frozen HRL Frontier selection, frozen
  direct-frozen model + native VM verification; no extra training in stage 1.
- Natural/conversational extraction uses a transparent bounded
  language-to-evidence parser (`language146.py`): explicit interface schema,
  no new neural model/classifier, no external LLM, no answer lookup; extracts
  only world/utterance/observed evidence, fails closed on
  incomplete/ambiguous/contradictory input.
- No training, no checkpoint changes, no external LLM, no internet.
- All 16 NEXUS-136R4 sidecars, `core.unchanged()`, NEXUS-090R1 access (11) and
  native retention checked read-only.
- Uses evaluation taxonomy fields `capability_result`, `provenance_status`,
  `promotion`; `promotion` remains `NONE`; human semantic audit pending.
- New outputs use fresh folders under `NEXUS-146/runs`.
