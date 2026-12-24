# NEXUS-102 design notes

## Motivation

NEXUS-100R1 improved top-k coverage and grounded rate, but its fixed
development-calibrated threshold produced 7 semantic false positives on the
sealed exam (including 2 ambiguous) and failed to convert many correct
committed readings into grounded responses. NEXUS-102 learns candidate
selection instead of relying on a hand-chosen conflict rule over the base
support score.

## Architecture

- `Reranker102`: small MLP (width-32 Tanh) over 31 normalized candidate
  features, trained with listwise cross-entropy on study rows whose gold frame
  is in the frozen parser top-k.
- `RerankerTranslator102`: delegates `hypotheses`/`frame_nll`/realization to the
  frozen NEXUS-100R1 parser; `analyze` rescores its top-k candidates, selects
  the highest reranker score, and applies a conflict-aware commit rule: commit
  only when the selected candidate is under threshold and no other distinct
  candidate is also under threshold.
- Development calibrates the threshold with zero-false-positive preference;
  ambiguous development rows are negative commit targets.

## Safety

No parser weights or historical artifacts are modified. The reranker only
reorders/abstains over candidates proposed by the frozen parser; HRL/Frontier
remains the authority and `request_access` is unaffected. Promotion remains
`NONE`.
