# NEXUS-173-C-R2 — Decision Agreement Analysis Protocol

**Status:** analysis infrastructure prepared in `agreement_analysis.py`; new runtime execution `NOT_RUN`.

## 1. Question

For comparable decisions in controls **C (HRL active)**, **D (HRL disabled)** and **E (evaluator-side classical reference)**, why do they agree or disagree?

Multiple explanations may apply simultaneously:

- identical evidence;
- equivalent evidence constraints;
- unique admissible conclusion;
- shared decision policy;
- functionally equivalent operations;
- distinct mechanisms converging on the same conclusion;
- structural redundancy;
- insufficient evidence to determine the origin of agreement.

Observed agreement is distinguished from experimentally established causal equivalence. Mechanisms are not declared equivalent only because final decisions agree, nor cognitively different only because implementations/traces differ.

## 2. Recorded inputs

`agreement_analysis.py` consumes:

1. the complete Stage 2 comparison JSON (`comparison-ABCDEF.json`), containing actual C/D provenance records and the evaluator E final result;
2. the same public case JSON used for the comparison;
3. preserved NEXUS-173-C classifier/comparable-view logic and evaluator-side B classical reference module.

It does not run native inference or change any cognitive policy.

## 3. Decision-level alignment

For each recorded native decision trigger evidence id in C/D provenance records:

- recover C and D decision provenance records for that trigger;
- recover the decision-boundary evidence sets, alternatives, verification results, selected signature/outcome, HRL participation, deterministic policy, commitment changes, operations and remaining uncertainty;
- construct evaluator E reference result for the **public observation prefix ending at that trigger**, using the public bootstrap-derived prior schema/context;
- classify C/D/E agreement using the preserved trace-grounded classifier and comparable-view helpers;
- generate native C/D justifications from their recorded provenance for comparison; E has no native justification format and is represented by its evaluator-side reference result.

## 4. Representation warning for E prefix analysis

Native reconsideration is iterative and may count the public bootstrap experience among applicable evidence. E is a classical whole-prefix reference that treats the prior schema as given and evaluates the listed observations prefix. Therefore intermediate decisions can legitimately differ (for example, native D may `ABSTAIN` on a 1-vs-1 evidence tie while E may `REVISE` on a unique support in its own accounting). Such differences are reported as evidence-accounting/representation differences, not hidden or automatically called a cognitive mechanism failure.

## 5. Classification factors

For each decision, the analyzer reports the preserved classifier factors:

- identical evidence (`identical_evidence`);
- identical verification constraints (`identical_verification_constraints`);
- uniquely admissible conclusion;
- shared native outcome policy C/D when both agree;
- functionally equivalent outcome-policy pattern with E;
- functionally equivalent operation results (only when operations/verification maps support it);
- distinct implementations converging;
- structural redundancy of HRL / HRL not called;
- insufficient evidence to distinguish mechanisms.

Supported attributions and not-distinguishable/unestablished items are listed separately. No factor is asserted merely from matching final text/outcome.

## 6. Outputs and completion

Stage 2 writes `decision_agreement_analysis.json` containing:

- `a_f_comparison_summary` (all controls including representation notes);
- `decision_level_agreement_C_D_E.entries` per trigger/prefix;
- C/D native summary + justification summary;
- E prefix reference result + scope note;
- per-decision `agreement_classification`;
- `limitations`, `methodology`, `experimental_pass=NOT_CLAIMED`, no HRL superiority/causal equivalence claim.

Completion requires Stage 2 comparison all six controls completed and analyzer return code 0 with output present/parsed. Existing ABDEF-v1 alone has only final D/E comparison and no C; it is historical partial evidence, not completion.
