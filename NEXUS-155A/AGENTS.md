# NEXUS-155A

Token-level transformer + classical seq2seq training recipe pilot on the
approved local ASDiv/MAWPS source corpus. Root TRIL-Nexus instructions apply;
all earlier versions/runs/checkpoints read-only.

- New `tokenizer155a.py`: deterministic word/char hybrid tokenizer; numbers and
  number words map to `<num>` matching `quantities151.extract_quantities`
  occurrence order; frequent words/punctuation are tokens, OOV words fall back
  to character tokens; vocabulary built from train split only (no dev/sealed
  text). Selfcheck included.
- New `tokenmodel155a.py`: fresh isolated `CharMathSeq2Seq` token-level model
  (`dim=192, heads=4, layers=3, ff=512, dropout=0.2`), classic recipe AdamW +
  warmup/cosine decay + weight decay + label smoothing 0.05 + grad clipping +
  dev-only plateau early stop/best restore; token-level runtime reusing frozen
  151 quantity extraction/slot verification/stepwise planner/active abstention;
  dev-only safety calibration reused read-only from 153CR3R1.
- `run.py`: same salted split (`salt=NEXUS-153CR3`) as 154A/153CR3R1 for direct
  comparison; evaluates once sealed real split, exposed-50 diagnostic
  regression, SVAMP observed regression; all historical integrity/core/access/
  native retention gates; `--license-ack`; no Colab/cloud upload, no external
  LLM, no SVAMP challenge/GSM8K training, official GSM8K test sealed, no raw
  third-party text in artifacts.
- Honest reporting: `capability_result` is `PARTIAL`/`FAIL`, not `PASS` for
  protocol gates; `protocol_gates_all_true` reported separately;
  `promotion = NONE`; human semantic audit pending. New outputs under
  `NEXUS-155A/runs`.
