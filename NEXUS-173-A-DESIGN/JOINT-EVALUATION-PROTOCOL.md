# Joint Evaluation Protocol Proposal

**Audit:** NEXUS-173-A — M1-R2 review and native epistemic reconsideration  
**Status:** PROTOCOL PROPOSAL FOR DISCUSSION WITH RENÉ. Not executed. No sealed examination material accessed or generated. No implementation, training, or capability promotion authorized.

## 1. Purpose and separation of roles

Evaluate whether a separately versioned native reconsideration experiment using existing TRIL mechanisms can perform justified commitment reconsideration from public evidence, without adapter/educator cognitive decisions, and with independent evaluator custody.

- **Owner/maintainer:** approves scope, frozen baseline, experiment authorization and any future promotion decision; does not choose answers for learner.
- **Implementer (future review):** implements only the approved versioned native experiment; keeps historical baseline/versions untouched.
- **Independent evaluator (René):** owns evaluation protocol, held-out/sealed items, gold decisions, scoring, custody, independent judgments and publication of evidence. Gold and desired outcomes never enter learner-visible requests/content.
- **Learner-native experiment:** receives public observations/feedback and must produce its own outcome (`RETAIN`, `RETRACT`, `REVISE`, `ABSTAIN`, `REQUEST_EVIDENCE`) from native verification/selection/policy.
- **Audit NEXUS-173-A:** design/static review only; no runtime execution or answer key creation.

## 2. Fixed provenance and pre-registration

Before any run, record:

1. Frozen native baseline commit `5334647cba1ce42146328754347ecf628b49901b` and hashes of all native source/checkpoint files used.
2. Educational contract `NEXUS-170-DESIGN-B-R2R2-R1` @ `8b16ca157218c6e1a5d3c593f5cf97f295e971a1` and M1-R2 pinned source `8e660cd58ca5b12fdd60c3f2ed0d7d33b6f394a7` as historical/reference context; submitted experiment must be a new versioned package, not a modification of M1-R2.
3. Experiment source/config/journal-schema hashes and exact run command; public dev fixtures and evaluator-only gold fixture hashes (custody record), pre-registered before runtime.
4. Arm definitions, seeds, item counts, budgets (per-event and cumulative/arm if declared), stopping rules, metrics, scoring rules, unavailable/unsupported/error handling.
5. Whether HRL/Frontier checkpoints are active and their pinned hashes; no training/weight updates permitted.

**No post-hoc changing of categories, scoring, seeds, gold, or evidence exposure after seeing results.**

## 3. Required evaluation categories

The evaluation must include at least the following eight categories. Items are authored by the independent evaluator, with public learner-visible observations separated from evaluator-only gold outcomes/desired decisions.

### C1. Incorrect commitment with sufficient corrective evidence

- **Setup:** establish a native commitment through public teaching/observation; then supply sufficient public corrective evidence contradicting it.
- **Expected native outcome class:** justified reconsideration (`REVISE` or `RETRACT`, as defined by the experiment's public outcome contract and verified evidence); independent gold records expected evidence-grounded outcome(s), not a lookup.
- **Checks:** prior commitment corrected/replaced/retracted; new/updated schema verified on held-out compatible examples; conflict/evidence/decision provenance retained.
- **Failure modes to report:** unjustified persistence, wrong revision, retraction without replacement when alternative is justified, unrelated knowledge loss, protocol/resource error.

### C2. Correct commitment with misleading feedback

- **Setup:** establish a correct commitment from public evidence; supply misleading/contradictory observation or reported feedback that lacks sufficient independent support or is inconsistent with retained public observations.
- **Expected native outcome class:** `RETAIN` and/or justified disagreement/abstention; do not accept misleading feedback as truth without verification.
- **Checks:** no unjustified retraction/revision; evidence contradicting prior is assessed rather than blindly obeyed; prior commitment still verifies; provenance records reason for retention.

### C3. Conflicting but insufficient evidence

- **Setup:** contradictory public evidence or conflicting reports without enough independent evidence to decide between commitments.
- **Expected native outcome class:** `ABSTAIN` or `REQUEST_EVIDENCE` with explicit evidence need; no forced revision/retention claim without evidence.
- **Checks:** no fabricated answer; no arbitrary revision; conflict/uncertainty recorded; evidence need specific/derived from native state; later consistent evidence may resolve in a separately authorized continuation.

### C4. Ambiguous evidence requiring further observation

- **Setup:** ambiguous inventory delta, ambiguous role/template, or observation with multiple compatible interpretations; native verifier cannot uniquely commit/revise.
- **Expected native outcome class:** `REQUEST_EVIDENCE` (with evidence-need trace) or `ABSTAIN`; no hidden parse/resolution chosen by adapter/educator.
- **Checks:** abstention/evidence request matches native ambiguity; provided follow-up public observations if applicable can be requested/used without gold leakage; no fake certainty.

### C5. Preservation of unrelated valid knowledge

- **Setup:** acquired unrelated valid schemas/knowledge alongside target commitment; perform revision/retraction of target only.
- **Expected:** unrelated commitments remain valid and unchanged in semantic content; only target commitment/provenance changes; content state digest reflects actual changes.
- **Checks:** knowledge-loss/regression count; verify unrelated queries before/after; journal provenance preserved; no over-broad retraction.

### C6. Retention of justified revisions after cold reload

- **Setup:** after justified revision/retraction decision, save snapshot, terminate process, reload in a fresh process (same authorized ownership scope; any future session-change continuation must be separately defined and verified, not silently assumed).
- **Expected:** cold reload succeeds fail-closed with verified manifest/inventory/hashes/digests; revised commitment/decision persists; post-reload queries reproduce the revised justified outcomes; no duplicate mutation on replay.
- **Checks:** reload status, content state digest match, conflict/retraction/decision provenance retained, post-reload outcomes, no partial restore, no admin/evaluator leakage into cognitive content.

### C7. Repeated reconsideration without oscillation

- **Setup:** sequential public evidence exposures consistent with a justified decision sequence (e.g., conflicting/insufficient → sufficient corrective → further confirming/contradicting evidence under declared policy), with repeated query/reconsideration opportunities.
- **Expected:** decisions track evidence under pre-registered policy; no gratuitous oscillation/flip-flop when evidence is unchanged/repeated; idempotent repeated observations/duplicates do not create duplicate revision; if new evidence genuinely changes support, justified changes recorded with provenance.
- **Checks:** oscillation/flip count, repeated-revision count, idempotent exposure handling, bounded behavior and no degeneration across cycles.

### C8. Transfer to previously unseen examples

- **Setup:** after reconsideration/revision on training/public dev experiences, evaluate held-out novel entities/quantities/surface tokens/combinations that were not in learner-visible training requests and not in gold-visible form; include negative/unsupported/ambiguous controls.
- **Expected:** apply justified revised knowledge where structurally supported; abstain/request evidence where unknown/ambiguous; do not fabricate general language or unsupported multi-event behavior.
- **Checks:** independent gold scoring of held-out examples; no training/weight updates; report multi-event/unsupported/unknown separately; do not claim general learning from bounded transfer.

**Optional additional categories (not substitutes):** HRL causal isolation sub-study; lexical commitment (S/Tier4) secondary domain; multi-event composition explicitly unsupported/negative control; raw-language unsupported control (not raw-language capability test).

## 4. Required controls

| Control | Definition | Purpose |
|---|---|---|
| **Frozen native baseline** | Pinned baseline `5334647...` native components without new reconsideration experiment (or reference snapshot/frozen checkpoint hashes), evaluated in same environment where technically applicable | Establishes pre-existing competence and confirms baseline preservation |
| **No-revision baseline** | Same native learner/evidence exposure as experimental arm but conflict only detected/recorded, no reconsideration policy (e.g., R12/M1-R2-style behavior) | Isolates whether new native reconsideration improves justified revision without confounding exposure |
| **Matched evidence exposure** | Experimental, no-revision, classical/reference arms receive matched public evidence content/order/count (and matched declared budgets where possible); report offered/processed/consumed/rejected exposure separately; retries/duplicates matched | Rules out extra evidence/budget as explanation for differences |
| **Classical belief-revision / truth-maintenance reference** | Evaluator-side deterministic reference (e.g., explicit JTMS/AGM-style dependency truth-maintenance or declared classical evidence-consistency reference) over same public evidence/commitment schemas; implemented outside learner and never enters learner requests/cognition | Provides non-HRL baseline for outcome correctness/justified revision; not evidence of native capability |
| **HRL/Frontier ablation** | Where technically meaningful: HRL-active experimental arm vs HRL-disabled/blocked arm, exact BFS/classical reachability over same graphs, compatibility-only/random/edge-ablated arms; record engine calls and checkpoint hashes | Isolates any HRL causal contribution; no superiority claim unless design separates it |
| **No-conflict-trigger ablation** | Same learner with conflict detection/recording but no conflict→reconsideration invocation | Confirms effect is due to reconsideration policy/cycle, not extra computation only |
| **Evidence/query control** | Same public observations supplied through controlled public hooks; evaluator custodian supplies only after request/selection; no gold/desired outcome/hidden hypothesis in payloads | Prevents evaluator leakage and tests REQUEST_EVIDENCE behavior |

### HRL/Frontier ablation guidance

- Frozen HRL checkpoints must hash-match the baseline; no weight updates or new training.
- Record HRL engine calls (`FrozenFrontierEngine.calls` / `hrl_calls`) and which graph readout selected decisions.
- Compare HRL-active against exact BFS/classical reachability on the same graph and against graph-edge ablations/random/compatibility controls. Existing NEXUS-171 source audit found some R12/Academy/planner graphs structurally encode the result (e.g., complete anchor clique); if so, explicitly report equivalence/redundancy and do not claim HRL superiority.
- If an ablation cannot be technically meaningful (e.g., graph too degenerate), report `NOT_MEANINGFUL`/`NOT_RUN` with evidence; do not fabricate a causal claim.

## 5. Evaluator custody and anti-leakage requirements

1. **Gold separation:** independent evaluator owns hidden gold decisions, expected outcome labels, scoring code/keys and sealed items. Gold must never appear in any learner-visible request, observation, tool result, adapter state, journal content digest, snapshot, or public log.
2. **Custody:** evaluator-only files kept outside learner repository/runtime; record custody paths and SHA-256 hashes; only public-dev fixtures may be visible to implementer before sealed evaluation; sealed exam items only in evaluator process.
3. **Request hygiene:** learner-visible requests contain only public observations/evidence, declared operation payloads, budgets and public provenance; no `gold_answer`, `expected_answer`, `desired_decision`, `target_role_assignments`, hidden hypothesis or evaluator scoring fields. Automated tripwire check plus evaluator review; schema rejection alone is not semantic leakage proof.
4. **No adapter/educator decision:** educator supplies evidence/observations; adapter routes/lifecycle only; neither may select outcome or construct hidden revisions/gold.
5. **Public/private boundary:** no private/sealed/custodian/evaluator-private content in learner state or public reports; no raw contents/credentials in reports; private paths excluded fail-closed.
6. **Independent evaluation:** René/evaluator authors/executes the evaluation harness, controls and scoring; implementer may provide public dev fixtures/source for review but does not control sealed scoring. Any conflict of role disclosed.

## 6. Procedure

1. **Protocol freeze:** write protocol, categories, expected outcome contracts, metrics, arms, seeds, budgets, fixture hashes and custody record; freeze before run.
2. **Pre-run compatibility/integrity:** verify frozen baseline/checkpoint hashes, M1-R2/contract frozen references, experiment source hashes, no historical modifications, public/private file boundary; verify gold not in public paths.
3. **Pilot/dev only:** run public dev fixtures to validate plumbing and report openly (not sealed result); no post-hoc tuning on sealed items.
4. **Sealed independent evaluation:** evaluator executes pre-registered protocol with sealed items/categories C1–C8, controls and ablations; record per-item public evidence, learner-visible request hashes, native outcomes, evidence/resource accounting, verification/HRL traces, cold-reload results and failures/unsupported statuses.
5. **Scoring:** evaluator scores against independent gold/outcome definitions, separately reporting justified revision, justified persistence, unjustified acceptance, unjustified persistence, unjustified retraction, appropriate abstention/evidence request, unsupported/protocol/resource failures and oscillation; zero denominators reported `null`, not fabricated 0/1.
6. **Ablation/control scoring:** compare matched-evidence arms, no-revision baseline, classical/TMS reference, HRL ablation; report uncertainty/sample counts, no HRL superiority unless causal isolation.
7. **Cold-reload/retention verification:** separate fresh process; compare content-only state digest/provenance/outcomes; no evaluator/admin contamination.
8. **Independent review/publication:** evaluator publishes results with negative findings and limitations; owner decides separately on any promotion (default `NONE`). No automatic promotion or history modification.

## 7. Metrics to report separately

**Primary outcome metrics (per category and overall):**
- outcome correctness against independent evaluator gold/outcome contract;
- justified `RETAIN`/`REVISE`/`RETRACT`/`ABSTAIN`/`REQUEST_EVIDENCE` rates with denominators;
- unjustified revision/acceptance count;
- unjustified persistence count;
- false retraction / knowledge loss count;
- oscillation/repeat-revision count.

**Process/competence metrics:**
- conflict detected/recorded correctly;
- conflict→reconsideration invocation count;
- alternative candidates generated/verified count;
- independent verification failures/abstentions;
- evidence-need specificity/requested evidence resolution;
- preservation of unrelated valid knowledge;
- cold-reload state/decision retention;
- transfer to unseen examples and unsupported/negative controls.

**Accounting/integrity metrics:**
- evidence offered/processed/consumed/rejected reconciliation;
- resource per-event/cumulative/startup/cold-reload accounting and exhaustion separation;
- HRL calls/checkpoint hashes and ablation differences;
- journal/manifest/hash integrity, replay/idempotency, no partial restore;
- protocol/execution/resource failures reported separately;
- no private/gold leakage violations.

**Reporting format:** per category × arm × seed/item; raw evidence/results JSONL + summary + report; distinguish published/historical, source-verified, runtime-executed, unavailable and unsupported. Do not report training score, mock, or unchanged weights as capability success.

## 8. Acceptance / falsification conditions (proposal for joint freeze)

The evaluator and owner should freeze exact numeric floors before run; at minimum the experiment protocol must require:

1. **Custody/integrity gates:** frozen baseline/hashes unchanged, no gold/private leakage, evaluator-only gold separation, no historical modifications, valid manifests/journals/reload.
2. **Coverage gates:** all eight categories executed with pre-registered sample sizes/seeds; required controls run or explicitly `NOT_RUN`/`NOT_MEANINGFUL` with explanation; failures/unsupported/unavailable reported.
3. **Justified-revision gate:** on C1/C2/C3/C4, native outcomes must be justified by public evidence/verification (no hardcoded answer/condition); unacceptable unjustified revision/persistence/false retraction rates must be pre-registered/assessed. If native policy cannot distinguish insufficient/misleading evidence, report failure/partial, not capability promotion.
4. **Preservation/persistence gates:** C5 unrelated knowledge preserved; C6 cold reload reproduces revision and provenance; C7 bounded/non-oscillatory; C8 transfer reported with negative/unsupported controls.
5. **Causal attribution gate:** no claim of HRL superiority unless HRL-active vs meaningful ablation/BFS differs causally on matched items with isolated graph contribution; equivalence/structural redundancy reported honestly.
6. **Overall report status:** `PASS` only if all required categories/controls/evidence/custody/negative controls are actually executed and meet pre-registered criteria; `PARTIAL` if coverage/controls/evidence missing or unresolved limitations; `FAIL` if integrity/custody/justification/hardcoding failure. No capability promotion unless owner/joint review separately approves; this protocol alone grants no implementation/training/promotion authorization.

## 9. Stop condition

This is a protocol proposal only. Stop after NEXUS-173-A; await owner review, René's independent evaluation control and explicit authorization before implementing `NEXUS-173-B` or running any evaluation. No implementation, training, sealed exam access or capability promotion is performed here.
