# NEXUS-116R1 design notes

## Why decomposed realization

NEXUS-115 parser reaches 152/160 and novel parse 8/8, but direct reverse
fails the held-out `there_in` negative template (greedy/beam novel 0-1/8). The
positive `there_in` template is in study, and negation transformations are
learned from seen positive/negative pairs. NEXUS-116R1 factors realization
into two supported operations:

1. **Base realizer:** semantic frame with polarity normalized to `@positive`
   maps to a positive surface realization.
2. **Polarity editor:** positive surface tokens plus `@polarity @negative`
   map to the negative surface realization.

The same compact 128x2 transducer is trained with three objectives:

- parser replay on study (protect NEXUS-115 parser);
- base realization loss on positive study rows (and positive partners of pairs);
- polarity-edit loss on matched study positive->negative pairs.

A standard reverse loss and reduced contrastive/invariance terms regularize the
shared representation. No held-out/dev/exam target is used for training.

## Inference

For a negative semantic target, decode base positive candidates first, then
apply the edit decoder to each of the top few base candidates. For positive
targets use the base candidates directly. Cold exam reports greedy, beam top,
semantic verified, faithful (semantic reparse + frame mismatch <= 1) and beam
oracle.

## Safety/honesty

- Frozen NEXUS-115 anchor parser gives a parse-retention reference.
- `parse_preserved_ge_anchor` is a gate.
- `beam_faithful` and open-lexeme diagnostics remain honest limitations.
- Promotion remains `NONE`.
