# NEXUS-146R2 — Live first-contact session

Exploratory bounded interactive session; not a sealed exam.
capability_result — `NOT_RUN` (interactive session; no sealed exam)
provenance_status — `VERIFIED`
promotion — `NONE`

## Session

- Output folder: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-146R2\runs\first-contact-1`
- Turns: `2`
- Actions: `{"query_refused": 1, "refused": 1}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136R4\runs\concept-acquisition-v1\arms\direct-frozen\step-2048.pt`; integrity start `True`; unchanged end `True`
- Historical core unchanged end: `True`
- All 16 checkpoint sidecars unchanged end: `True`
- Inventory/interface markers OK: `True`

## Acquired journal at end

(no committed surface at end)

## Turn log

| # | Input | Action | Result |
|---:|---|---|---|
| 1 | Hellom I am Dragos, your creator. Who am I? And what can you say about you? | `refused` | unsupported question form (fail-closed): unrecognized sentence: Hellom I am Dragos, your creator.; unsupported question form: Who am I?; unsupported question form: And what can you say about you? |
| 2 | I have 10 boxes and 10 pinguins. How many items I have in total? | `query_refused` | no world facts for owner 'in'; provide an inventory statement first |

## Scope and limits

- Live bounded interface using language146r2.py (transparent schema; no new neural model, no LLM, no internet, no answer lookup).
- Same frozen direct-frozen model/checkpoint, native VM, NEXUS-145B category/hypothesis loop and frozen HRL Frontier selection as the arms; no training.
- Evidence remains controlled grammar; unconstrained natural language is not understood and is refused fail-closed with notes.
- Relation category remains unsupported; capability/hypothesis code remains external harness; no native core hypothesis-generation claim; human semantic audit pending; promotion `NONE`.

