# NEXUS-143

Role-aware progressive semantic differentiation across attributes, items and
actions on direct-frozen NEXUS-136R4 (read-only). Root TRIL-Nexus instructions
apply; NEXUS-120..142R2 and all earlier artifacts/runs remain read-only.

- **Step A**: read-only inventory + role/attribution audit via NEXUS-142
  wrapper; all 16 NEXUS-136R4 checkpoint sidecars checked.
- **Roles tested**:
  - `zorb` (attribute): no evidence -> partial `{blue,green}` -> resolved
    unique `{blue}` -> contradictory evidence -> `inconsistent` + retracted
    (final journal absent);
  - `quill` (item): no evidence -> partial `{boxes,cups}` -> resolved unique
    `{cups}` -> confirmed `{cups}` (final journal retained);
  - `blims` (action): no evidence -> `effect_resolved add {gets,receives}` ->
    confirmed -> contradictory evidence -> `inconsistent` + retracted; shows
    the synonymy ceiling (two action surfaces share native add semantics).
- Evidence remains structured independent evidence (world + query substitution
  + observed answer, or initial state + action utterance + observed final);
  unconstrained natural-conversation extraction is not claimed.
- Hypothesis enumeration/update remains external Python capability code; frozen
  model parses substituted utterances; native VM executes/verifies. No native
  HRL hypothesis generation is claimed in NEXUS-143.
- Queries: stage-1 partial hypotheses diverge (no forced answer); stage-2
  resolved hypotheses answer correctly; final journal refuses retracted `zorb`
  and answers `quill`; cold reload uses final journal only.
- Recency-only controls: last contradictory observation alone flips `zorb` to
  `green` and `blims` to `sub`; cumulative evidence refuses.
- No training, no checkpoint modification, no external LLM, no internet.
- Expected stage outcomes/answers are evaluator-only and absent from journals.
- All 16 checkpoint sidecars, `core.unchanged()`, NEXUS-090R1 access (11) and
  native retention checked read-only.
- `promotion` remains `NONE`; human semantic audit remains pending.
- New outputs use fresh folders under `NEXUS-143/runs`.
