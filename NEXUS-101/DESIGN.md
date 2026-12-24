# NEXUS-101 design notes

## Motivation

In NEXUS-099/100, reverse was trained from scratch jointly with forward while
sharing one transducer and vocabulary. It therefore had no independent English
prior. NEXUS-101 separates expression from understanding:

- **forward** = frozen NEXUS-100R1 factorized top-k parser, read-only;
- **reverse** = separate NEXUS-093-sized transducer (`ReverseModel101`) with an
  English prior.

## Reverse training

1. **Prior initialization**: start from NEXUS-093 owner-run step 2048; expand
   vocabulary with study/replay tokens; copy shared word/output rows and all
   shape-compatible tensors.
2. **English pretraining**: on unique English texts from study + legacy replay
   only, train the existing pointer decoder with empty source and `@rev` marker
   to predict English tokens. No dev/exam text is used.
3. **Frame -> English training**: balanced study batches + replay reverse, with
   loss `0.70 * reverse + 0.20 * replay + 0.10 * english_lm`.
4. **Selection**: reverse-development exact probes first, then reverse NLL
   (frame -> authored response text), forward/replay constant from the frozen
   parser.

## Integration

`HybridTranslator101` delegates `hypotheses`/`analyze`/`frame_nll` to the frozen
NEXUS-100R1 parser and `realize_sequence`/`reverse_nll` to the new reverse model.
Calibration/threshold and top-k remain those of the frozen base parser, so the
experiment isolates reverse expression. HRL/Frontier remains the authority.
Promotion remains `NONE`.
