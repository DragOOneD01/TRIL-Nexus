# NEXUS-147B-2 design — T1 internet evidence competence + T2 aggregate_total

## Series-12 reuse map (inspected read-only)

- `nexus012.py`: fixed-host HTTPS gateway boundary, public-IP pinning/TLS,
  no redirects/proxy/cookies/credentials, bounded body/time, raw bytes +
  sha256 + retrieval metadata, live vs local snapshot separation, source
  provenance/conflict/abstention discipline.
- `nexus012r2.py` / `NEXUS-012R2.md`: small permutation-invariant evidence
  adjudicator, copies/stale/revision/conflict/abstain rules, rule comparator.
- `nexus012r4.py` / `nexus012r5.py`: evidence selection and learned
  investigation stop policy; trajectory stops on invariant/confident answer or
  budget (early-stop analogue).
- `nexus012r6.py`: recursive premise verification, source families including
  certified/noisy/uninformative, hybrid abstention, dev-selected checkpoint.
- Explicit series-12 limits kept: NEXUS-012 is a fixed controlled gateway (one
  Census TSV) plus synthetic restricted HTML; R2-R6 use synthetic trust/data,
  not general internet comprehension or autonomous web learning. B2 therefore
  claims only a bounded diagnostic, not open-domain internet learning.

## T1 — internet evidence adjudication

- Gateway `gateway147b2.py`: allowlist providers:
  `en.wikipedia.org` REST summary, `en.wiktionary.org` REST definition,
  `www.wikidata.org` wbsearchentities, `api.datamuse.com` synonyms; HTTPS only,
  public IP DNS pinning, TLS verification, no redirects/proxy/cookies/
  credentials/compression; generated query paths only; bounded body/time.
- `acquire_terms`: live only with `--live`; raw JSON stored under
  `out/internet-cache/<provider>/<term>.json` + `manifest.jsonl` with URL,
  fetched_at, HTTP status, content-type, ETag, sha256, bytes, extracted
  label/description. Snapshot mode reads saved bytes as local unverified origin.
  No synthetic fallback on failure; provider errors recorded.
- Terms split: train (`penguin`, `paper`, `book`), dev (`dolphin`, `lamp`,
  `bridge`), exam (`owl`, `desk`, `harbor`) — disjoint terms.
- Evidence pack per term uses real provider validity; training curriculum
  enumerates transparent synthetic trust variants (active provider subset,
  hash-bad, conflict, stale, duplicate) with contract labels
  VERIFIED/UNVERIFIED/INVALID. Rule comparator included; this is adjudication
  competence over internet-source packs, not web truth.
- New `EvidenceAdjudicator` MLP (16->48->48->3, ~3k params) trained on train,
  dev-only early stop target 1.0/patience 2, best dev checkpoint restored;
  offline exam on held-out terms from saved features; thresholds accuracy >=0.98,
  zero false accepts; parameters bounded.

## T2 — aggregate_total + learned intent grounding

- New versioned `native_aggregate147b2.py` adds `aggregate_total` over world
  inventory facts for an owner (init/amend/add/sub; missing inventory/underflow
  fail closed). Historical grammar/VM/core files are read-only; this is a new
  versioned extension, explicitly not a historical-native claim.
- New `QueryIntentNet` (512 hashed token/char n-gram features -> 64 -> 32 -> 3
  classes: aggregate_total / standard_query / unknown_request, ~35k params)
  trained on bounded template curriculum, dev-only early stop target 1.0,
  patience 2, best dev checkpoint restored.
- Exam offline on held-out frames; aggregate predicted -> owner schema +
  native aggregate execution; standard predicted -> existing frozen model/native
  route retention; unknown -> abstention; checks no false aggregate and native
  answers correct. No phrase-to-answer table/hardcoded answer; owner extraction
  is the only explicit bounded interface schema.

## Early stop (`early_stop147b2.py`)

Monitors dev/selection metric only at evaluation milestones; stops when
`dev_accuracy >= target` (default 1.0) for `patience` consecutive checks and
`step >= min_steps`; tracks best dev state by (accuracy, -loss) and restores it;
returns `stopped_early`, `stop_step`, `steps_saved`, `stop_reason`. Never reads
exam labels/metrics. Pure utility `selfcheck()` verifies early stopping on a
controlled sequence.

## Gates / limitations

- historical integrity gates (inventory/16 sidecars/core/11 access/retention/
  HRL frozen); T1 provider coverage/raw hash/live acquisition/exam metrics;
  T2 selfchecks/class accuracies/no false aggregate/native answers; early stop
  respected; parameters bounded.
- PASS requires live acquisition (`--live`); snapshot replay yields diagnostic
  with provenance UNKNOWN.
- No external LLM; no arbitrary browsing; no general web comprehension;
  promotion NONE; human semantic audit pending.
