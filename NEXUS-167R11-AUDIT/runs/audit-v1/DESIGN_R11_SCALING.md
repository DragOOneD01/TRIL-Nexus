# NEXUS-167R11 scaling audit/design (PROPOSAL ONLY)

Status: read-only audit/design; no resources downloaded/processed, no training/inference/new architecture executed; owner approval required before R11 implementation; `promotion=NONE`.

## Starting baseline

- L/W/P/C/S chain passed; R10 diagnostic baseline `DIAGNOSTIC_COMPLETE` on 100 fresh controlled items (100/100, 40 correct abstentions, 0 overaccepts); borderline scope: 180 learned word concepts + 24 opaque typed semantic atoms; controlled-interface baseline, not general English.
- Current chain artifacts are read-only and hash-gated; R11 must not modify them.

## Rules for the whole R11 series

1. Mandatory retention: all prior L/W/P/C/S competences re-executed read-only and bit-identical; frozen artifacts SHA-256 unchanged.
2. Measured scalability at every tier: acquisition/teaching time, RAM, VRAM (0/not-applicable unless a neural component is separately approved), journal/disk size, retrieval/composition latency, cold-reload time; end-to-end not only binding time.
3. No exam contamination: curriculum sources and exams split by lemma/sense/synset, exact+near-duplicate decontamination, sealed exams, no verbatim glosses/example sentences in exams; licence ack + provenance; no raw third-party text in artifacts.
4. No cognition substitution: definitions/dictionary entries are lessons/evidence, never answer lookup; no external LLM/agent; HRL/Frontier/native-observable verification remain authority; semantic readings are revisable hypotheses; abstention valid.
5. Experimental target, not obligation: 3000 concepts is a staged experimental target; each tier must be pre-registered and validated before the next; stop and diagnose on retention/transfer/scaling degradation.

## Proposed source/licence policy (owner must approve before use)

- WordNet: Princeton WordNet License (permissive, attribution/notice required); synsets/lemmas/glosses as lexical lessons; synset/lemma splits; no automatic gloss=meaning claim.
- Wiktionary: CC BY-SA (attribution + share-alike obligations); snapshot/version/attribution recorded; derivative data handling reviewed before storing; definitions remain candidate lessons, not truth.
- Educational real-language corpora: only datasets with explicit local licence files and `--license-ack`; no uncontrolled web scraping; no runtime network; no official GSM8K test access; no SVAMP training.
- All resources stored outside version deliverables as local snapshots with SHA-256/provenance; run artifacts store hashes/statistics and derived curriculum records, not raw third-party prose.

## Proposed bounded scaling plan (R11+; fresh versions per change)

- R11-AUDIT (this version): inventory/licence/scaling design only.
- R11-SOURCE (if needed): licence-ack snapshot manifest audit of owner-provided local snapshots (WordNet/Wiktionary/corpus); no network; verify hashes/licences and build decontaminated sense/lemma pools.
- Tier 0 baseline: 24 grounded concepts / 180 learned words (frozen; R10 baseline).
- Tier 1: 100 grounded semantic concepts, curriculum/exam split, new words + typed atoms/meanings from public lessons; acquisition/transfer/retention/cold reload/conflict/abstention; diagnose failure taxonomy; compare R10 baseline.
- Tier 2: 500 concepts (relations/categories/states/contexts); same gates + scaling metrics + lesion/retention controls.
- Tier 3: 1000 concepts (functional vocabulary + broader composition); measure scaling curve and stop criteria.
- Tier 4: 3000 concepts (context-dependent/polysemous senses) only if prior tiers pass pre-registered thresholds and resource budgets remain inside owner hardware (i7-6700K, 16 GB RAM, GTX 1060 6 GB if VRAM ever relevant).

## Each tier must include

- Separate curriculum vs dev vs sealed exam pools (lemma/sense/synset split, exact+near-duplicate decontamination); human/curated independent exam authoring or sealed holdout.
- Semantic lexicon journal with provenance, conflict fail-closed, retraction/restore, cold reload; separate lexical word memory vs semantic meaning vs contextual sense (polysemy + abstention).
- Acquisition, transfer, composition/bind, claim verification, semantic-constrained reasoning/abstention, negative/insufficiency probes, false-accept bounded.
- Contribution comparison vs structure-only/lesion/ablation where applicable; definitions/glosses must not be accepted as understanding without application/evidence checks.
- Retention re-execution of all prior stages (L/W/P/C/S and prior R11 tiers); resource/scaling metrics; protocol gates separate from capability; promotion NONE; human semantic audit pending.

## Stop criteria (pre-registered before each tier)

- Stop/diagnose (do not force next tier) if retention drops, transfer/abstention/false-accept floors fail, conflicts/retractions are not fail-closed, cold reload differs, or latency/memory/disk/RAM growth exceeds the pre-registered budget.
- A weak tier result is preserved as versioned evidence and diagnostic data, not hidden or overwritten.

## Explicit non-goals

- No grammar/construction discovery claim (separate NEXUS-168 audit), no external LLM/teacher, no dictionary-lookup answers, no uncontrolled internet ingestion, no new neural architecture/training/dependency without separate owner approval, no semantic veto over HRL/evidence, no production promotion.
