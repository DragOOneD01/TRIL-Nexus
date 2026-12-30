# NEXUS-128R1

Revision of NEXUS-128 (not NEXUS-144): alternative solution for progressive
evidence hypothesis selection using the frozen HRL Frontier candidate-local
relational architecture. Root TRIL-Nexus instructions apply; NEXUS-120..143R1
and all earlier artifacts/runs remain read-only.

- **Version boundary**: NEXUS-144 and later are reserved for the natural-
  language problem; this work is a bounded revision of NEXUS-128 architecture.
- **Reuses read-only**: NEXUS-128 `relational128.py`, NEXUS-126
  `frontier126.py`, NEXUS-143 `induce143.py`/`inventory143.py`, NEXUS-143R1
  `probes143.py`, NEXUS-142R2 `probes142.py`, NEXUS-141 `induce141.py`,
  `nexus039_frontier_core.py`, NEXUS-136R4 direct-frozen checkpoint/model.
- **Alternative selection solution**:
  - candidates = bounded role surfaces (action/attribute/item);
  - candidate-local anchors = public observations its native behavior
    reproduces; goals = all public observation IDs; relations =
    behavior-consistency links among reproduced observations;
  - frozen HRL Frontier (`FrozenFrontierEngine`, R7/R006) predicts reachable
    goals per candidate; HRL reachability counts determine compatible set;
  - candidates reaching all goals are retained non-exclusively; ties retained
    (revision readout); no full-goal candidate -> inconsistent/no commitment;
  - no Python ranking, path-length answer encoding or fallback.
- Hypothesis enumeration and native behavior trials remain external harness
  code (as in NEXUS-128); frozen model parses substituted utterances and
  native VM executes/verifies. Expected evaluator labels are not passed to
  graph construction/selection.
- Progressive stages reuse NEXUS-142R2 (`maves`, `vorns`, `zaps`) and
  NEXUS-143R1 (`zorb`, `quill`, `blims`) streams; external baseline result must
  match HRL-selected result on every stage.
- Final journal query checks reuse NEXUS-142R2 action probes and NEXUS-143R1
  attribute/item probes.
- No training, no checkpoint changes, no external LLM, no internet.
- All 16 NEXUS-136R4 checkpoint sidecars, `core.unchanged()`, NEXUS-090R1
  access (11) and native retention checked read-only.
- `promotion` remains `NONE`; human semantic audit remains pending.
- New outputs use fresh folders under `NEXUS-128R1/runs`.
