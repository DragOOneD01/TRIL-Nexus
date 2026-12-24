# NEXUS-100 design notes

## Motivation

Arm-C returned only one greedy template (`beam_hypotheses` was empty), while
NEXUS-099 used a width-3 beam and selected one candidate. During NEXUS-099
training, topic confusions (`skills` vs `limits` vs `identity`) showed that the
correct interpretation can be outside that narrow set. NEXUS-100 tests a wider,
structured hypothesis set rather than widening a flat beam blindly.

## Factorized parser

`Translator100` keeps the R9 transducer backbone and the learned reverse path,
but replaces the flat template classifier with:

1. `template_head` over canonical skeletons where the four topic tags are
   replaced by `@topic`;
2. `topic_head` over `@identity`, `@skills`, `@limits`, `@turn` with learned
   per-position topic queries;
3. `slot_queries` pointer head for literal arguments.

This makes topic alternatives explicit and lowers the number of skeleton
classes. Candidate generation ranks skeleton x topic combinations by their
factorized parse NLL and returns the top-k set (`TOP_K = 8` by default).

## Selection and safety

- Development selects checkpoints on raw forward + reverse + replay.
- Development calibrates a support threshold and a conflict rule: a commit is
  allowed only when the selected candidate is under threshold and no other
  distinct valid candidate is also under threshold.
- `analyze` returns all top-k candidates, their forward/reverse NLL and support,
  plus `conflict` and `supported_candidates`.
- HRL/Frontier remains the authority; abstention never blocks `request_access`.
- Reports separate raw greedy, `oracle_at_k` (parse and support order), committed
  accuracy, false positives, conflict abstentions, realization and retention.

## Limits

- Word vocabulary + char n-grams, no pretrained model or external LLM.
- Synthetic offline study corpus; sealed exam unchanged from NEXUS-094R1.
- Promotion remains `NONE`.
