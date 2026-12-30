# NEXUS-146R1

Fix for NEXUS-146 presentation-generation StopIteration. Root TRIL-Nexus
instructions apply; NEXUS-120..146 and all earlier artifacts/runs remain
read-only.

- R0 error: `probes146.build_presentations` treated the relation control
  utterance `the boxes are beside the cups` as an action because it contained
  the surface `beside`; the action branch tried to read a digit quantity and
  raised `StopIteration`.
- R1 fix: action-presentation branch now requires both the surface token and a
  digit quantity; non-action utterances use the generic inventory + utterance
  + answer presentation. Arm D epistemic probes and all other logic unchanged.
- Reuses NEXUS-146 run/language/inventory modules read-only; failed R0 run
  preserved.
- Taxonomy fields capability_result/provenance_status/promotion; no training/
  LLM/internet; `promotion = NONE`; human audit pending.
- New outputs use fresh folders under `NEXUS-146R1/runs`.
