# NEXUS-124

Evidence-Grounded Intermediate Competency Discovery — isolated bounded symbolic
experiment over the native 015G formal VM. Root TRIL-Nexus instructions apply;
NEXUS-120, NEXUS-122, NEXUS-123 and all earlier versions remain read-only.

- Seed phase: acquire three whole-root seed competencies (`shift2`, `double`,
  `triple`) with the frozen NEXUS-120 whole-root library primitives.
- Gap cases: run each target with the seed library; if it fails, enumerate a
  bounded pool (`AUX_MAX_SIZE = 3`) of new unary intermediate procedures over
  the current library/base grammar. Candidates are verified by native VM
  execution on public probe inputs `0..4`.
- Decision rule: exactly one behavioral class of intermediate procedure that
  enables the target within the existing size-5 target search is committed;
  multiple classes produce `AMBIGUOUS_HYPOTHESES` and no commitment; zero
  classes produce `ABSTAIN_NO_HYPOTHESIS`. Holdout examples are scoring-only
  and never used for discovery or commitment.
- For a committed `h`: retry target, run ablation without `h`, record utility
  (`utility = target fails without h and succeeds with h, final AST calls h`),
  and test independent transfer when a transfer target is provided.
- Negative cases: `ten_x` expects ambiguity, `square` and `twenty_x` expect
  abstention/no grounded hypothesis. No artificial 100% target is assumed.
- No HRL integration, no changes to `nexus015g`, no neural weights, no external
  LLM, no sealed exam. New outputs use fresh `NEXUS-124/runs` folders.
  Promotion remains `NONE`.
