# NEXUS-144B

Bounded autonomous-hypothesis-generation loop after NEXUS-144A inventory.
Root TRIL-Nexus instructions apply; NEXUS-120..144A and all earlier
artifacts/runs remain read-only.

- Version line NEXUS-144+ is reserved for the natural-language problem; 144B
  is the bounded experiment proposed in 144A.
- **Evidence streams** (`vora` attribute, `shen` item):
  - no explicit definition for the unknown word;
  - candidate hypotheses are retrieved from public observation worlds
    (attribute/item values present in observed inventory facts), not from a
    fixed role enumeration;
  - proposals are verified natively with frozen direct-frozen model + native VM;
  - frozen HRL contract planner schedules retrieve -> propose -> native verify
    -> select/reconcile;
  - frozen HRL Frontier candidate-local selection (`LocalRelationalSelector`)
    retains full-goal compatible candidates non-exclusively; progressive
    evidence narrows/confirms/retracts; no Python fallback.
- **Persistent lexical memory**:
  - explicit-definition aliases acquired through NEXUS-140 binding into isolated
    journal;
  - fresh probes using aliases evaluated before/after cold reload.
- Capability implementations remain external Python harness code; HRL planner
  schedules operations and HRL Frontier selects; native VM verifies. No claim
  of native core hypothesis generation.
- Evidence remains structured; unconstrained natural-conversation extraction
  is not demonstrated.
- No training, no checkpoint changes, no external LLM, no internet.
- All 16 NEXUS-136R4 sidecars, `core.unchanged()`, NEXUS-090R1 access (11) and
  native retention checked read-only.
- `promotion` remains `NONE`; human semantic audit pending.
- New outputs use fresh folders under `NEXUS-144B/runs`.
