# NEXUS-146R1 design

Minimal immutable fix for NEXUS-146 presentation generation.

## Cause

NEXUS-146 `probes146.build_presentations` action branch checked only
`surface in utterance.split()`. The relation control observation has surface
`beside` and utterance `the boxes are beside the cups`, so it entered the
action branch and `next(int(token) ... if digit)` raised `StopIteration`.

## Fix

R1 requires `surface in tokens and any(token.isdigit() for token in tokens)`
for the action branch. Non-action relation/unknown observations use the
generic inventory + utterance + answer natural/conversational presentation.
No downstream logic, parser, arms/gates or taxonomy changed. R0 run preserved.
