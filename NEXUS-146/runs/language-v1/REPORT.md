# NEXUS-146 — FAIL

Production promotion — none.
Natural Language Evidence Acquisition comparative arms A-D: structured reference vs natural vs conversational vs epistemic evidence with the same downstream cognitive loop.
Read-only model/checkpoints; no training; no external LLM; no internet.
capability_result — `FAIL`
provenance_status — `UNKNOWN`
promotion — `NONE`.

## Error

```text
Traceback (most recent call last):
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-146\run.py", line 574, in main
    presentations = build_presentations(reference_streams)
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-146\probes146.py", line 96, in build_presentations
    quantity = next(int(token) for token in utterance.split()
StopIteration

```

## Scope and limits

- Arm A uses structured observations identical to NEXUS-145B-R1; Arm B expresses the same evidence in natural-language paragraphs; Arm C distributes it across conversational turns with pronoun resolution; Arm D provides incomplete/ambiguous/contradictory/unsupported evidence expected to fail closed.
- Natural/conversational extraction uses a transparent bounded language-to-evidence parser (language146.py): explicit interface schema, no new neural model, no LLM, no answer lookup; parser details/failures are reported. It extracts only evidence facts/utterance/observed value, never category/answer labels.
- Same downstream cognitive mechanism for A/B/C: NEXUS-145B harness category/hypothesis loop, HRL planner and frozen HRL Frontier selection, frozen direct-frozen model + native VM verification; no extra training.
- Arm D incomplete/ambiguous/contradictory evidence fails closed at extraction -> no commit; no forced category.
- Evidence is still controlled natural-language templates, not unconstrained open conversation; relation category remains unsupported; capability code remains external harness; no native core hypothesis-generation claim; human semantic audit pending; promotion `NONE`.

