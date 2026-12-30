# NEXUS-128R1 — FAIL

Production promotion — none.
Revision of NEXUS-128: alternative candidate-local HRL Frontier selection solution for progressive evidence hypotheses; not NEXUS-144 (natural-language numbering reserved).
Read-only model/checkpoints and progressive streams; no training; no external LLM; no internet.
promotion — `NONE`.

## Error

```text
Traceback (most recent call last):
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-128R1\run.py", line 354, in main
    emit('HRL_CONFIG', config)
TypeError: log.<locals>.emit() takes 1 positional argument but 2 were given

```

## Scope and limits

- This is NEXUS-128R1, a revision of NEXUS-128, not NEXUS-144; natural-language numbering from 144 onward is untouched.
- Hypothesis enumeration and native behavior trials remain external harness code (as in NEXUS-128); selection/reachability uses frozen HRL Frontier candidate-local relational graphs with no Python ranking/fallback.
- Candidate anchors are public observations reproduced by that candidate native behavior; goals are all public observation IDs; relations are public behavior-consistency links among reproduced observations. Expected evaluator labels are not passed to selection.
- Full-goal HRL ties are retained non-exclusively (revision readout for hypotheses); no full-goal candidate -> inconsistent/no commitment.
- Frozen HRL checkpoints, direct-frozen NEXUS-136R4 checkpoint and historical core are read-only; no training/LLM/internet; human audit pending; promotion `NONE`.

