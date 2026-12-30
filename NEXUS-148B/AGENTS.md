# NEXUS-148B

GSM8K zero-shot diagnostic baseline. Root TRIL-Nexus instructions apply; all
earlier versions/runs remain read-only.

- No training, no external LLM, no benchmark-specific solver/parser/hardcoding;
  no test split download/access; diagnostic subset fixed from official train
  (sort by sha256(question), first 50; excluded from future training).
- Runtime questions file contains only `id`/`question`; evaluator gold is in a
  separate evaluator-only file; routes run in isolated child processes.
- Routes: NEXUS-136R4 frozen model parse + native probe; NEXUS-090R4
  open-vocabulary dialogue (fresh session per problem). Raw question only;
  numeric answer only when natively verified; otherwise abstention/parse
  failure recorded with reason.
- Results are published honestly as development-stage baseline: score,
  abstention, failure taxonomy, latency, RAM/VRAM; low/zero scores valid; no
  promotion threshold; `promotion = NONE`.
- GSM8K attribution/license addendum in `THIRD_PARTY_NOTICES_ADDENDUM.md`.
- New outputs use fresh folders under `NEXUS-148B/runs`.
