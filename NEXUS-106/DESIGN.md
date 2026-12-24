# NEXUS-106 design notes

## VHRL adaptation

VHRL (Saleh et al., 2019) uses policy gradients at utterance level to optimize
long-term dialog rewards. NEXUS-106 keeps the utterance-level credit assignment
but replaces open-domain self-play metrics with **verifiable rewards** from the
frozen parser and native frame semantics:

- manager/authority = HRL/Frontier verification objective (frozen);
- worker = 128x2 plan-context reverse realizer;
- action = sampled utterance tokens;
- reward = `0.5 * frame_coverage + 0.5 * exact_roundtrip`;
- policy loss = REINFORCE with batch-mean baseline, combined with supervised and
  replay losses (`0.55 sup + 0.15 replay + 0.30 policy`).

No variational sequence model, no external reward model, no transformer size
increase. Study-only rollouts; dev selects checkpoints; sealed exam is cold.

## Scope

This tests whether verifiable policy optimization improves realization beyond
supervised learning. It does not remove the frozen parser's top-k coverage
ceiling; promotion remains `NONE`.
