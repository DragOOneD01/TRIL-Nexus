# NEXUS-098 design notes

## Hypothesis

Self-probe showed that the frozen cognitive core grounds formal frames correctly
(20/20) while reverse realization fails on multi-claim sequences. NEXUS-098
therefore keeps the forward parser frozen and trains only a reverse realizer on
frame -> English pairs, including the new paraphrase corpus.

## Components

- `ReverseModel`: compact 2-layer/dim-128 transducer trained from scratch for
  frame sequence -> English realization.
- `HybridTranslator`: fixed arm-C forward parser + new reverse realizer;
  `hypotheses`, `frame_nll`, `beam_hypotheses`, `propose`, `realize` delegate
  to the frozen parser; `realize_sequence` and `reverse_nll` use the new
  realizer.
- Training uses study only; development selects reverse progress and calibrates
  threshold; sealed exam runs in a cold child process.
- No external LLM, no 069 solver, no phrase lookup, no hardcoding.

## Expected interpretation

- If reverse development/realization improves, `realized`/`multi_frame`/
  `unseen_argument` and grounded responses may improve even though raw forward
  remains fixed.
- If forward errors still dominate, grounded rate remains limited by the parser;
  this experiment separates expression from understanding.
- Promotion remains `NONE`.
