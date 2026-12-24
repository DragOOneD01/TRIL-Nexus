# NEXUS-099 design notes

## Hypothesis

The 095R1/097R1/098 results showed that small word-level/template models plateau
on held-out paraphrases. NEXUS-099 tests a larger compact transformer trained
from scratch on a broader offline paraphrase corpus, with the same copy
mechanism and frozen cognitive core.

## Model

- `Translator099`: `TransducerR9(dim=192, nhead=4, num_layers=4, ff_dim=384,
  dropout=.10)` with word + character-ngram features and pointer copy.
- Trained from scratch (no parent weight initialization) on study only.
- Batch 8 study + 2 legacy replay; loss 0.35 forward + 0.35 reverse + 0.30
  replay; 4096 updates; lr 3e-4 with 64-step warmup.
- Development selects raw forward+reverse+replay; calibration uses zero-FP
  preference; sealed exam runs cold.

## Limits

- Word vocabulary + char n-grams, not BPE; no external LLM or pretrained model.
- Synthetic corpus; exam remains an honest unseen split.
- Promotion remains `NONE`.
