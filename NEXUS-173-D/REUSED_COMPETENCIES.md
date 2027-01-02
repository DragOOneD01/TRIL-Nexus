# NEXUS-173-D — Reused Competencies Inventory

**Status:** static implementation documentation; runtime validation `NOT_RUN`. Every mechanism below is reused from preserved NEXUS-173-C/B/R12/frozen HRL sources; no previous implementation was modified.

## 1. Existing validated competency inventory and role in self-evaluation

| Mechanism | Source path / entry point | Existing validated capability | Inputs → outputs | Applicable domain | Known limitations | Role in NEXUS-173-D |
|---|---|---|---|---|---|---|
| Epistemic memory | NEXUS-173-B/C runtime state `state.evidence`, `evidence_order`, `processed_evidence`; NEXUS-173-C provenance store/snapshots | Stores public evidence records, digests, context, duplicates/repeats, structural status, decision snapshots | Public observation → durable evidence/provenance | R12 bounded synthetic public observations | Evidence universe bounded to recorded public observations; no active external acquisition | Historical/current evidence universe retrieval for evaluation |
| Evidence provenance | `NEXUS-173-C/decision_provenance.py` `DecisionProvenanceStore`, `build_justification`; instrumented snapshots | Atomic integrity-checked decision records, snapshots, structured justification | decision_id → record/snapshot/justification | Reconsideration/quality-gate decisions | Only recorded decisions; changes/justification not new reasoning | Original justification retrieval/reconstruction; provenance references/hash; separate assessment store |
| Evidence acquisition | NEXUS-173-B/C ingest `process_observation`, `_record_evidence` | Public observation validation, context/digest/dedup storage | Public obs → evidence record / conflict / no-cognition duplicate | Public dev/evidence requests | No autonomous external retrieval; duplicate/correlated content limited to recorded evidence | Provides target/evidence history; evaluation does not trigger acquisition |
| Evidence verification | R12 `ObservableVerifier.verify`, `apply_hypothesis`, `extract_delta`; NEXUS-173-B `structural_evidence_status` | Public-state replay verification against before/after delta; structural validity | Hypothesis + experiences → anchors/failures/status | R12 positional token/role/delta evidence | Positional schema domain only; limited to declared primitives | Reassess evidence structural validity, verify selected/prior/existing/new candidates |
| Hypothesis generation | R12 `HypothesisGenerator.generate` | Positional role/alignment enumeration over public experiences; no target answer table | Public singleton experience → proposals | Same bounded R12 domain | Generates structural role hypotheses only; may generate no alternative if data insufficient | Discover new alternatives during evaluation (control E disables this) |
| Alternative evaluation | NEXUS-173-C/B candidate evaluation pattern using R12 verifier | Per-candidate support/contradiction/unknown relations and counts | Candidate hypotheses + independent evidence → evaluated candidates | R12 reconsideration candidates | Evidence support counts are structural, not universal truth/reliability | Re-examine original alternatives and evaluate newly generated alternatives |
| Contradiction detection | R12 `observe_acquire` and verifier inconsistency; NEXUS-173-C conflict records | Detects conflicting observation/verification failures; preserves conflicts | Observation/hypothesis + evidence → conflict/mismatch | R12 public state observations | Contradiction does not automatically invalidate commitment; must be interpreted with support | Identify contradictions against selected/acquired conclusion and whether already recorded/new |
| Cognitive operation planning | Frozen `HRLFrontierIntegration.plan_operation` in NEXUS-173-B/C; `nexus021r1.graph` + FrozenFrontierEngine distances | Operation catalog dependency graph + HRL path distances for ready operations | Operation catalog/state/failed/goal → selected/ready/planner trace | Host-defined bounded operation catalogs | Graph may be structurally redundant/return ties; not general planning | Plan new evaluation operations when multiple ready and HRL-enabled control B; report calls/ties/fallbacks |
| HRL/Frontier relational reasoning | Frozen `FrontierEvidenceSelector`, `LocalRelationalSelector`, `FrozenFrontierEngine` via C/B | Candidate-local relational selection and distances over caller-built graphs | Candidate infos/goals → selection/tie/reachability | Bounded synthetic relational graphs/checkpoints | Not a truth oracle; cannot settle evidence truth/answer; may tie | Meaningful reuse for evaluation operation planning; no HRL final-assessment selection; control C disables |
| Error detection | Existing verifier mismatch/structural validation; NEXUS-173-C quality gate | Detects mismatches/invalid/ambiguous observations | Evidence/hypothesis → failures/status | R12 bounded domain | Does not detect all semantic errors/unsupported assumptions outside primitives | Recheck structural evidence failures and contradictions |
| Error recovery | NEXUS-173-C reconsideration/retraction/revision; B transaction | Native reconsideration/commitment update mechanics | Verified evidence/selection → commitment update | Public R12 commitment domain | NEXUS-173-D does not invoke recovery/update; future NEXUS-173-E may | Recommendation only (`consider separately authorized reconsideration`), no automatic recovery |
| Native reconsideration | NEXUS-173-B `ReconsiderationRuntime`, NEXUS-173-C instrumented runtime | Evidence assessment, alternatives, verification, outcomes, transactional persistence | Public observation conflict → RETAIN/REVISE/RETRACT/ABSTAIN/REQUEST_EVIDENCE | R12 commitment decisions | Policy inherited unchanged; bounded domain | Target decision/state generation and provenance source; not modified |
| Commitment history | B state `commitment_history`, `commitment_status`, `unresolved`, `retractions`; R12 journal | Records prior/new commitments, statuses, unresolved/retracted/superseded, native retraction/commit | Decisions → persistent history | R12 commitment domain | Only recorded history; no future evidence | Historical/current evaluation context, target commitment id, read-only preservation |
| Decision provenance | NEXUS-173-C record schema/store | Records available/considered/excluded evidence, conflicts, hypotheses, alternatives, verification, operations, HRL/policy, outcome, uncertainty, snapshots | Execution boundary → provenance record | Reconsideration/quality gate | Initial bootstrap not a decision record; complete status can be PARTIAL for quality gate | Target retrieval, original justification, original reasoning metadata, historical boundary evidence |
| Native self-justification | NEXUS-173-C `native_justification.py`, `build_justification` | Structured 13-kind justification, traceable claims, completeness statuses, cold reload, read-only access | decision_id/kind → structured justification | Recorded decisions | Reconstruction only; `new_reasoning_performed=false`; no new evaluation | Retrieval/reconstruction input; explicitly distinguished from new evaluation |
| Uncertainty / abstention | B/C ABSTAIN/REQUEST_EVIDENCE outcomes, unresolved state, evidence_need; C cognitive access | Represents unresolved commitment/evidence need honestly | Evidence/verification → unresolved/evidence need | R12 bounded domain | Structural insufficiency only; no universal calibration | Preserve uncertainty; evaluate underdetermination/need additional evidence; do not present unresolved as fact |
| Learning/acquisition | R12 `DiscoveryRuntime.discover`; B/C `bootstrap_from_experiences` | Native acquisition of positional role/delta schema from public experiences | Public experiences → acquired schema/evidence ids | Bounded public synthetic experiences | No general language learning; no unrestricted NL understanding | Acquired knowledge evaluated by new verification; learning self-evaluation foundation |

## 2. Reused interfaces and boundaries

- NEXUS-173-D dynamically resolves preserved NEXUS-173-C/B and imports their modules by path; no copies/edits of parent source.
- R12 verifier/generator/delta/extraction remain authoritative for evidence/hypothesis verification. **The orchestration/assessment policy does not replace R12 verification or HRL operation planning.**
- HRL reuses existing frozen components only; missing checkpoints/torch fail closed in control B when a meaningful planning choice is required. No Python fallback is labeled HRL.
- Classical control D is evaluator-side and never imported by `self_evaluation_runtime.py`.
- Frozen baseline commit `5334647cba1ce42146328754347ecf628b49901b`; parent C/R1/R2/B staging remain preserved.

## 3. New NEXUS-173-D components (not claimed as pre-existing competencies)

- Native self-evaluation operation cycle and epistemic assessment policy over actual operation outputs (not a fixed answer checklist).
- Evidence re-assessment layer for independence/correlation and context applicability using existing evidence records/R12 structural verification.
- Alternative re-examination/new hypothesis generation coordination using existing R12 generator/verifier.
- Structured assessment representation/store with reasoning-origin classification (already recorded/retrieved/newly discovered/policy-inferred/not discoverable).
- Historical (`E1`) vs current (`E2`) evidence-universe separation.
- Matched control runner A–F, evaluator-side classical epistemic reference D, public H1–H12 fixtures and isolated read-only evaluation CLI/tests.
- Acquired-knowledge evaluation wrapper and learning demo interface.

## 4. Explicit gaps

- No active external evidence acquisition/planning beyond recorded evidence; recommendations only.
- No automatic reconsideration/recovery (reserved for separately authorized NEXUS-173-E).
- No general natural-language understanding, unrestricted semantics or new language model.
- R12 evidence verification/support remains structural and bounded; no learned reliability/trust scores.
- Existing HRL planner may be structurally redundant/return ties; no HRL superiority claim.
- Initial bootstrap acquisition still lacks a separate decision-provenance record; acquired-knowledge evaluation is a separate bounded foundation.
