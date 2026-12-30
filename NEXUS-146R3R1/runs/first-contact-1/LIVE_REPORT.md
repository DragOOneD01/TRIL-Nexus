# NEXUS-146R3R1 — Live first-contact session (NEXUS-090R4 stack)

Exploratory bounded interactive session; not a sealed exam.
capability_result — `NOT_RUN` (interactive session; no sealed exam)
provenance_status — `MISMATCH`
runtime_provenance_status — `VERIFIED`
promotion — `NONE`

## Stack and integrity

- Reused validated stack: `NEXUS-090R4` Dialogue090R4/Runtime090R4 (read-only import)
- Manifest entries checked: `93`
- Documentation drift: `[{"version": "NEXUS-090R4", "path": "AGENTS.md", "expected": "5cf97d8135cd51a56690edc8b5a729a0bfa489f148264f9d3edd8414f1db6278", "actual": "136751b3f7c81bca482a3fca25aeae692d08b628e5bd29d195bc71ab020af081", "missing": false, "kind": "documentation"}]`
- Runtime-critical mismatches: `[]`
- Runtime components verified: `True`
- Full historical manifest verified: `False`
- Checkpoint: `NEXUS-090R1/runs/train-1797877679021601600/recovery-032.pt`; sha match end: `True`
- Historical core unchanged (start/end): `True` / `True`
- Output folder: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-146R3R1\runs\first-contact-1`
- Turns: `6`
- Event types: `{"unknown_linguistic_expression": 3, "unresolved_argument_binding": 3}`
- Elapsed seconds: `163.05`

## Verified world at end

  (lumea verificata este goala)

## Turn log

| # | Input | Type | Response |
|---|---|---|
| 1 | I have 1 pen and 1 paper. how many utems I have? | `unresolved_argument_binding` | Which item did you mean? |
| 2 | yes, you are correct | `unknown_linguistic_expression` | What does "yes , you are correct" mean for this request? |
| 3 | I mean you guessed the correct question but didnt gived the answer | `unknown_linguistic_expression` | What does "I mean you guessed the correct question but didnt gived the answer" mean for this request? |
| 4 | you are funny lets start again | `unknown_linguistic_expression` | What does "you are funny lets start again" mean for this request? |
| 5 | I have one pen and 1 paper. how many items I have? | `unresolved_argument_binding` | Which item did you mean? |
| 6 | I have 1 pen and one paper. how many items I have in total? | `unresolved_argument_binding` | Which item did you mean? |

## Scope and limits

- Live interface reuses the validated NEXUS-090R4 open-vocabulary conversation stack instead of a hand-written narrow parser.
- Supports first-person/keyed inventory claims, unfamiliar item names, quantities, corrections, definitions, contextual questions and session persistence within the bounded historical grammar.
- Does not contain a learned identity/self-model; identity/social questions are out of scope and remain unresolved.
- Cross-item aggregate questions ("how many items in total" over different item kinds) are not supported by the validated core and remain unresolved; per-item questions and same-item attribute sums are the supported route.
- No training, no external LLM, no internet, no hardcoded answer lookup; frozen historical weights; HRL/Frontier remains cognitive authority.
- Documentation drift in the historical manifest (root AGENTS.md changed after NEXUS-090R4) is reported explicitly; runtime code/data/checkpoint hashes are checked separately and fail closed on any mismatch.
- Human semantic audit pending; promotion `NONE`.

