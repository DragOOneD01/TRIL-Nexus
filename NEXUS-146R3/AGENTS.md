# NEXUS-146R3

Live first-contact fix after NEXUS-146R2 first_contact.py was rejected as too
narrow. Root TRIL-Nexus instructions apply; NEXUS-120..146R2 and all earlier
artifacts/runs remain read-only (including entire NEXUS-090R4 stack, imported
read-only).

- Root cause acknowledged: NEXUS-146R2 `first_contact.py` used only the narrow
  NEXUS-136R4 concept model and a custom template parser requiring
  `<owner> has <number> <color> <item>` with six known items/four colors. It
  rejected first-person "I have ...", arbitrary item names and normal
  open-vocabulary speech, and ignored the already validated historical
  NEXUS-090R4 open-vocabulary Dialogue runtime.
- R3 `first_contact.py` reuses read-only `NEXUS-090R4/run.py` `verify`+`setup`
  and `Dialogue090R4`: first-person/keyed inventory claims, unfamiliar item
  names, quantities, corrections, definitions, contextual questions, pending
  objectives and persistent session snapshots; frozen NEXUS-090R1
  recovery-032.pt and historical core.
- No training, no weights changes, no external LLM, no internet, no hardcoded
  answer lookup.
- Honest limits kept visible: no learned identity/self-model; cross-item
  aggregate "items/things in total" is not supported by the validated core
  (per-item counts and same-item attribute sums are the supported route);
  out-of-contract input stays UNRESOLVED with explanation, no fabrication.
- `/about` reports transparent harness metadata only, not cognition.
- Taxonomy fields `capability_result=NOT_RUN` (exploratory live session, not a
  sealed exam), `provenance_status=VERIFIED/UNKNOWN`,
  `promotion=NONE`; human semantic audit pending.
- New outputs use fresh folders under `NEXUS-146R3/runs`.
