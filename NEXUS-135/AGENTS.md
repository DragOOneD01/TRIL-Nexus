# NEXUS-135

Autonomous objective grounding — 3 implementations x 4 arms. Root TRIL-Nexus
instructions apply; NEXUS-120..134 and all earlier sources/checkpoints/runs
remain read-only.

- New version folder; no old version rolled back. Only HRL Frontier components
  (access, advisory proposal adjudication, native execution/verification) are
  reused read-only from the NEXUS-090 lineage.
- Three distinct implementations:
  - `L132`: frozen NEXUS-132 contract-v3 parser proposal + HRL Frontier;
  - `N090`: NEXUS-090R1/086R1 language proposal + HRL Frontier;
  - `BOTH`: both proposal sources combined + HRL Frontier.
- Four arms per implementation:
  - A: raw utterance + memory, no injected parser proposal;
  - B: raw utterance + memory + implementation advisory proposal;
  - C: raw utterance + memory + deliberately wrong proposal;
  - D: independent objective supplied — NEXUS-134 reference access.
- Correct expected objective/answer is evaluator-only in A/B/C; never passed
  to runtime code; no hidden deterministic objective router.
- No parser veto: proposals are advisory; HRL Frontier remains authority.
- No training, no optimizer updates, no external LLM; language checkpoint
  checked unchanged; frozen historical core unchanged.
- Successful native execution is not semantic certification; human labels
  remain pending; `promotion` remains `NONE`.
- New outputs use fresh folders under `NEXUS-135/runs`.
