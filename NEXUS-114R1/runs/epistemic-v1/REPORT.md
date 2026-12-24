# NEXUS-114R1 — EVALUATION_ONLY

Production promotion — none.
Evaluation-only layered epistemic audit; no training or parameter updates.
Translator hypotheses, native HRL/Frontier evidence, verifier and realizer statuses are reported separately.
Split translator source — `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-113R1\runs\split-v1`
Adversarial verifier source — `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-113R1\runs\verifier-v1`
Core unchanged — `True`; external teacher calls — 0.

Interface safety policy — translator_frame_mismatch_max=2, realizer_frame_mismatch_max=1, verification_gap_max=1.0. Thresholds are explicit interface safety policies, not learned semantic answers.

## State 1 — translator unresolved / out-of-contract

Flagged unresolved: 6/6.

| Probe | Text | Status | Frame mismatch | Active / teacher agree |
|---|---|---|---:|---:|
| yes_no_question | does vera have 3 figs? | unparsed | 3 | True |
| modal | vera might have 3 figs. | unparsed | 3 | True |
| conditional | if vera has 3 figs then the cask is not empty. | multiple_hypotheses | 8 | False |
| two_claims | vera has 3 figs, and walter has 2 spools. | unparsed | 7 | True |
| request | please tell me whether the cask contains 3 figs. | unparsed | 6 | True |
| open_wh | what is in the cask? | multiple_hypotheses | 2 | False |

## State 2 — translator understands, HRL/Frontier evidence status

Matched layered state: 2/2; native Frontier calls: 1.

| Probe | Translator status | Evidence status | Native status | Answer | Layered state | World unchanged |
|---|---|---|---:|---:|---|---:|
| evidence_insufficient | interpreted | insufficient | None | None | evidence_insufficient | True |
| evidence_sufficient | interpreted | sufficient | EXECUTED | 3 | executable | True |

## State 3 — multiple competing hypotheses

Multiple-hypothesis detections: 1/1.

| Probe | Text | Status | Active parser | Frozen teacher parser |
|---|---|---|---|---|
| active_vs_teacher_novel | there are not 34 beans in the coffer. | multiple_hypotheses | @statement @containment @there_in @negative coffer beans 34 | @statement @containment @there_with @negative coffer beans 34 |

## State 4 — knowledge/parse available but realizer cannot express

Active parse exact: 2/2; realizer_failed: 2/2; flagged: 2/2.

| Probe | Active parse exact | Realizer status | Greedy | Top reverse | Verified |
|---|---:|---|---|---|---|
| novel_there_in_1 | True | realizer_failed | there are not 34 beans with coffer | there are not 34 beans with coffer | - |
| novel_there_in_2 | True | realizer_failed | there are not 35 nails with safe | there are not 35 nails with safe | - |

## Verifier exploit detection (NEXUS-113R1 verifier arm)

Flagged as conflict/unfaithful: 2/2; explicit verification conflicts: 2/2.

| Probe | Status | Score gap | Frame mismatch (verified) | Top reverse | Verified/selected |
|---|---|---:|---:|---|---|
| locker_negative | verification_conflict | 4.192601639137138 | 2 | which locker does not hold 24 shells | which locker does not the 24 shells |
| safe_negative | verification_conflict | 4.423421175975818 | 2 | which safe does not hold 36 beans | which safe does not the 36 beans |

## Verification limits

Human audit: UNAVAILABLE. Evidence port: existing frozen TRIL native core try_native/explore; caller world preserved. Parser verifier: learned frozen parsers; not an independent human oracle. Re-parsing is necessary but not sufficient; frame fidelity and reverse-score gap downgrade parser-only verification exploits.

Promotion remains none; this is a layered epistemic diagnostic, not a full legacy-gate evaluation.
