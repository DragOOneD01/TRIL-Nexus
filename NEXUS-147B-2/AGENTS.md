# NEXUS-147B-2

Approved phase B2: T1 internet-grounded evidence adjudication + T2 aggregate_total
extension/learned grounding, with dev-only early stop utility. Root TRIL-Nexus
instructions apply; NEXUS-147B-1 and all earlier artifacts/runs remain read-only.

- Reuses NEXUS-012 series patterns (gateway HTTPS boundary/provenance/snapshot,
  evidence assessment/source conflict, investigation/early-stop, premise
  verification discipline) without modifying series-12 files. No external LLM.
- T1 gateway: allowlisted public HTTPS providers only (Wikipedia REST,
  Wiktionary REST, Wikidata search, Datamuse); fixed host/path templates,
  public-IP DNS pinning, TLS hostname check, no redirects/proxy/cookies/
  credentials/compression; bounded body/time; raw bytes + sha256 + metadata
  saved; live requires `--live`; snapshot replay separate; no synthetic fallback.
- T1 competence: real provider packs as base; VERIFIED/UNVERIFIED/INVALID
  labels from transparent synthetic trust simulation (declared limitation, not
  web truth); small EvidenceAdjudicator trained with dev-only early stop;
  offline held-out-term exam from saved features.
- T2: new versioned `aggregate_total` operation extension (historical VM/core
  untouched) + small QueryIntentNet trained on bounded curriculum with dev-only
  early stop; offline held-out phrasing exam, native answer verification and
  standard-query retention; owner extraction explicit schema.
- Early stop monitors dev accuracy only (target 1.0, patience 2); restores best
  dev checkpoint; never reads exam labels; utility selfcheck included.
- No training of historical core; new parameters isolated checkpoints under
  run folder; all 16 sidecars, core unchanged, 11/11 access and retention gates.
- Taxonomy fields `capability_result`, `provenance_status`, `promotion`;
  `promotion` remains `NONE`; human semantic audit pending.
- New outputs use fresh folders under `NEXUS-147B-2/runs`.
