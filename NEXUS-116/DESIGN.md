# NEXUS-116 design notes

## The idea

Parser ↔ reverse mutual learning is possible only with safeguards. NEXUS-113R1
already showed that a permissive parser can reward-hack reverse candidates, and
NEXUS-114R1 showed how to downgrade parser-only verification. NEXUS-116 therefore
uses asymmetric trust:

- **frozen NEXUS-115 anchor parser** verifies reverse outputs;
- only study semantic frames are used (no dev/exam target);
- candidates must be semantic-exact, frame-faithful (`<=2`) and near-top
  reverse probability (`top_score - candidate_score <= 1.0`);
- active parser and active reverse both receive gradient from accepted pairs;
- all study labels are gold; no model-generated labels are treated as truth.

Accepted pairs are not treated as new competencies on their own; they are
regularized training pairs from study. Cold exam still uses fresh unseen
surfaces and a fresh sealed exam split.

## Objectives

Standard study batch (4 matched pairs + 8 regular rows):

`forward + reverse + 0.15 contrastive + 0.25 invariance`

Pseudo-buffer batch (4 accepted paraphrases when available):

`+ 0.25 * (forward_pseudo + reverse_pseudo)`

The parser learns from reverse (forward_pseudo with study-gold labels); reverse
learns from parser-approved realizations (reverse_pseudo). The frozen anchor
prevents the pair from drifting into self-confirming malformed text.

## Limits

Even faithful study paraphrases do not create the absent held-out template
target. Mutual learning is expected to improve consistency/faithfulness and
possibly generalization, but cannot satisfy the novel-realization gap without
a compositional realizer or broader grounded study. Evaluation reports active vs
NEXUS-115 anchor parse, predicate classes, contract probes, faithful beam and
open-lexeme ceiling.
