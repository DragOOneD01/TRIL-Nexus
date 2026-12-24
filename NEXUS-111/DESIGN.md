# NEXUS-111 design notes

## Why staged

NEXUS-110 solved parse compositionality: parse exact 160/160 including
10/10 novel combinations, with flat baseline 150/160 and 0/10 novel. Its
remaining failure was novel realization: 150/150 seen realization but 0/10 on
the unseen combination. NEXUS-107's 132/132 realization was on seen templates
with unseen arguments, so it did not test this case.

NEXUS-111 separates the two competences:

1. **Stage A, parse only.** Train the factorized parser with the NEXUS-110
   mechanisms: entity masking, factor-specific attention, matched polarity
   pairs, supervised contrastive factor loss and paired invariance. Select
   the best parse checkpoint on development (novel parse, overall parse,
   worst factor, arguments, later step).
2. **Stage B, reverse with parser replay.** Start from the selected Stage-A
   checkpoint. Train reverse realization with standard reverse copy/binding
   loss, a parse-replay term (to preserve the parser), and reduced
   contrastive/invariance terms. Keep a frozen copy of the Stage-A parser as
   the verifier.
3. **Parser-guided realization.** For each semantic target, generate top-K
   reverse candidates by cumulative log-probability, reparse each candidate
   with the frozen Stage-A parser, and report:
   - greedy realization;
   - top reverse-beam candidate without parser reranking;
   - top parser-verified candidate (prefer exact reparse, then reverse score);
   - beam oracle (whether any candidate reparses exactly) as a diagnostic
     upper bound only.

## Fresh evaluation split

The NEXUS-110 exam has already been inspected. NEXUS-111 therefore reuses the
NEXUS-110 balanced study read-only (15 templates, 168 counterfactual pairs)
but generates fresh development and exam partitions with new disjoint
owner/container/item/quantity vocabularies (quantities 17-24). The same
held-out combination `(@ask_owner, @containment, @which_container, @negative)`
is preserved. The exam must stay sealed until cold examination in a separate
process.

## Safety and constraints

- Model size remains 128x2; no external LLM, no phrase table, no hardcoded
  translation rules.
- The frozen TRIL core is checked unchanged.
- Parse replay protects the active parser; both active and frozen parser
  metrics are reported.
- Promotion remains `NONE`.
