# NEXUS-171-AUDIT-R1 — Native HRL Causal Responsibility (validator remediation)

**Static audit and experiment design only.** Baseline revision `5334647`
resolves to commit `5334647cba1ce42146328754347ecf628b49901b` (also local HEAD,
clean worktree). No earlier file/checkpoint/journal/manifest/result was modified.

This is a **validator-only revision** of `NEXUS-171-AUDIT`. The audit content,
manifest source hashes and conclusions are unchanged from `NEXUS-171-AUDIT`;
`NEXUS-171-AUDIT` and all historical artifacts remain untouched. It fixes the
`KeyError: 'checks'` in `validate_audit.py`: `_check_json` and
`_check_required_files` now return a boolean-only `checks` mapping, with
non-boolean metadata (`missing`, `parse_errors`) kept outside the all-checks
aggregation.

## Status

- **Audit completeness:** `COMPLETE`
- **Native inference:** `NOT_RUN`
- **Training:** `NOT_RUN`
- **Independent cognitive evaluation:** `NOT_RUN`
- **M1 implementation:** `NOT_STARTED`
- **Historical mechanisms modified:** `NONE`
- **Capability promotion:** `NONE`

## Central question

**Where does HRL contribute to a cognitive decision that has not already been
resolved by upstream symbolic mechanisms, evidence verification, candidate
construction, or external orchestration?**

Answer summary: source-supported genuine decision responsibility appears in
**Academy conjunction-world verification** (`nexus039_frontier_core.
FrozenFrontierEngine.eval_academy_worlds` / `build_academy_world`;
`nexus_academy_learn.infer`) and **NEXUS-021R1 HRL contract planning**
(`nexus021r1.graph` / `Composer.paths`), both with upstream-encoded graphs/
catalogs and matched exact BFS/classical baselines. The **R12/128/145B
candidate-local selector** is structurally redundant on its current
complete-anchor clique graph (`reachable_goals = anchors ∩ goals = anchors`).
Active probe choice is performed by NEXUS-012R6 epistemic choose, not HRL;
autonomous reconsideration is not demonstrated (R12 preserves prior commitment
on conflict; retract is explicit). No HRL superiority over exact classical
solvers is established.

## Deliverables

- `REPORT.md` — final report and separate status fields.
- `HRL_COMPETENCY_INVENTORY.md` — ten-area source inventory.
- `NATIVE_CALLABLE_MAP.json` — 18 callable entries: exact source/line,
  signatures, inputs/provenance, checkpoints, outputs, downstream use,
  responsibility/limitation fields and classification.
- `CAUSAL_DECISION_PATHS.md` — end-to-end evidence-to-outcome paths and decisive
  information points.
- `R12_128_REDUNDANCY_ANALYSIS.md` — source proof of `reachable_goals = anchors
  ∩ goals` under current R12/128R1/145B graphs, assumptions, break conditions
  and scope limits.
- `INDEPENDENT_EVALUATION_CANDIDATES.md` — strongest candidates, controls,
  confounds and falsification criteria.
- `PROPOSED_EXPERIMENT_DESIGN.md` — bounded experiment protocol for the
  strongest candidate; no sealed items created (René retains control).
- `SOURCE_MANIFEST.json` — baseline commit, hashed audited sources/artifacts,
  audit status and observed restrictions.
- `RENE_RESEARCH_BRIEF.md` — concise English brief separating verified source
  findings, historical reported results, preliminary external findings,
  untested hypotheses, unsupported capabilities and recommended next work.
- `validate_audit.py` — read-only package consistency validator (not cognitive
  validation).

## Local audit validation command (single line)

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-171-AUDIT-R1\validate_audit.py --out .\NEXUS-171-AUDIT-R1\runs\audit-validation-v1
```

Use `runs\audit-validation-v2` if `audit-validation-v1` already exists. The
validator checks deliverable completeness, JSON parsing, source references/line
ranges, manifest SHA-256 integrity, status fields and internal consistency;
it does not import/execute project cognitive modules. This is not cognitive
validation.

## Stop condition

This is an audit-only delivery. No M1 implementation, new cognitive module,
training, inference, independent examination, automatic commit/push or
capability promotion is authorized. Await owner review and René's independent
experiment control.
