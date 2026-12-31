# Historical Archive and Version Index

Project founder and maintainer: **Drimbe Dragos Nicolae Petrisor**
(TRIL-Nexus / Project Wall-E). Copyright (c) 2026 Drimbe Dragos Nicolae
Petrisor.

**Status:** documentation index only. This file does not move, rename or edit
any historical implementation, checkpoint, run artifact or manifest.

## Evaluation taxonomy (applies going forward)

New evaluations keep two orthogonal fields separate, as defined in
`DOCS/docs/EVALUATION_TAXONOMY.md`:

- `capability_result`: `PASS` / `PARTIAL` / `FAIL` / `BLOCKED` / `NOT_RUN` /
  `UNKNOWN`;
- `provenance_status`: `VERIFIED` / `UNKNOWN` / `MISMATCH`.

`UNKNOWN` means the capability may exist while the evidence/provenance chain
is unresolved; it is not reported as `FAIL`, and it is distinct from `BLOCKED`
(evaluation could not execute). If provenance is `UNKNOWN` or `MISMATCH`, the
result is non-promotable until resolved. `promotion` remains a separate gate.
Historical reports keep their original labels; the taxonomy is applied to new
entries and analyses from 2026-12-30 onward.

## Preservation rule

TRIL-Nexus uses a flat, immutable version layout:

- version implementations live in their original `NEXUS-###` / `NEXUS-###R#`
  directories;
- historical runs, prepared splits, checkpoints, journals, seals and reports
  remain under their original `runs/` paths;
- scripts, manifests and integrity gates reference those exact relative paths;
- moving old directories into an `Archive/` folder would break imports,
  integrity checks, pinned external evaluations and historical provenance.

The Git history, tagged commits and GitHub releases are the actual archive.
This document is the human-readable index of that history. Older README labels
may say `IMPLEMENTED_NOT_RUN` even when a completed `runs/` report exists; the
run artifacts and reports take precedence when documenting what was actually
executed.

## Current snapshot

| Area | Current reference | Status / note |
|---|---|---|
| Public provenance | commit `9f7b6c44c44ffafa1aca1590526f924d7aa84767` | CRLF bytes restored for six historical artifacts; fresh-clone hashes independently confirmed; provenance issue resolved |
| Public dependency hygiene | separate tracking item | `spacy`/`transformers` legacy import-chain issue reported by the independent evaluation; Engine-078 itself does not instantiate external pretrained models |
| Validated language baseline | NEXUS-116R1 / NEXUS-116R2R1 | strict faithful 110/160; novel 7/8; schema oracle 159/160; 20/20 contrasts; promotion `NONE` |
| Latest exploratory category line | NEXUS-117R1 | mixed diagnostic result; promotion `NONE` |
| Latest failed category revision | NEXUS-117R2 | regression vs R1; preserved as failure evidence; promotion `NONE` |
| OOV entity/OOV predicate language interface | NEXUS-118R1 | hybrid structural parse 47/51 (NEXUS-115) and 46/51 (NEXUS-116R1); unseen entities 15/15; unseen entities + OOV predicates 8/8 and 7/8; seen retention 13/13; promotion `NONE` |
| Continual language acquisition | NEXUS-119 | new_only and replay both selected step 0 (no real updated checkpoint); frozen baseline retained; diagnostic only; promotion `NONE` |
| Bounded synthesis and procedure-library line | NEXUS-120 / NEXUS-121 / NEXUS-122 / NEXUS-123 | no-library 5/8 vs library 8/8 on 8 tasks; order effects at 8 and 16 tasks; deferred recovery sweeps bring all 7 orders to 16/16 using accumulated library; persistence verified; no neural weights; promotion `NONE` |
| Evidence-grounded intermediate competency discovery | NEXUS-124 | unique intermediate procedure discovered for `fourteen_x` with ablation utility and transfer to `twelve_x`; ambiguous `ten_x` and unsolvable `square`/`twenty_x` abstain; isolated symbolic over native 015G VM; promotion `NONE` |
| HRL Frontier-mediated competency selection architecture | NEXUS-125 / NEXUS-126 / NEXUS-127 / NEXUS-128 | frozen HRL Frontier (`FrozenFrontierEngine`, R7/R006) predicts reachability over evidence/relation graphs and selects intermediate procedures; NEXUS-126 removes Python utility ranking/path encoding; NEXUS-127 multi-hop common-anchor graph; NEXUS-128 candidate-local anchors/goals; ties/no reachable -> no commitment with no Python fallback; fresh transfer suites audited; promotion `NONE` |
| Concept-grounded language reference | NEXUS-136R4 direct-frozen step-2048 | four arms x 2048 updates; cold held-out seen-concept exam 96/96 (saturated); direct-frozen best on harder diagnostics NEXUS-137/138; promotion `NONE` |
| Latest contextual binding/library line | NEXUS-139R1 / NEXUS-140 | explicit definition binding 6/6 and 12/12 held-out/cold reload; noisy/multi-definition 16/16, negatives 7/7 fail-closed, chains 16/16, compositions 12/12, 32 aliases; promotion `NONE` |
| Latest consequence-induction line | NEXUS-141 / NEXUS-142R2 / NEXUS-143R1 | effect-class induction; progressive confirmation/narrowing/retraction; attribute/item unique resolution; attribution audit explicit (external hypothesis enumeration, HRL planner scheduling, native VM verification); promotion `NONE` |
| Revision of 128 HRL selection | NEXUS-128R1/R2/R3 | candidate-local HRL Frontier selection reproduces external baseline on all 20 progressive stages (290 calls, frozen config); action/attr queries pass; promotion `NONE` |
| Latest autonomous-hypothesis inventory/loop | NEXUS-144A / NEXUS-144B | 144A read-only inventory of 42 mechanisms and gaps; 144B retrieval-driven hypotheses from public observation worlds + HRL planner (84 calls) + HRL Frontier selection (78 calls) + persistent memory/cold reload, all gates pass; capability_result `PASS` (diagnostic scope), provenance_status `VERIFIED`, promotion `NONE` |
| Native Cognitive Language Grounding (166A line) | NEXUS-166A → 166A-4 | Phase-0 audit + stages 1–6 on frozen 136R4/HRL/VM/journal; 166A-3 failed on a 5-group native-VM world and was fixed in 166A-3R1; 166A-4 internalized 12 surfaces into a deep-copied Factor136 vocabulary with ConceptMemory alignment/lesions; all 166A-4 gates true, 38/38 probes, capability `PARTIAL`, promotion `NONE` |
| Real-language ConceptMemory pilot | NEXUS-166B | Fresh token-level seq2seq + learned token→ConceptMemory projection on real ASDiv/MAWPS silver evidence graphs; matched 164B split; dev extraction 67.4%/sealed 58.3%, dev e2e 61.8%/sealed 55.7%, SVAMP 10.3%; all protocol gates true; audit found it did not implement letters→words→phrases or Academy staged rules; capability `PARTIAL`, promotion `NONE` |
| Staged real-language L→W→P→C | NEXUS-167R2 (final: `PARTIAL_OR_FAILED`; 167/R1 failed startup) | Fresh fix after 167 NameError and R1 selfcheck fixture; final: L heldout char acc 0.2539 (<0.40 floor, mastery False); W dev micro-F1 0.8820/macro 0.8569 (mastery True); P simple extraction 0.6447/e2e 0.3421 (mastery True); C full dev extraction 0.6009/e2e 0.2489, sealed 0.5793/0.2066 (mastery False); simple retention 0.6447→0.6184 (retained True); only `stage_l_mastery` and `stage_c_mastery` failed; vs 164B dev extraction −6.01pp, dev e2e −35.62pp, sealed e2e −30.63pp, SVAMP 5.1%; capability `PARTIAL`, promotion `NONE` |
| Stage-L-only diagnostic | NEXUS-167R3 / R3R1 / R3R2 (final R3R2 `STAGE_L_MASTERY_NOT_REACHED_DIAGNOSTIC_COMPLETE`) | Strict no-W/P/C diagnostic after 167R2 rule violation; R3 wrapper closed import/selfcheck fixes; R3R2 fixed masked-position prediction gather; R3R2 all protocol gates true, no downstream executed, threshold 0.40 unchanged; best arm `masked_bgru128` stable all-position accuracy `0.3525` (SE 0.0133, CI 0.3246–0.3782; legacy 0.3555) vs unigram 0.1266 / bigram 0.3024; masked64 0.3277, full_recon64 0.3150; rollback 0 vs legacy-would-rollback 3 on masked64; capability `FAIL` (mastery not reached), provenance `VERIFIED`, promotion `NONE` |
| Character-level TRIL reuse audit | NEXUS-167R5-AUDIT / R1 | **R1 `AUDIT_COMPLETE`**: direct 166A→character reuse not established (0 letter concepts, no char probes, no native orthographic verifier, no binding140 position binding, no 166A-4 char encoder); reusable patterns listed; independent L1–L4 + verify/repair exam specs proposed with owner-approval floors; masked-character 0.40 retained historical only; no training/inference/network/new architecture; promotion `NONE` |
| Stage-L explicit LetterConceptSpace exams | NEXUS-167R5 / R5R1 / R5R2 / R5R3 / R5R4 (final R5R4 `STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED`) | Owner-approved explicit letter space (no external adapter, no neural encoder/training/W-P-C); R5R1 fixed selfcheck nesting, R5R2 fixed selfcheck untaught-form fixture, R5R3 added missing `--fit-dir`, R5R4 fixed L1 prediction normalization + L2 positions_of gold recomputation; final all protocol gates true, L1 identity 52/52 & discrimination 400/400 & unknown 5/5, L2 200/200 binding/order 100/100, L3 compose 84/84/order 160/160, L4 recall 200/200/reconstruct 80/80/repair 80/80/verify 40/40/abstention 70/70, false-accept 0, cold reload verified, conflict fail-closed; historical masked 0.40 referenced only; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. Still controlled symbolic explicit concept-space pilot, not general language or Stage W/P/C. |
| Stage-W word concepts + mandatory Stage-L comparison | NEXUS-167R6 (`STAGE_W_WORD_CONCEPTS_PASSED`) | Controlled explicit word-concept learner; 180 taught words/unique opaque concepts; with-Stage-L vs without-Stage-L under identical stream/evaluation; both W1 recall 180/180, unseen abstention 65/65, false-accept 0; with-Stage-L W2 variant transfer 540/540 vs without 0/540, W3 repair 120/120 vs without 0/120 (abstention 37/37 both); W4 exposures-to-criterion 60 vs 240 (4.0×), fixed-budget (60) accuracy 1.0 vs 0.25, final 1.0 both; causal ablations no-uppercase drops W2 1.0, no-repair drops W3 repair 1.0; both cold reloads verified; Stage L parent verified/retained; all protocol/integrity/access/retention gates true; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. Pilot scope: orthographic transfer/efficiency, opaque concept IDs, no semantic grounding or Stage P/C. |
| Stage-P phrase concepts + mandatory Stage-W comparison | NEXUS-167R7 (`STAGE_P_PHRASE_CONCEPTS_PASSED`) | Controlled phrase-composition pilot over frozen Stage-W word memory (180/180 vocabulary coverage), synthetic phrase token sequences, phrase meaning = ordered tuple of opaque word-concept IDs; identical 150-phrase teaching stream both arms; both P1 recall 150/150, unseen abstention 30/30, false-accept 0; WITH Stage W P2 composition 150/150 & case variants 100/100 vs WITHOUT 0/100, P3 order 120/120 vs 0/120, P4 unique reconstruction 80/80 vs 0/80 (abstention 45/45 both), P5 valid 40/40 & word-typo repair 40/40 & phrase repair 40/40 vs 0 all (abstention 55/55 both); causal ablations no-word-repair drops P5 typo 1.0 and no-uppercase drops P2 variants 1.0; both cold reloads verified; Stage W/L parent verified/retained; all protocol/integrity/access/retention gates true; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. Pilot scope: compositional phrase binding/reuse, no semantic roles/grammar/Stage C. |
| Stage-C composed hierarchical structures + mandatory Stage-P comparison | NEXUS-167R8 (`STAGE_C_COMPOSED_STRUCTURES_PASSED`) | Controlled explicit ordered-tree composition over frozen Stage-P runtime (chains to Stage-W/L): 120 taught structures, 150 known phrases; both arms bound 120/120, conflict fail-closed; C1 recall 120/120, unseen abstention 30/30, false-accept 0 both; WITH Stage P C2 composition 120/120 & case variants 80/80 vs WITHOUT 0/120 & 0/80; C3 order/hierarchy 100/100 vs 0/100; C4 cross-phrase binding 80/80 vs 0/80; C5 unique reconstruction 60/60 vs 0/60 (abstention 40/40 both); C6 valid 30/30, word-typo repair 30/30, selective leaf repair 30/30, selective bind repair 25/25 vs 0 all (abstention 44/44 both); causal ablations: phrase-memory-only drops C2 variants 1.0 & C5 reconstruct 1.0, no-word-repair drops C6 typo 1.0, no-uppercase drops C2 variants 1.0; cold reload both arms verified; Stage L/W/P retention re-executed bit-identically on original public exams, frozen artifacts unchanged; all protocol/integrity/access/retention gates true; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. Pilot scope: structural composition/binding/order-hierarchy/partial/selective repair only; no semantic layer/grammar discovery claimed. |
| Stage-S semantic-layer audit/design | NEXUS-167R9-AUDIT (`AUDIT_COMPLETE`) | Read-only audit/design: L/W/P/C chain verified (21 recorded parent artifact hashes ok); semantic/grounding reference components inventoried (151/152B/157A/166A/166A-4/166B/167/156A/128R1/R8); gap evidence: R6/R7/R8 journals have only opaque concept IDs/structures, no semantic fields, no direct semantic bridge to R8; bounded Stage-S design proposal written (grounded lexicon journal, semantic composition over frozen structures, verification, separate contribution arms/ablations S1–S6, explicit non-goals no grammar discovery/LLM/veto); all protocol gates true; `capability_result=INVENTORY_ONLY`, provenance `VERIFIED`, promotion `NONE`. |
| Stage-S bounded semantic layer | NEXUS-167R9 (`STAGE_S_SEMANTIC_LAYER_PASSED`) | Implemented audited design over frozen L/W/P/C: 24 selected learned word concepts assigned opaque typed semantic atoms (8 entity/8 object/4 quantity/4 action) via public curriculum; lexicon journal bound 24/24, conflict fail-closed, retraction roundtrip, cold reload; both arms pass S0 structure control 60/60; WITH semantic layer S1 recall 24/24, unseen 20/20, S2 composition 60/60, bindings 60/60, variants 50/50, S3 true 30/30, false rejection 30/30, unresolved 20/20, S4 reconstruct unique 25/25 (abstention 35/35), repair unique 20/20 (abstention 25/25); structure-only baseline 0 on semantic positives with same structural control and abstention; causal ablations lexicon lesion retracts 20 entries → S1 recall 4/24, S2 composition 0/60, S0 structure control stays 60/60; no-semantic-bind → S2 bindings 0/60; cold reload both arms verified; L/W/P/C competences re-executed bit-identically; all protocol/integrity/access/retention gates true; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. Pilot scope: opaque typed atoms controlled semantics, no real-world dictionary or grammar discovery, no semantic veto/authority. |
| Integrated L/W/P/C/S diagnostic baseline | NEXUS-167R10 (`DIAGNOSTIC_COMPLETE`) | Fresh 100-item diagnostic over frozen R9 runtime (new seed, new structural ref prefixes rp/rb, fresh unseen/ungrounded words, disjoint from R9 public payloads, overlap 0); D1 lexical unknown 15/15, D2 known-word semantic gap 15/15, D3 semantic claims 20/20, D4 semantic composition 20/20, D5 semantic reasoning 20/20, D6 structure control 10/10; totals 100/100, correct abstentions 40, overaccepts 0, missed positives 0, wrong-ok 0, failure taxonomy empty; no promotion threshold; L/W/P/C/S competences re-executed bit-identically, frozen artifacts SHA-256 unchanged, fresh reload deterministic; all protocol/integrity/access/retention gates true; `capability_result=DIAGNOSTIC_ONLY`, provenance `VERIFIED`, promotion `NONE`; `diagnostic-baseline.json` written for R11. Interpretation: controlled-interface consistency/retention baseline, not evidence of general English or reasoning; real-world semantic expansion remains R11. |
| Semantic-vocabulary scaling audit/design | NEXUS-167R11-AUDIT (`AUDIT_COMPLETE`) | Read-only audit/design after R10: R10 baseline verified (100/100 totals match, 34 recorded parent artifact hashes ok), current state 180 word concepts + 24 semantic lexicon entries; local source inventory shows only `external/real-datasets` (SVAMP LICENSE present) + `external/tire0011-evaluation`; WordNet/Wiktionary/educational corpora absent locally; `DESIGN_R11_SCALING.md` proposes source/licence policy (WordNet permissive + attribution; Wiktionary CC BY-SA review; licensed corpora with `--license-ack`; no uncontrolled scraping), rules (mandatory retention, measured scalability incl. RAM/journal size/latency/cold reload/VRAM 0/NA, no exam contamination by lemma/sense/synset, no cognition substitution), staged tiers 24→100→500→1000→3000 with pre-registered stop criteria and per-tier requirements; non-goals no grammar discovery/168-AUDIT separate/LLM/dictionary lookup answers/semantic veto; all protocol gates true; `capability_result=INVENTORY_ONLY`, provenance `VERIFIED`, promotion `NONE`. |
| Tier-1 semantic vocabulary expansion (24→100) | NEXUS-167R11 (failed at cold-reload child) → NEXUS-167R11R1 (`R11_TIER1_SEMANTIC_EXPANSION_PASSED`) | Variant 2 (owner-selected): existing licensed ASDiv/MAWPS word-type chain + transparent public curriculum, no WordNet/Wiktionary/network/training; R11 failed only at missing `import subprocess` after all Tier-1 work; R11R1 wrapper injected import read-only. Final: 100 grounded concepts (legacy 24 exact preserved + 76 new opaque typed atoms: entity20/object20/property20/quantity16/action24) bound 100/100, conflict fail-closed, retraction roundtrip; fresh Tier-1 exams (320 items) all 100%: structure control 20/20, recall 100/100, unseen abstention 20/20, composition 60/60, bindings 40/40, claims true 25/25 & false 25/25, reasoning unique 12/12 + abstention 18/18; frozen R9 24-entry baseline on same items: recall 24/100, composition/bindings/claims/reasoning unique 0, abstention parity 20/20 & 18/18, structure control 20/20; scaling: journal 3243→12043 bytes (~3.7× for 4.17× concepts), load 0.299→0.388 ms, Tier-1 predict 24.4 ms/320 items (`0.076 ms/item`), reload deterministic, tracemalloc peak 715,257 bytes, VRAM 0/NA; legacy grounded predictions preserved (expected semantic growth differences 20 on prior ungrounded abstention items); cold reload verified; L/W/P/C/S/R10 retained bit-identically; historical Transformer 164B/166B reference read-only, no head-to-head claim (different task; matched R169 future); all protocol/integrity/access/retention gates true; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. Controlled opaque-atom pilot; next tier >180 words requires lexical expansion or provided external sources. |
| Tier-2 semantic vocabulary expansion (100→500) | NEXUS-167R11T2 (`R11_TIER2_SEMANTIC_EXPANSION_PASSED`) | Variant 2: lexical expansion 180→600 learned word concepts (legacy R6 180 exact preserved + 420 new real train word types) + 500 grounded semantic lexicon (legacy Tier-1 100 exact preserved + 400 new; new types relation/category/state/context added) bound 600/600 words & 500/500 semantics, conflict fail-closed, retraction roundtrip; fresh Tier-2 exams (830 items) all 100%: structure control 30/30, recall 500/500, unseen 20/20, composition 100/100, bindings 60/60, claims true 40/40 & false 40/40, reasoning unique 16/16 & abstention 24/24; frozen Tier-1 100-concept baseline on same items: structure 0/30, recall 100/500, semantic positives 0, abstention parity 20/20 & 24/24; scaling: word journal 23,809→78,847 bytes, lexicon 12,043→58,717 bytes, word load 1.92→10.55 ms, lexicon load 1.95→2.64 ms, Tier-2 predict 35.7 ms/830 (0.043 ms/item), reload deterministic, tracemalloc peak 1,393,693 bytes, VRAM 0/NA; legacy Tier-1 grounded predictions preserved (10 expected semantic-growth differences on prior ungrounded abstention items); cold reload verified; L/W/P/C/S/R10/R11 Tier-1 retained bit-identically; Transformer reference read-only no head-to-head; all protocol/integrity/access/retention gates true; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. |
| Tier-3 semantic vocabulary expansion (500→1000) | NEXUS-167R11T3 (`R11_TIER3_SEMANTIC_EXPANSION_PASSED`) | Variant 2: lexical 600→1200 word concepts (legacy Tier-2 600 preserved + 600 new real train word types) + 1000 grounded lexicon (legacy Tier-2 500 preserved + 500 new; new types process/attribute/modifier/frame added); bound 1200/1200 words & 1000/1000 semantics, conflict fail-closed, retraction roundtrip; fresh Tier-3 exams (1465 items) all 100%: structure control 40/40, recall 1000/1000, unseen 25/25, composition 150/150, bindings 80/80, claims true 60/60 & false 60/60, reasoning unique 20/20 & abstention 30/30; frozen Tier-2 500-entry baseline on same items: structure 1/40, recall 500/1000, composition 3/150, bindings 4/80, claims ~1/60, reasoning unique 0/20, abstention 25/25 & 29/30; scaling word journal 78,847→159,819 bytes, lexicon 58,717→117,581 bytes, word load 5.18→11.65 ms, lexicon load 1.84→4.11 ms, predict 50.3 ms/1465 (0.034 ms/item), reload deterministic, tracemalloc peak 2,228,028 bytes, VRAM 0/NA; legacy Tier-2 grounded predictions preserved (10 expected semantic-growth differences); cold reload verified; L/W/P/C/S/R10/R11/Tier-2 retained bit-identically; Transformer reference read-only no head-to-head; all protocol/integrity/access/retention gates true; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. Note: 100% reflects controlled symbolic exact operators at all grounded concepts, not general semantics. |
| Tier-4 semantic vocabulary expansion (1000→3000) | NEXUS-167R11T4 (`R11_TIER4_SEMANTIC_EXPANSION_PASSED`) | Variant 2: lexical 1200→3000 word concepts (legacy Tier-3 1200 preserved + 1800 new real train word types; synthetic fill 0) + 3000 grounded lexicon (legacy Tier-3 1000 preserved + 2000 new across all 13 types); bound 3000/3000 words & 3000/3000 semantics, conflict fail-closed, retraction roundtrip; fresh Tier-4 exams (3715 items) all 100%: structure control 50/50, recall 3000/3000, unseen 20/20, composition 250/250, bindings 120/120, claims true 100/100 & false 100/100, reasoning unique 25/25 & abstention 50/50; frozen Tier-3 1000-entry baseline on same items: structure 0/50, recall 1000/3000, composition 2/250, bindings 1/120, claims 0/100 & 2/100, reasoning unique 0/25, abstention 20/20 & 50/50; scaling word journal 159,819→396,632 bytes, lexicon 117,581→356,751 bytes, word load 2.95→7.13 ms, lexicon load 1.86→4.04 ms, acquisition new words 6.34 ms / semantic 9.92 ms, predict 138.9 ms/3715 (0.037 ms/item), reload deterministic, tracemalloc peak 4,631,207 bytes, VRAM 0/NA; legacy Tier-3 grounded predictions preserved (15 expected semantic-growth differences); cold reload verified; L/W/P/C/S/R10/R11/Tier-2/Tier-3 retained bit-identically; Transformer reference read-only no head-to-head; all protocol/integrity/access/retention gates true; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. All 3000 words are real licensed train word types (no synthetic fill); controlled exact-symbolic ceiling, not general semantics/context sense. |
| Discovery vs selection audit/design | NEXUS-168-AUDIT (`AUDIT_COMPLETE`) | Read-only audit/design before R12: Tier-4/Tier-3 chain verified (54 recorded parent artifact hashes ok; 3000 grounded concepts, synthetic fill 0, scaling recorded); discovery/abstraction/hypothesis/selection/evidence reference components inventoried (124, 128R1/128R3, 144B/145B, 156A, 157A, 152B, 090R1, 166A/166A-4, Tier-4 foundation); `DESIGN_R12_DISCOVERY.md` proposes bounded domain (grounded transfer/inventory before-after states + public sentences; held-out transfer; paraphrase equivalence discovery; unknown verb + active evidence_need; contradiction/retraction/cold reload/reuse), mandatory separation generator/HRL-Frontier selector/native verifier, mandatory baselines (hand-coded schema, selection-only, random/shuffled states, language-only, causal ablations, separate Transformer baseline) and separate metrics; non-goals no hardcoded grammar/semantic switchboard/LLM/hidden solver/training without approval/semantic veto; all protocol gates true; `capability_result=INVENTORY_ONLY`, provenance `VERIFIED`, promotion `NONE`. |
| Bounded discovery pilot (R12) | NEXUS-167R12 (failed HRL import path) → NEXUS-167R12R1 (`R12_BOUNDED_DISCOVERY_PASSED`) | R12 failed only at `ModuleNotFoundError: synth120` in HRL selector import chain (`relational128 → relational127 → structural126 → synth120`); R12R1 wrapper added existing `NEXUS-120` to `sys.path` and rebound `HERE`/`VERSION`; no algorithm change. Final: generic role-position generator (120 primary + 360 paraphrase hypotheses; proposals 1/1; no target grammar table) + public-state verifier + frozen HRL Frontier selector (device CPU, 12 calls main / 76 total, checkpoint hashes unchanged); schemas 3; fresh 52-query pilot all 1.0: main transfer 12/12, paraphrase 16/16, unknown-before abstention 4/4, unknown-after reuse 8/8, unknown-still 4/4, after-restore 4/4, insufficient 4/4; protocol conflict/retraction/restore/insufficient all true; controls: hand-coded 1.0, selection-only fixed-list 1.0 (6 candidates), random/shuffled 0 commits, language-only 0 invented/28 abstained, role ablations all 0.0, remove-all experience 0.0 (remove-one still 1.0 — redundant), evidence ablation 0.0; cold reload verified; L/W/P/C/S/R10/R11 Tier1-4 and 168-AUDIT chain retained/integrity; Transformer reference read-only, matched comparison remains R169; all protocol gates true; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. Weakness: saturation/too easy for discovery claim (hand-coded and selection-only also 1.0; remove-one redundant); harder independent tests required. |
| Harder R169 evaluation audit/design | NEXUS-169-AUDIT (`AUDIT_COMPLETE`) | Read-only audit/design after R12R1: chain + 63 recorded parent hashes verified; R12 failed run preserved; R12 saturation explicitly documented (all query blocks 1.0, hand-coded/selection-only 1.0, remove-one 1.0); available sources/references inventoried read-only (Tier-4, evidence157a, Transformer 164B/166B summaries, SVAMP/ASDiv/MAWPS paths/license, exposed-50, tire0011); `DESIGN_R169_HARDER_EVAL.md` proposes harder independent R169 with held-out compositional splits/systematicity, ambiguity/context, multi-step/counterfactual transfer, multiple unknown-word acquisition/noisy evidence, noise/distractors/insufficiency, and separate matched real-language arm (ASDiv/MAWPS salted split + SVAMP observed + exposed-50; official GSM8K test sealed), mandatory frozen baselines/controls/ablations, separate Transformer 164B/166B reference arms, sealed exam, saturation stop criterion; all protocol gates true; `capability_result=INVENTORY_ONLY`, provenance `VERIFIED`, promotion `NONE`. |
| Harder native independent exam (R169-A) | NEXUS-169A (`R169A_HARD_EXAM_COMPLETED`) | Synthetic arm A over frozen R12R1 runtime, 64 fresh sealed-gold items in six categories; protocol gates all true (R12R1/chain/audit169 + 63 parent hashes verified, HRL frozen, L/W/P/C/S/R10/R11 Tier1-4 + R12R1 retained bit-identically, cold reload verified, controls/ablations pass). Honest capability result: overall 32/64=0.50, false accepts 8; H1 held-out combinations 12/12; H2 multi-event 0/8; H3 ambiguity/context 4/12 (4 conflict false accepts); H4 counterfactual update/restore 4/8; H5 unknown acquisition 8/12; H6 false-accept guards 4/12 (4 invalid-slot false accepts); category mastery only H1; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. No real-language matched Transformer arm (reserved R169-B); failures are real limits of frozen R12R1, not code/protocol errors. |
| Real-language matched comparison (R169-B) | NEXUS-169B (`R169B_REAL_LANGUAGE_COMPARISON_COMPLETE`) | Read-only matched comparison on identical frozen salt=NEXUS-158A ASDiv/MAWPS split (dev233/sealed271), SVAMP1000, exposed50; stored rows for 164B/166B/167R2 replayed/aligned/hash-verified; current validated native chain has no raw-language question→answer interface → honest unsupported/abstain arm 0/N. Results (dev extraction/e2e; sealed extraction/e2e; SVAMP e2e; exposed50 e2e): Transformer 164B 66.09%/60.52%; 60.15%/51.29%; 10.70%; 0%; Transformer 166B 67.38%/61.80%; 58.30%/55.72%; 10.30%; 0%; historical native 167R2 60.09%/24.89%; 57.93%/20.66%; 5.10%; 0%; current chain raw unsupported/abstain 0% all. Paired e2e deltas: 166B vs 164B dev +1.29pp, sealed +4.43pp, SVAMP −0.40pp; 167R2 vs 164B dev −35.62pp, sealed −30.63pp, SVAMP −5.60pp; 167R2 vs 166B dev −36.91pp, sealed −35.06pp, SVAMP −5.20pp. Native structured-evidence reference 163AR1 dev/sealed structured spec 100% (233/233, 271/271) vs raw-language gap; bottleneck is language interface (synonyms/paradigms/raw composition), not arithmetic/VM. All protocol/retention/integrity gates true; `capability_result=FAIL` for current chain raw-language scope, provenance `VERIFIED`, promotion `NONE`. No training/Transformer runtime inference/raw text stored; external curriculum separate. |
| Independent audit tooling | NEXUS-116R2R2 / R3 / R4 / R5 | binary pilot, two-axis owner self-audit, clean external-reviewer server and offline reviewer archive; no automatic labels |
| External evaluation reference | `DOCS/docs/EXTERNAL_AUDIT_TIRE0011.md` | read-only audit of `tire0011/tril-nexus-evaluation` |
| Frozen native core | `NEXUS-078` / `NEXUS-090R4` / `NEXUS-091R4` lineage | used read-only by current language experiments; integrity-gated |

No research artifact in this repository is a production promotion; `NONE`
remains the promotion status for all diagnostic results.

## Native and formal lineage

| Version(s) | Role | Preserve as |
|---|---|---|
| `NEXUS-005*`, `NEXUS-006`, `NEXUS-007`, `NEXUS-008` | HLR core, controller, learned verifier and graph reasoning | frozen native checkpoints and lineage |
| `NEXUS-009`, `NEXUS-010` | learned repair/recovery and content-addressed episodic memory | native reasoning and memory evidence |
| `NEXUS-011`, `NEXUS-012*` | epistemic/investigation and premise verification | source provenance and epistemic lineage |
| `NEXUS-013*`, `NEXUS-014*` | Academy, source discovery, curriculum and learning-process cartography | native/Academy lineage |
| `NEXUS-015C`–`015L`, `NEXUS-015H`, `NEXUS-015IR1`–`IR3` | formal arithmetic/procedure VM, curriculum discovery, persistent/global investigation | formal VM and historical competency store |
| `NEXUS-016`–`NEXUS-027*` | post-math composition, Academy grounding, translation and epistemic acquisition experiments | partial/failed and bounded findings preserved as evidence |
| `NEXUS-028*`, `NEXUS-029`–`NEXUS-075*` | historical language, research, safety, multimodal and grounding modules | legacy modules; not all are required by current language experiments |
| `NEXUS-076*`, `NEXUS-076-E1` | contextual/premise reconsideration and Academy context validation | frozen native prerequisites |
| `NEXUS-077`, `NEXUS-078` | acquisition reconstruction and bounded grounded acquisition Engine | native acquisition interface and integrity surface |
| `NEXUS-079`, `NEXUS-080*`, `NEXUS-081*` | semantic addressing and related acquisition/composition branches | historical evidence; some branches are failed/partial |
| `NEXUS-083*` | Academy R1/R2/B/C/D/E and cartography experiments | curriculum/grounding lineage; reports preserved |
| `NEXUS-084`–`NEXUS-089R1` | dialogue, compositional execution, acquired frames and memory integration | frozen native dialogue lineage |
| `NEXUS-090`–`NEXUS-090R4` | record/replay recovery, lexical evidence, transactional Frontier and open-vocabulary dialogue | latest native dialogue/runtime lineage |
| `NEXUS-091R4`, `NEXUS-092`, `NEXUS-092R1` | frozen native setup and historical pre-language integration checks | used read-only by language experiments |
| `NEXUS-120`–`NEXUS-128` | bounded typed synthesis/procedure library, deferred recovery, intermediate competency discovery, and frozen HRL Frontier-mediated structural/relational utility selection (`FrozenFrontierEngine`) | bounded competency-discovery and HRL selection architecture reference; promotion `NONE` |
| `NEXUS-116R2R2`–`R5` | human-audit tooling and reviewer packages | evaluation-only tooling; no claim/checkpoint change |

Historical report markdown files at repository root (`NEXUS-002.md` through
later root reports) and historical `runs/NEXUS-...` artifacts are part of the
same immutable record. Do not remove them to reduce clutter.

## Language research line (NEXUS-093–NEXUS-117R2)

This is the diagnostic language lineage summarized in
`DOCS/docs/EXPERIMENTS.md`; all results are synthetic and promotion remains
`NONE`.

| Version | Change / role | Key diagnostic result |
|---|---|---|
| `NEXUS-093`–`NEXUS-106` | early learned language/grounding and pre-factorized experiments | historical exploratory lineage; not a validated replacement baseline |
| `NEXUS-107` / `107R2` | factorized semantic translator | 132/132 on narrow seen-template/unseen-vocabulary split |
| `NEXUS-108` / `108R1` | polarity and held-out combinations; flat vs factorized | factorized 120/160; novel 0/40; flat 111/160 |
| `NEXUS-109` / `109R1` | balanced 15/16 factorial study, polarity pairs, invariance | dev parse 149/160; novel parse 0/10 |
| `NEXUS-110` | entity masking, factor-specific attention, contrastive/invariance | parse 160/160, novel 10/10; novel realization 0/10 |
| `NEXUS-111` / `111R1` | staged parse→reverse, frozen parser verifier, beam search | parse 160/160; verifier exploit accepted malformed strings |
| `NEXUS-113` / `113R1` | Semantic Contract v2 generic constraints and `@which_entity` | shifted split parse 160/160; novel realization 0/8 |
| `NEXUS-114` / `114R1` | layered epistemic audit and native evidence bridge | state separation passed; native core unchanged |
| `NEXUS-115` | open-predicate/morphology, argument-only masking, char n-grams | parse 152/160; novel 8/8; unseen inflection 40/48; open lexemes 6/8; beam faithful 105/160; novel 1/8 |
| `NEXUS-116` / `116R1` | decomposed faithful realizer: positive base + learned polarity edit | parse 152/160; novel 8/8; beam faithful 110/160; novel 7/8 |
| `NEXUS-116R2` / `116R2R1` | evaluation-only audit; strict metric + authored schema oracle + contrasts + 57-item human sheet | strict 110/160 (novel 7/8); schema 159/160; contrasts 20/20; human audit pending |
| `NEXUS-117` | initial hierarchical type curriculum attempt | failed before training on metric-name mismatch (`type_category_rate`); preserved as failure |
| `NEXUS-117R1` | category-balanced fix + category heads | diagnostic; curriculum parse 108/120, novel 0/6; direct parse 98/120, novel 6/6; faithful 65.0%/60.8%; promotion `NONE` |
| `NEXUS-117R2` | curriculum schedule + reused NEXUS-116R1 decomposed realizer | regression overall; curriculum parse 91/120, novel 6/6; direct parse 97/120; faithful 50.8%/55.0%; preserved as failure; promotion `NONE` |

### Audit and reviewer artifacts

- `NEXUS-116R2R1/runs/audit-v1/` contains the historical 57-item audit sheet.
- `NEXUS-116R2R2/` contains the first local binary `ACCEPT`/`REJECT` HTML audit
  interface; its CSV is a **pilot/draft** (binary labels were hard to apply
  consistently to semantic vs literal distinctions).
- `NEXUS-116R2R3/` separates semantic fidelity (`EQUIVALENT`, `PARTIAL`,
  `AMBIGUOUS`, `INCORRECT`) from linguistic correctness (`GRAMMATICAL`,
  `MALFORMED`). Its completed CSV is recorded as an **owner preliminary
  self-audit by a non-native English reviewer with limited English
  proficiency**, not independent human ground truth.
- `NEXUS-116R2R4/` is the local-server clean reviewer package (anonymous IDs,
  no owner labels/scores/groups).
- `NEXUS-116R2R5/` is the no-install offline HTML reviewer package for an
  independent fluent/native English reviewer; reviewer results are pending.

## Concept-grounded acquisition, competency discovery and semantic induction line (NEXUS-118–NEXUS-144B)

All entries are diagnostic, read-only over the validated frozen core and
NEXUS-136R4 direct-frozen checkpoint unless stated otherwise; promotion is
`NONE` throughout.

### Current layered working architecture (NEXUS-136R4–NEXUS-143R1)

- **Frozen native foundation (read-only):** NEXUS-078/085/086/090R3 runtime
  lineage, frozen HRL/contract composer (`nexus021r1`), native formal VM
  (`015IR3`/`015G`), epistemic/memory components; enforced by
  `core.unchanged()`, 11 NEXUS-090R1 access regressions, native retention and
  read-only checkpoint sidecars.
- **Frozen HRL Frontier selection architecture (NEXUS-125–128):**
  `nexus039_frontier_core.FrozenFrontierEngine` (R7/R006 reachability)
  selects intermediate procedures over evidence/relation graphs; no Python
  fallback; bounded symbolic VM domain; currently not integrated with the
  NEXUS-136R4 language model.
- **Concept-grounded language model (NEXUS-136R4 `direct-frozen`):** 128-dim,
  2-layer Transformer encoder (4 heads, FF 256, dropout 0.10, max_len 32),
  learned `ConceptMemory` over 22 concept IDs + lexical association +
  action/item/attribute concept heads + owner/quantity copy pointers;
  checkpoint step-2048 with direct curriculum, frozen native core and no
  trainable adapter.
- **External diagnostic harness (NEXUS-139R1–143R1):** isolated lexical/
  progressive JSON journals; Python harness enumerates/updates hypotheses;
  frozen model parses substituted utterances; native VM/Frontier executes and
  verifies. In NEXUS-142R2 the HRL contract planner only scheduled
  `probe -> reconcile -> finalize` in the `hrl_planned` arm (72 controller
  calls); hypothesis generation remained external and results matched the
  external arm exactly.
- Diagrams and a detailed architecture legend are in
  `DOCS/docs/CURRENT_ARCHITECTURE.md`.

```mermaid
flowchart TD
    subgraph EXT["External diagnostic harness (NEXUS-139R1–143R1; Python)"]
        P["Structured observations"] --> H["Hypothesis enumeration / progressive update"]
        H --> J["Isolated JSON journals (no answer keys)"]
        J --> Q["Query evaluation / consensus / cold reload"]
    end
    subgraph LM["Frozen NEXUS-136R4 direct-frozen model"]
        M["Concept-grounded Transformer + ConceptMemory<br/>lexical association + role heads + copy pointers"]
        S["select_objective frozen top-1"]
        M --> S
    end
    subgraph CORE["Frozen native core (read-only, integrity-gated)"]
        VM["Native VM / Frontier execution<br/>core.unchanged(), 11 access regressions, retention"]
    end
    H -- "substituted utterance/query" --> M
    S -- "candidate objective" --> VM
    VM -- "native verification/answer" --> H
    S --> Q
    VM --> Q
    subgraph HRLP["NEXUS-142R2 attribution arm only"]
        HP["Frozen HRL contract planner schedules<br/>probe -> reconcile -> finalize (72 calls)<br/>no hypothesis generation"]
    end
    H -. "scheduled operations" .-> HP
    HP -. "same implementations/results" .-> H
```

```mermaid
flowchart LR
    E["Public probe evidence / behavior-relation graph"] --> G["Host builds evidence/relation graph"]
    G --> F["Frozen HRL Frontier<br/>FrozenFrontierEngine (R7/R006 reachability)"]
    F --> SEL["HRL predicted reachability counts<br/>tie/no reachable -> no commitment"]
    SEL --> H["Selected intermediate procedure h"]
    H --> VM["Native 015G formal VM"]
    VM --> U["Utility/ablation/fresh transfer (scoring only)"]
    A["Direct-edge / BFS witnesses<br/>audit-only, no fallback"] -.-> SEL
```

| Version(s) | Change / role | Key diagnostic result |
|---|---|---|
| `NEXUS-118` / `NEXUS-118R1` | dynamic entity binding with OOV predicate preservation; R1 fixed duplicate `summary.json` write | hybrid structural parse 47/51 on NEXUS-115 and 46/51 on NEXUS-116R1; unseen entities 15/15; unseen entities + OOV predicates 8/8 and 7/8; seen retention 13/13; unseen inflection 5/7; frozen checkpoints unchanged; promotion `NONE` |
| `NEXUS-119` | continual language acquisition new lesson with/without replay, hybrid structural mask, frozen NEXUS-115 baseline | both `new_only` and `replay` selected step 0 (no real updated checkpoint: `selected_has_real_checkpoint=False`); frozen baseline 47/51 probes; diagnostic only; promotion `NONE` |
| `NEXUS-120` | bounded typed synthesis + procedure library on native 015G formal VM; no neural weights | `no_library` 5/8 tasks / holdout 20/32; `library` 8/8 / holdout 32/32 with 8 whole-root procedures; search nodes 1145 vs 162; persistence verified; promotion `NONE` |
| `NEXUS-121` | acquisition-order experiment on same 8 tasks/grammar/library | `simple_to_complex` 8/8 and `random_3` 8/8; `random_1/2` 7/8; `complex_to_simple` 5/8; up to 6 later tasks reused earlier verified procedures; persistence verified; promotion `NONE` |
| `NEXUS-122` | 16-task whole-root procedure library, 7 fixed acquisition orders | `simple_to_complex` 16/16 holdout 64/64; `random_4` 14/16; `random_1/2` 13/16; `random_3` 12/16; `random_5` 10/16; `complex_to_simple` 6/16; all libraries persisted; promotion `NONE` |
| `NEXUS-123` | deferred competency acquisition with recovery sweeps using only accumulated whole-root library | all 7 orders reached 16/16 / holdout 64/64 after recovery; recovered 10 tasks in `complex_to_simple`, 2–6 in random orders, 0 in `simple_to_complex`; persistence verified; promotion `NONE` |
| `NEXUS-124` | evidence-grounded intermediate competency discovery over native 015G VM; no HRL integration yet | unique intermediate `h` discovered for `identifiable_fourteen_x` with ablation utility and transfer to `twelve_x`; `ambiguous_ten_x` -> `AMBIGUOUS_HYPOTHESES`; `square`/`twenty_x` -> `ABSTAIN_NO_HYPOTHESIS`; isolated bounded symbolic; promotion `NONE` |
| `NEXUS-125` | competency utility selection integrated with frozen HRL Frontier (`FrozenFrontierEngine`, R7/R006 reachability); host encodes observable utility profiles as contract-graph path lengths; no Python fallback | unique and multi cases `HRL_SELECTED_AND_SOLVED` with utility true; `abstain_twenty_x` -> `ABSTAIN_NO_HYPOTHESIS`; 34 controller calls; no new parameters/weights; promotion `NONE` |
| `NEXUS-126` | structural competency utility with frozen HRL Frontier reachability over evidence graphs; no Python utility ranking/path-length answer encoding; arms B/C/D | all arms select/solve unique case; multi cases selected/solved in B/D, `HRL_TIE` in C (abstain, no fallback); abstain case no commit; 900 Frontier calls; fresh transfer partial (2/3); promotion `NONE` |
| `NEXUS-127` | relational multi-hop compression utility over frozen HRL Frontier; common union of C anchors + actual one-step public-probe behavior relations; direct/BFS audit only | all non-ambiguous cases `HRL_RELATIONAL_SELECTED_AND_SOLVED`; `abstain_twenty_x` abstains; transfer `3/3` unique, `0/3` multi ten/eleven, `2/3` multi thirteen; 364 Frontier calls; no fallback; promotion `NONE` |
| `NEXUS-128` | candidate-local relational utility over frozen HRL Frontier; each candidate uses own C anchors/own B goals; direct/BFS audit only | all non-ambiguous cases `HRL_LOCAL_SELECTED_AND_SOLVED`; `abstain_twenty_x` abstains; transfer 2/3 in each case (baseline already solved one target); 763 Frontier calls; no new parameters/weights; promotion `NONE` |
| `NEXUS-132` | Semantic Contract v3, eight fine-grained possession/containment relations | 448/448 in-domain parse/realization; 16/16 held-out composition; promotion `NONE` |
| `NEXUS-133R1` | transfer diagnostics for contract v3 | in-contract retention 100%; unseen lexeme relation 15/60; benign paraphrase full parse 0/8; forced commitments; promotion `NONE` |
| `NEXUS-134` | real HRL/Frontier handoff probes | 11/11 native access regressions; 9/9 handoff probes with raw utterance and independent objective; 0 wrong unconditional commits; promotion `NONE` |
| `NEXUS-135` | autonomous objective grounding localization | `L132` 2/6 candidates / 0 selected; `N090` 2/6; `BOTH` 4/6 candidates / 2/6 selected; arm D reference 8/8; no wrong unconditional commits; promotion `NONE` |
| `NEXUS-136` → `NEXUS-136R4` | fix lineage (R1 corpus surface fix, R2/R3/R4 tensor/attention-pooling fixes); concept-grounded model + learned ConceptMemory + lexical association + copy pointers + optional trainable HRL adapter; 4 arms x 2048 updates | all 4 arms 96/96 on cold held-out seen-concept exam (saturated); historical core unchanged; promotion `NONE` |
| `NEXUS-137` | harder diagnostics on all 16 NEXUS-136R4 checkpoints | `direct-frozen` best: 15/20 at step 512, 14/20 at 2048; paraphrase 5/6; multi-clause 3/4; all arms context-introduced lexeme 0/4 and justified abstention 0/4; promotion `NONE` |
| `NEXUS-138` | larger harder confirmation on 16 checkpoints | `direct-frozen` best from step 512 onward: 25/38; multi-clause 6/8; paraphrase 7/10; context lexeme 0/8 and abstention 0/6 all arms; promotion `NONE` |
| `NEXUS-139` / `NEXUS-139R1` | Steps A/B/C: read-only inventory; explicit definition contextual lexical binding; bounded alias-library reuse; R1 fixed cold-reload Path/string bug | Step B 6/6 bindings; held-out 12/12 before/after cold reload; Step C chain 5/5 and composition 8/8 before/after reload; integrity/access/retention gates pass; promotion `NONE` |
| `NEXUS-140` | harder explicit binding + fail-closed negatives + larger library | noisy/multi-definition 16/16 bound; negatives 7/7 expected fail-closed statuses (ambiguous/unresolved/conflict), library unchanged; held-out 16/16 before/after reload; chains 16/16; compositions 12/12; 32 aliases; promotion `NONE` |
| `NEXUS-141` | consequence-based action-effect induction (no explicit definitions) | `daxes` compatible `{gets,receives}` `add`; `blorps` `{eats,loses}` `sub`; `zaps`/`plinks` inconsistent no commit; induced queries 6/6 vs baseline 3/6; cold reload 6/6; effect-only claim; promotion `NONE` |
| `NEXUS-142` → `NEXUS-142R2` | progressive cumulative evidence, confirmation/retraction, pipeline-vs-HRL attribution; R1 fixed diagnostics `emit` collision/archive duplicate; R2 fixed `maves-obs-1` arithmetic (7+2=9) | `maves` underdetermined→partial `add`→confirmed→contradiction `inconsistent` + retracted; `vorns` consistent `sub`; `zaps` inconsistent; external vs HRL-planned identical on 8 stages (HRL planner 72 controller calls, external 0); recency-only control flips as expected; provisional queries 4/4; final `maves` refused and `vorns` 3/3; cold reload matches; journal no answer keys; promotion `NONE` |
| `NEXUS-143` / `NEXUS-143R1` | role-aware progressive differentiation across attributes, items and actions; R1 fixed quill worlds exceeding native inventory VM 4-group limit | `zorb` attribute: underdetermined→partial `{blue,green}`→resolved unique `{blue}`→contradiction retracted; `quill` item: underdetermined→partial `{boxes,cups}`→resolved unique `{cups}` retained; `blims` action: `effect_resolved add {gets,receives}` then contradiction retracted (synonymy ceiling); recency-only controls match flips; stage-1 partial queries diverge/no commitment 2/2; stage-2 resolved 2/2; final retracted `zorb` refused and retained `quill` correct; cold reload matches; all gates pass; promotion `NONE` |
| `NEXUS-144A` | read-only inventory + design input for autonomous hypothesis generation | 42 components scanned; all interface markers found; 16 checkpoint sidecars unchanged; cognitive flow map of existing mechanisms vs gaps across observation, retrieval, hypothesis generation, verification planning, native execution, HRL selection, acquire/revise/abstain, persistent memory; no inference/training/network; `capability_result=INVENTORY_ONLY`, `provenance_status=VERIFIED`, promotion `NONE` |
| `NEXUS-144B` | bounded autonomous-hypothesis loop after 144A | evidence streams `vora` (attribute) and `shen` (item): candidates retrieved from public observation worlds, progressive partial→resolved/confirmed/retracted; HRL contract planner 84 controller calls scheduling retrieve→propose→verify→select/reconcile; frozen HRL Frontier 78 calls; evidence queries: retracted `vora` refused, retained `shen` correct; memory aliases `zeph/lorp/frin` acquired 3/3 and memory probes 3/3 before/after cold reload; all integrity/access/retention gates pass; **limitation clarified: semantic role (attribute vs item) was supplied by harness probes and was NOT discovered autonomously**; `capability_result=PASS` (bounded diagnostic), `provenance_status=VERIFIED`, promotion `NONE` |

### Recent report paths

- `NEXUS-118R1/runs/dynamic-v2/REPORT.md`
- `NEXUS-119/runs/continual-v1/REPORT.md`
- `NEXUS-120/runs/synthesis-v1/REPORT.md`
- `NEXUS-121/runs/order-v1/REPORT.md`
- `NEXUS-122/runs/whole-root-v1/REPORT.md`
- `NEXUS-123/runs/deferred-v1/REPORT.md`
- `NEXUS-124/runs/discovery-v1/REPORT.md`
- `NEXUS-125/runs/utility-v1/REPORT.md`
- `NEXUS-126/runs/structural-v1/REPORT.md`
- `NEXUS-127/runs/relational-v1/REPORT.md`
- `NEXUS-128/runs/local-relational-v1/REPORT.md`
- `NEXUS-136R4/runs/concept-acquisition-v1/REPORT.md`
- `NEXUS-137/runs/harder-diagnostics-v1/REPORT.md`
- `NEXUS-138/runs/harder-confirmation-v1/REPORT.md`
- `NEXUS-139R1/runs/steps-abc-v1/REPORT.md`
- `NEXUS-140/runs/steps-abc-v1/REPORT.md`
- `NEXUS-141/runs/induction-v1/REPORT.md`
- `NEXUS-142R2/runs/progressive-v1/REPORT.md`
- `NEXUS-143R1/runs/roles-v1/REPORT.md`
- `NEXUS-144A/runs/inventory-v1/REPORT.md`
- `NEXUS-144B/runs/loop-v1/REPORT.md`

### Attribution and evidence limitations (cumulative)

- NEXUS-139R1/140 are explicit-definition lexical alias binding and alias-
  library reuse, not DreamCoder-scale program synthesis or general concept
  induction. Compatible surfaces are retained non-exclusively.
- NEXUS-125–NEXUS-128 form the existing bounded architecture in which the
  frozen HRL Frontier (`FrozenFrontierEngine`) actually mediates selection
  among candidate intermediate procedures via predicted reachability over
  observable evidence/relation graphs, with no Python fallback and with
  abstention on ties/no reachability. This is distinct from NEXUS-141–143,
  where hypothesis enumeration/update remained external Python capability code.
  A future run may test whether the newer acquisition/induction questions can
  be routed through the NEXUS-128 candidate-local HRL architecture.
- NEXUS-144B retrieved candidate values inside a role supplied by the
  experiment harness (`attribute` for `vora`, `item` for `shen`); autonomous
  discovery of the semantic category was NOT tested. Category-hypothesis
  discovery is the proposed next step (NEXUS-145 inventory/design).
- NEXUS-141/142R2/143R1 observations are structured independent evidence
  (world/query substitution + observed answer, or initial state + action
  utterance + observed final); unconstrained natural-conversation extraction
  is not demonstrated.
- Hypothesis enumeration and hypothesis-set update logic remains external
  Python capability code. In NEXUS-142R2 the frozen HRL contract planner
  schedules capability operations (`nexus021r1.graph` + composer paths) and the
  frozen model/native VM parse/execute/verify; native HRL did **not** enumerate
  hypotheses. NEXUS-143R1 does not claim native core hypothesis generation.
- Native action lexicon represents only quantity `add`/`sub` effects
  (`gets`/`receives`, `loses`/`eats`); quantity evidence cannot distinguish
  lexical synonyms within the same effect class. Attribute/item native
  semantics are distinguishable and can resolve unique surfaces.
- NEXUS-136R4 did not establish `concept_first` superiority (all arms 100% on
  saturated exam); training-method research remains open and separate from the
  no-weight-update continual-learning line.
- No production promotion is claimed; human semantic audit remains pending.

## Real-language and Native Cognitive Language Grounding line (NEXUS-145–NEXUS-167R2)

This section records the later real-language/grounding work after 144B so the
failed runs and discarded probes remain distinguishable from usable evidence.
All entries are diagnostic, read-only over earlier checkpoints unless stated;
`promotion` is `NONE` throughout and failed revisions are preserved in place.

### Compact lineage table

| Version(s) | Role / change | Key outcome / status |
|---|---|---|
| `NEXUS-145A` / `145B` / `145B-R1` | Read-only hypothesis inventory; autonomous category-discovery loop; R1 native-world/check fix | Category loop with common observation format (no supplied role), public-world candidate retrieval, HRL planner/Frontier and native VM; R1 category report recorded; diagnostic only, promotion `NONE` |
| `NEXUS-146` / `146R1` / `146R2` / `146R3R1` | Natural/conversational evidence acquisition arms A–D; R2 unseen-surface/phrasing; R3R1 first contact | Structured reference vs natural/conversational/unsolved epistemic branches; parser remains bounded transparent harness; reports preserved |
| `NEXUS-147A`–`147D` / `147B-1` / `147B-2` / `147B-2R1` / `147CR1` / `147DR1` | Planning, lexical/arithmetic foundation, audits and repairs | Pre-René planning/lexical foundation lineage; audits and failed/partial revisions preserved; no promotion |
| `NEXUS-148A` / `148B` | Real benchmark inventory and GSM8K exposed-50 diagnostic setup | Exposed-50 is diagnostic/regression only; official GSM8K test remains sealed; no training on GSM8K |
| `NEXUS-149A`–`149F` / `149BR1` / `149CR1`–`CR3` / `149D` / `149E` / `149FR1` | Formal/real math seq2seq, known-vocab, curriculum and pilot fixes | 149F/R1 diagnosed lexical underfitting/threshold collapse; repaired pilot and retained evidence; historical failure preserved |
| `NEXUS-150` / `NEXUS-151` / `151A` | Planning model, real quantity extraction + slot verifier/stepwise VM, audit | 151 quantities/slot runtime became shared native arithmetic/verifier substrate for later real-language work |
| `NEXUS-152A` / `152B` / `152C` / `152AR1` | Evidence schema, native justification J1–J8, raw evidence parser/audit | 152B justification and strict gap/abstention reused by 156/157/164/166B/167 runtime |
| `NEXUS-153A`–`153C` / `153CR1`–`CR3` / `153CR3R1` | Real ASDiv/MAWPS curriculum/parser/salted split and real-train model fixes | Salted split and real corpus parser reused later; failed syntax/partial revisions preserved |
| `NEXUS-154A` | Pre-René vs current architecture diagnostic | Comparative baseline only; preservation evidence |
| `NEXUS-155A` | Token-level transformer + classical seq2seq recipe on real ASDiv/MAWPS train | Best historical observed SVAMP exact 160/1000 (16%) with many wrong accepts; dev ~66.9%; not promoted |
| `NEXUS-156A` / `156AR1` | Native synthesis vs hybrid explicit tools; R1 syntax fix | Native synthesis/regression line; syntax-failed 156A preserved; external tools attributed separately when used |
| `NEXUS-157A` | Real-derived silver evidence graph schema + token extractor + synthesis | Shared 157A evidence vocabulary/curriculum/synthesis used by 164B/166B/167; silver labels derived from equations only |
| `NEXUS-158A` / `158AR1` | Direct real-teacher slot-program seq2seq + precision-targeted calibration | Dev ~69.1% plateau; strict abstention calibration; SVAMP observed regression only; no promotion |
| `NEXUS-159A` | Plateau diagnostic arms (small/large/augmented) | Dev ~70.4% large/aug; empirical plateau, not proof of universal ceiling; sealed observed; no promotion |
| `NEXUS-160A` / `160AR1` | Architecture/contract audit | Verified 136R4 100% cold exam, frozen 144B/145B/146 chain and 8 HRL contracts; green audit |
| `NEXUS-161A` | Single binary-op row audit | 1667/2574 rows single binary op; 100% pointer-ready; audit only |
| `NEXUS-162A` | Concept-math pilot on frozen model | Dev single-op 76 correct/13 wrong/63 abstain; sealed 73/21/82; sealed full 74/28/169; SVAMP 60/211/729; exposed-50 0/3/47; regression-diagnostic only |
| `NEXUS-163A` / `163AR1` | Structured evidence vs raw language diagnostic; R1 review | Structured spec 100% (233/233 dev, 271/271 sealed) vs raw 162A single-op dev raw top 67.1%/sealed 60.8%/sealed exact 41.5%; language/evidence interface is primary gap |
| `NEXUS-164A` / `164AR1` / `164AR2` / `164AR3` | Cognitive integration arms A–D on frozen 162A | R3 confirmed HRL arms A–D identical to frozen baseline; no semantic recovery/regression; no SVAMP evaluated in 164A; capability diagnostic |
| `NEXUS-164B` | Real ASDiv/MAWPS silver evidence extractor + 157A/152B/151/VM runtime | Dev extraction exact 66.1%, sealed 60.1%; end-to-end dev 60.5%, sealed 51.3%, SVAMP 10.7%, exposed-50 0%; protocol gates true, capability `PARTIAL`, promotion `NONE`; operator ack/license required |
| `NEXUS-165A` | Optional external-parser comparative baseline | Not run/absent; remains optional; do not assume results |
| `NEXUS-166A` | Phase-0 read-only audit/design for Native Cognitive Language Grounding | Audited 136R4 anchors, HRL contracts, 151/157A/162A interfaces; `promotion=NONE` |
| `NEXUS-166A-1` | NCLG stages 1–3: words→concepts, expressions→relations, sentences→state transforms, causal lexical lesions, cold reload | All 18 protocol gates true; 7/7 query checks; `capability_result=PARTIAL`, promotion `NONE`; bounded formal-inventory only |
| `NEXUS-166A-2` | NCLG stages 4–6: composition, unseen combinations, verbal explanations, prototype geometry/lesions | All protocol gates true; 17/17 query checks, 16 stage readings, 4/4 explanation probes, 3/3 category + 3/3 explanation ablations selective, 3/3 prototype lesions selective; promotion `NONE`; report retained |
| `NEXUS-166A-3` | First generalization/chain/contrast suite | **FAILED/PARTIAL_OR_FAILED**: five counterfactual probes used a 5-group inventory world, exceeding frozen native VM limit of 4 groups; architecture gates true but query/baseline/ablation/cold-reload gates cascaded false; preserved as failure evidence; do not use as capability result |
| `NEXUS-166A-3R1` | Fresh fix of 166A-3 workspace (4-group world) | All protocol gates true; 38/38 query checks, 8/8 explanation bindings, 3/3 conflicts fail-closed, 12/12 ablations selective, 4/4 prototype lesions selective, cold reload 38/38; `capability_result=PARTIAL`, promotion `NONE` |
| `NEXUS-166A-4` | ConceptMemory-native vocabulary internalization on frozen Factor136 + 164B audit | All gates true; 38/38 external and 38/38 internalized, checks equal; embedding copy exact; hidden-state equivalence max diff 0.0 (59 texts); ConceptMemory alignment 12/12 surfaces, 116/116 top-1, rank 1.0; 12/12 internalized ablations, 4/4 lesions; cold reload 38/38; prototype-anchor arm only 3/38 (negative result preserved); `capability_result=PARTIAL`, promotion `NONE` |
| `NEXUS-166B` | Real-language ConceptMemory projection: real token embeddings + learned token→ConceptMemory (48 prototypes) trained from scratch on ASDiv/MAWPS silver graphs | Matched split with 164B: dev extraction 67.4% (+1.29pp), sealed extraction 58.3% (−1.85pp), dev e2e 61.8% (+1.29pp), sealed e2e 55.7% (+4.43pp), SVAMP 10.3% (−0.4pp); all protocol gates true, but later audit found it skipped letters→words→phrases and Academy safe-step/replay rules; capability `PARTIAL`, promotion `NONE` |
| `NEXUS-167` | Attempted staged L→W→P→C + Academy-style safe-step + René controls | **FAILED at import**: undefined `curriculum153cr3` in module check (`import curriculum153cr3 as curriculum`); no training; error preserved |
| `NEXUS-167R1` | Import-check fix wrapper | **FAILED at startup selfcheck**: curriculum selfcheck fixture used all-ones probabilities vs partial gold, so `model167` and `curriculum167` selfchecks false; no training; preserved |
| `NEXUS-167R2` | Fixed curriculum selfcheck fixture + import check; staged L→W→P→C run | **PARTIAL_OR_FAILED, protocol gates false only `stage_l_mastery` + `stage_c_mastery`** (`NEXUS-167R2/runs/staged-real-r2-v1/REPORT.md`): Stage L heldout char accuracy 0.2539 (0.40 floor; 4 rollbacks/LR halvings); Stage W dev concept micro-F1 0.8820/macro 0.8569/exact-set 0.5236 (mastery True), sealed micro-F1 0.8623; no-letters control dev micro-F1 0.8809 (main gain +0.0011 micro, +0.0335 macro); Stage P dev-simple extraction 0.6447 (98/152)/e2e 0.3421 (52/152) mastery True, but no-words control extraction 0.6842 beat main P by 3.95pp; Stage C full dev extraction 0.6009 (140/233)/e2e 0.2489 (58/233), sealed 0.5793/0.2066, extraction floor passed but e2e floor 0.30 failed; Stage C simple-dev retention 0.6184 (from 0.6447) true; Stage C rolled back 3× on `safe_history_floor` and LR fell 0.0008→0.0001; dev calibration threshold 0.970 accepted only 68/233 (58 correct/10 wrong) with 165 abstentions; composed dev subset approximate extraction 0.568, e2e 0.086. vs 164B: dev extraction −6.01pp, sealed extraction −2.21pp, dev e2e −35.62pp, sealed e2e −30.63pp, SVAMP 5.1% vs 10.7% (−56 correct). capability `PARTIAL`, promotion `NONE`. |
| `NEXUS-167R3` / `R3R1` / `R3R2` | Stage-L-only orthographic diagnostic after 167R2 rule violation; R3R1 fixed selfcheck shape; R3R2 fixed masked-position prediction gather | **R3R2 `STAGE_L_MASTERY_NOT_REACHED_DIAGNOSTIC_COMPLETE`** (`NEXUS-167R3R2/runs/stage-l-diagnostic-r2-v1/REPORT.md`): protocol gates all true; no W/P/C executed; threshold 0.40 unchanged; best arm `masked_bgru128` stable all-position acc 0.3525 (SE 0.0133, CI 0.3246–0.3782; legacy 0.3555) vs unigram 0.1266 / bigram 0.3024; masked64 0.3277 (was 0.2539 under old rollback collapse; 0 rollbacks now vs 3 legacy-would-rollback), full_recon64 0.3150; position strata first 0.194/middle 0.370/last 0.444; capability `FAIL` (mastery not reached; correct/expected result, no code failure), provenance `VERIFIED`, promotion `NONE`. Do not proceed to Stage W; next step is another Stage-L-only objective/capacity/statistical diagnostic, not threshold relaxation. |
| `NEXUS-167R5-AUDIT` / `R1` | Read-only audit/design before any character-level TRIL mechanism | **R1 `AUDIT_COMPLETE`** (`NEXUS-167R5-AUDIT-R1/runs/audit-r1-v1/REPORT.md`): all protocol gates true, `capability_result=INVENTORY_ONLY`, provenance `VERIFIED`, promotion `NONE`; direct 166A→character reuse **not established** (0 letter concepts in ConceptMemory; no character probes in 166A; no native orthogonal verifier; binding140 no position binding; 166A-4 no char encoder); patterns reusable (journal/conflict/retraction/cold reload, HRL planner/Frontier, causal ablation, historical Academy safe-step/replay/rollback methodology); proposed independent L1–L4 + verify/repair exam specs with floors requiring owner approval; masked-character benchmark kept historical at 0.40 and not sole mastery proof; no training/inference/network/raw text/new architecture. |
| `NEXUS-167R5` / `R5R1` / `R5R2` / `R5R3` / `R5R4` | Stage-L-only explicit `LetterConceptSpace` + independent orthographic exams L1–L4 + verify/repair (owner-approved floors 0.95/0.90/0.90/0.90) | **R5R4 `STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED`** (`NEXUS-167R5R4/runs/orthographic-exams-r4-v1/REPORT.md`): all protocol/integrity/cold-reload gates true; 52/52 forms bound + conflict fail-closed; L1 identity 52/52, discrimination 400/400, unknown abstention 5/5; L2 binding 200/200, order 100/100; L3 compose 84/84, order 160/160; L4 recall 200/200, unique reconstruction 80/80, verify 40/40, repair 80/80, abstention 70/70; false accept 0; cold reload predictions/metrics identical; masked-character 0.40 historical reference only; no external adapter/neural encoder/training/W-P-C; capability `PARTIAL`, provenance `VERIFIED`, promotion `NONE`. Fix lineage: R5R1 selfcheck keys, R5R2 untaught-form fixture, R5R3 `--fit-dir`, R5R4 L1 evaluator normalization + L2 positions gold recompute. Controlled explicit symbolic pilot, not general language or Stage W/P/C. |
| `NEXUS-167R6` | Stage-W word-concept learner + mandatory with-Stage-L vs without-Stage-L comparison under equivalent exposures/evaluation | **`STAGE_W_WORD_CONCEPTS_PASSED`** (`NEXUS-167R6/runs/stage-w-words-v1/REPORT.md`): all protocol/integrity/cold-reload/Stage-L-retention gates true; 180 taught words (168 real train word types + 12 synthetic) mapped to 180 unique opaque concepts; both arms bound 180/180, conflict probe fail-closed; W1 recall 180/180, unseen abstention 65/65, false-accept 0 both; WITH Stage L W2 variant transfer 540/540 vs WITHOUT 0/540; WITH W3 unique repair 120/120 vs WITHOUT 0/120, abstention 37/37 both; W4 exposures-to-criterion 60 vs 240 (ratio 4.0), accuracy at 60-exposure budget 1.0 vs 0.25, final 1.0 both; causal ablations: no-uppercase associations drops W2 transfer 1.0, no-repair drops W3 repair 1.0; cold reload both arms predictions/metrics identical (no gold); Stage-L parent artifacts unchanged; capability `PARTIAL` (controlled lexical-association pilot; orthographic transfer/efficiency only, opaque concepts, no semantic grounding, no Stage P/C), provenance `VERIFIED`, promotion `NONE`. |
| `NEXUS-167R7` | Stage-P phrase-concept composition over frozen Stage-W memory + mandatory with-Stage-W vs without-Stage-W comparison under equivalent stream/evaluation | **`STAGE_P_PHRASE_CONCEPTS_PASSED`** (`NEXUS-167R7/runs/stage-p-phrases-v1/REPORT.md`): all protocol/integrity/cold-reload/Stage-W-L-retention gates true; Stage-W parent verified (180/180 word-memory vocabulary coverage), 150 taught synthetic phrases over 180 learned words, phrase meaning = ordered word-concept tuple; both arms bound 150/150, conflict probe fail-closed; P1 recall 150/150, unseen abstention 30/30, false-accept 0 both; WITH Stage W P2 composition 150/150 & case variants 100/100 vs WITHOUT 0/150 & 0/100; P3 order 120/120 vs 0/120; P4 unique reconstruction 80/80 vs 0/80 (abstention 45/45 both); P5 valid 40/40, word-typo repair 40/40, phrase repair 40/40 vs 0 all three (abstention 55/55 both); causal ablations: no-word-repair drops P5 typo repair 1.0; no-uppercase associations drops P2 variants 1.0; cold reload both arms predictions/metrics identical (no gold); capability `PARTIAL` (controlled symbolic phrase-composition pilot; no semantic roles/grammar discovery, no Stage C), provenance `VERIFIED`, promotion `NONE`. |
| `NEXUS-167R8` | Stage-C composed hierarchical structures over frozen Stage-P runtime + mandatory with-Stage-P vs without-Stage-P comparison, retention re-execution | **`STAGE_C_COMPOSED_STRUCTURES_PASSED`** (`NEXUS-167R8/runs/stage-c-structures-v1/REPORT.md`): all protocol/integrity/cold-reload/retention gates true; frozen Stage L/W/P parents verified; Stage L/W/P competences re-executed read-only on original public exams with bit-identical predictions; frozen artifacts SHA-256 unchanged; 120 taught structures over 150 known phrases, both arms bound 120/120, conflict probe fail-closed; C1 recall 120/120, unseen abstention 30/30, false-accept 0 both; WITH Stage P C2 composition 120/120 & case variants 80/80 vs WITHOUT 0/120 & 0/80; C3 order/hierarchy 100/100 vs 0/100; C4 cross-phrase binding 80/80 vs 0/80; C5 unique reconstruction 60/60 vs 0/60 (abstention 40/40 both); C6 valid 30/30, word-typo repair 30/30, selective leaf repair 30/30, selective bind repair 25/25 vs 0 all (abstention 44/44 both); causal ablations: phrase-memory-only drops C2 variants 1.0 & C5 reconstruct 1.0; no-word-repair drops C6 typo repair 1.0; no-uppercase drops C2 variants 1.0; capability `PARTIAL` (structural pilot only; no semantic layer/grammar discovery), provenance `VERIFIED`, promotion `NONE`. |
| `NEXUS-167R9-AUDIT` | Read-only semantic-layer audit/design after Stage C | **`AUDIT_COMPLETE`** (`NEXUS-167R9-AUDIT/runs/audit-v1/REPORT.md`): chain L/W/P/C passed, recorded parent hashes ok; semantic/grounding reference components inventoried (151/152B/157A/166A/166A-4/166B/167/156A/128R1/R8); R6/R7/R8 journals contain opaque concept IDs/structures only, no semantic fields/bridge; bounded Stage-S design + S1–S6 proposal and non-goals written; all protocol gates true; `capability_result=INVENTORY_ONLY`, provenance `VERIFIED`, promotion `NONE`. |
| `NEXUS-167R9` | Stage-S bounded semantic layer over frozen L/W/P/C: grounded typed lexicon journal, semantic composition/binds/claims, semantically constrained reconstruction/repair, separate contribution/lesion ablations, retention re-execution | **`STAGE_S_SEMANTIC_LAYER_PASSED`** (`NEXUS-167R9/runs/stage-s-semantics-v1/REPORT.md`): all protocol/integrity/cold-reload/retention gates true; 24 selected learned word concepts grounded with opaque typed atoms via public curriculum (8 entity/8 object/4 quantity/4 action), bound 24/24, conflict fail-closed, retraction roundtrip; both arms S0 structure control 60/60; WITH semantic layer S1 recall 24/24, unseen 20/20, S2 composition 60/60, bindings 60/60, variants 50/50, S3 true 30/30, false rejection 30/30, unresolved 20/20, S4 reconstruct unique 25/25 (abstention 35/35), repair unique 20/20 (abstention 25/25), false-accept 0; structure-only baseline 0 on semantic positives with same S0 control/abstention; causal ablations lexicon lesion (20 entries retracted) → S1 recall 4/24, S2 composition 0/60, S0 stays 60/60; no-semantic-bind → S2 bindings 0/60; cold reload both arms verified; L/W/P/C competences re-executed bit-identically + frozen hashes unchanged; capability `PARTIAL` (controlled opaque typed-atom semantic pilot; no real-world dictionary, no grammar discovery, no semantic authority/veto), provenance `VERIFIED`, promotion `NONE`. |
| `NEXUS-167R10` | Integrated L/W/P/C/S diagnostic baseline over frozen R9 runtime; fresh 100-item suite, failure taxonomy/attribution, no promotion threshold; baseline for R11 | **`DIAGNOSTIC_COMPLETE`** (`NEXUS-167R10/runs/diagnostic-v1/REPORT.md`): fresh 100 items disjoint from R9 public payloads (overlap 0), frozen reload deterministic; D1 lexical unknown 15/15, D2 semantic gap 15/15, D3 semantic claims 20/20, D4 semantic composition 20/20, D5 semantic reasoning 20/20, D6 structure control 10/10; totals 100/100, correct abstentions 40, overaccepts 0, missed positives 0, wrong-ok 0, failure taxonomy empty; L/W/P/C/S competences re-executed bit-identically, frozen artifacts SHA-256 unchanged; all protocol/integrity/access/retention gates true; `capability_result=DIAGNOSTIC_ONLY`, provenance `VERIFIED`, promotion `NONE`; `diagnostic-baseline.json` written for R11. Controlled-interface baseline only; not general English/reasoning evidence. |
| `NEXUS-167R11-AUDIT` | Read-only semantic-vocabulary scaling audit/design after R10 baseline | **`AUDIT_COMPLETE`** (`NEXUS-167R11-AUDIT/runs/audit-v1/REPORT.md`): R10 baseline verified (100/100, 34 parent artifact hashes ok), current 180 word concepts + 24 lexicon entries; local inventory only `external/real-datasets` (SVAMP LICENSE) and `external/tire0011-evaluation`; WordNet/Wiktionary/educational corpora absent locally; `DESIGN_R11_SCALING.md` defines source/licence policy, 4 series rules, tiers 24→100→500→1000→3000 with stop criteria, per-tier requirements and non-goals; all protocol gates true; `capability_result=INVENTORY_ONLY`, provenance `VERIFIED`, promotion `NONE`. |
| `NEXUS-167R11` | Tier-1 semantic-vocabulary expansion 24→100 over existing licensed word-type chain + transparent curriculum; baseline R9-24 comparison; scaling metrics; Transformer reference | **FAILED at cold-reload child launch** (`NameError: name 'subprocess' is not defined`): all Tier-1 lexicon/exam/baseline/scaling work had run; missing import; error preserved; fixed in R11R1. |
| `NEXUS-167R11R1` | Fix wrapper for R11 missing `import subprocess`; same Tier-1 semantics | **`R11_TIER1_SEMANTIC_EXPANSION_PASSED`** (`NEXUS-167R11R1/runs/tier1-semantic-r1-v1/REPORT.md`): 100 grounded concepts (legacy 24 exact + 76 new, legacy preserved), bound 100/100, conflict fail-closed, retraction roundtrip; fresh 320-item Tier-1 exams all 1.0 (structure control 20/20, recall 100/100, unseen 20/20, composition 60/60, bindings 40/40, claims true 25/25 & false 25/25, reasoning unique 12/12 & abstention 18/18); frozen R9 24-entry baseline on same items recall 24/100, rest semantic positives 0, abstention parity; scaling journal 3243→12043 bytes, load 0.299→0.388 ms, predict 24.4 ms/320 items (0.076 ms/item), reload deterministic, tracemalloc peak 715,257 bytes, VRAM 0/NA; legacy grounded predictions preserved with 20 expected semantic-growth changes on prior ungrounded abstention items; cold reload verified; L/W/P/C/S/R10 retained bit-identically; Transformer 164B/166B reference read-only no head-to-head yet; all protocol/integrity/access/retention gates true; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. |
| `NEXUS-167R11T2` | Tier-2 semantic-vocabulary expansion 100→500 over expanded licensed train word-type chain (180→600 word concepts), baseline Tier-1 comparison, scaling metrics | **`R11_TIER2_SEMANTIC_EXPANSION_PASSED`** (`NEXUS-167R11T2/runs/tier2-semantic-v1/REPORT.md`): 600 word concepts bound (legacy 180 preserved + 420 new real train word types), 500 grounded semantic concepts bound (legacy Tier-1 100 preserved + 400 new; types include relation/category/state/context), conflict fail-closed, retraction roundtrip; fresh 830-item Tier-2 exams all 1.0 (structure control 30/30, recall 500/500, unseen 20/20, composition 100/100, bindings 60/60, claims true 40/40 & false 40/40, reasoning unique 16/16 & abstention 24/24); frozen Tier-1 100-entry baseline on same items: structure 0/30, recall 100/500, semantic positives 0, abstention parity; scaling word journal 23,809→78,847 bytes, lexicon 12,043→58,717 bytes, word load 1.92→10.55 ms, lexicon load 1.95→2.64 ms, predict 35.7 ms/830 (0.043 ms/item), reload deterministic, tracemalloc peak 1,393,693 bytes, VRAM 0/NA; legacy Tier-1 grounded predictions preserved with 10 expected semantic-growth changes; cold reload verified; L/W/P/C/S/R10/R11 Tier-1 retained bit-identically; Transformer reference read-only no head-to-head yet; all protocol/integrity/access/retention gates true; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. |
| `NEXUS-167R11T3` | Tier-3 semantic-vocabulary expansion 500→1000 over expanded licensed train word-type chain (600→1200 word concepts), baseline Tier-2 comparison, scaling metrics | **`R11_TIER3_SEMANTIC_EXPANSION_PASSED`** (`NEXUS-167R11T3/runs/tier3-semantic-v1/REPORT.md`): 1200 word concepts bound (legacy Tier-2 600 preserved + 600 new real train word types), 1000 grounded semantic concepts bound (legacy Tier-2 500 preserved + 500 new; new types process/attribute/modifier/frame), conflict fail-closed, retraction roundtrip; fresh 1465-item Tier-3 exams all 1.0 (structure 40/40, recall 1000/1000, unseen 25/25, composition 150/150, bindings 80/80, claims true 60/60 & false 60/60, reasoning unique 20/20 & abstention 30/30); frozen Tier-2 500-entry baseline on same items: structure 1/40, recall 500/1000, composition 3/150, bindings 4/80, claims 1/60 & 3/60, reasoning unique 0/20, abstention 25/25 & 29/30; scaling word journal 78,847→159,819 bytes, lexicon 58,717→117,581 bytes, word load 5.18→11.65 ms, lexicon load 1.84→4.11 ms, predict 50.3 ms/1465 (0.034 ms/item), reload deterministic, tracemalloc peak 2,228,028 bytes, VRAM 0/NA; legacy Tier-2 grounded predictions preserved with 10 expected semantic-growth changes; cold reload verified; L/W/P/C/S/R10/R11/Tier-2 retained bit-identically; Transformer reference read-only no head-to-head; all protocol/integrity/access/retention gates true; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. Controlled exact-symbolic ceiling, not general semantics. |
| `NEXUS-167R11T4` | Tier-4 semantic-vocabulary expansion 1000→3000 over 3000 learned word concepts (1200 legacy Tier-3 + 1800 new real train word types, no synthetic fill), baseline Tier-3 comparison, scaling metrics | **`R11_TIER4_SEMANTIC_EXPANSION_PASSED`** (`NEXUS-167R11T4/runs/tier4-semantic-v1/REPORT.md`): 3000 word concepts bound (legacy 1200 preserved + 1800 real train word types, synthetic_fill_words=0), 3000 grounded semantic concepts bound (legacy Tier-3 1000 preserved + 2000 new across all 13 types), conflict fail-closed, retraction roundtrip; fresh 3715-item Tier-4 exams all 1.0 (structure 50/50, recall 3000/3000, unseen 20/20, composition 250/250, bindings 120/120, claims true 100/100 & false 100/100, reasoning unique 25/25 & abstention 50/50); frozen Tier-3 1000-entry baseline on same items: structure 0/50, recall 1000/3000, composition 2/250, bindings 1/120, claims 0/100 & 2/100, reasoning unique 0/25, abstention 20/20 & 50/50; scaling word journal 159,819→396,632 bytes, lexicon 117,581→356,751 bytes, word load 2.95→7.13 ms, lexicon load 1.86→4.04 ms, predict 138.9 ms/3715 (0.037 ms/item), reload deterministic, tracemalloc peak 4,631,207 bytes, VRAM 0/NA; legacy Tier-3 grounded predictions preserved with 15 expected semantic-growth changes; cold reload verified; L/W/P/C/S/R10/R11/Tier-2/Tier-3 retained bit-identically; Transformer reference read-only no head-to-head; all protocol/integrity/access/retention gates true; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. Controlled exact-symbolic ceiling, not general semantics/context sense. |
| `NEXUS-168-AUDIT` | Read-only audit/design for discovery of semantic/linguistic structure (R12); discovery vs selection separation; existing abstraction/epistemic components | **`AUDIT_COMPLETE`** (`NEXUS-168-AUDIT/runs/audit-v1/REPORT.md`): Tier-4/Tier-3 chain verified (54 recorded parent hashes ok; 3000 grounded, synthetic fill 0); inventoried 124, 128R1/128R3, 144B/145B, 156A, 157A, 152B, 090R1, 166A/166A-4, Tier-4 foundation; `DESIGN_R12_DISCOVERY.md` specifies generator/HRL-Frontier selector/native verifier separation, bounded grounded transfer/paraphrase/unknown-word+evidence_need domain, mandatory baselines/controls (hand-coded schema, selection-only, random/shuffled states, language-only, causal ablations, separate Transformer), separate metrics and non-goals (no hardcoded grammar/switchboard/LLM/hidden solver/semantic veto); all protocol gates true; `capability_result=INVENTORY_ONLY`, provenance `VERIFIED`, promotion `NONE`. |
| `NEXUS-167R12` / `NEXUS-167R12R1` | Bounded R12 discovery pilot: generator / HRL Frontier selector / public-state verifier; transfer + paraphrase + unknown-word active evidence loop; mandatory controls/ablations | **R12 failed at HRL import path** (`ModuleNotFoundError: synth120`; preserved); **R12R1 `R12_BOUNDED_DISCOVERY_PASSED`** (`NEXUS-167R12R1/runs/r12-discovery-r1-v1/REPORT.md`): 61 recorded parent hashes ok; frozen L/W/P/C/S/R10/R11 Tier1-4 retained, artifacts unchanged; HRL Frontier frozen CPU 12 main calls/76 total, config/hashes unchanged; generic generator enumerated 120 primary + 360 paraphrase role-position hypotheses, proposals 1/1, verified 1/1; 3 schemas; fresh 52-query exams all 1.0 (main 12/12, paraphrase 16/16, unknown-before 4/4, unknown-after 8/8, unknown-still 4/4, after-restore 4/4, insufficient 4/4); conflict/retraction/restore/insufficient protocol all true; cold reload verified; controls hand-coded 1.0, selection-only fixed-list 1.0, random/shuffled 0 commits, language-only 0 invented events/28 abstained, all four role ablations 0.0, remove-all experience 0.0 (remove-one 1.0 redundant), evidence ablation 0.0; all protocol gates true; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. Saturated pilot: harder independent tests needed before any stronger discovery claim. |
| `NEXUS-169-AUDIT` | Read-only audit/design for harder independent R169 evaluation + matched separate Transformer comparison | **`AUDIT_COMPLETE`** (`NEXUS-169-AUDIT/runs/audit-v1/REPORT.md`): R12R1/Tier4/Tier3/audit168/failed-R12 preserved/verified (63 recorded parent hashes ok); R12 saturation documented; sources/references inventoried (R12R1, Tier4, evidence157a, 164B/166B summaries entries, SVAMP/ASDiv/MAWPS license/paths, exposed-50, tire0011); `DESIGN_R169_HARDER_EVAL.md` proposes harder independent R169 (held-out compositional/systematicity, ambiguity/context, multi-step/counterfactual, multiple unknown-word/noisy evidence, noise/distractor/insufficiency, separate matched real-language arm with sealed official GSM8K) + mandatory controls/baselines/ablations/sealed exam/saturation stop criterion; all protocol gates true; `capability_result=INVENTORY_ONLY`, provenance `VERIFIED`, promotion `NONE`. |
| `NEXUS-169A` | R169-A harder native synthetic independent exam over frozen R12R1 runtime: held-out combinations, multi-event, ambiguity/context, counterfactual update/restore, multiple unknown forms/new construction, false-accept guards | **`R169A_HARD_EXAM_COMPLETED`** (`NEXUS-169A/runs/r169a-hard-native-v1/REPORT.md`): 64 fresh sealed-gold items; protocol gates all true (R12R1/Tier4/audit169/chain verified, 63 parent hashes; HRL frozen CPU 12 main calls; L/W/P/C/S/R10/R11 Tier1-4 + R12R1 retained bit-identically; frozen hashes unchanged; controls/ablations pass; cold reload predicted equal; lineage/core/checkpoints/native-access/retention true); honest capability spread: overall 32/64=0.50, false accepts 8; H1 heldout combinations 12/12, H2 multi-event 0/8, H3 ambiguity/context 4/12 (conflict retained old commitment → 4 false accepts), H4 counterfactual update/restore 4/8 (same-surface remapping unsupported), H5 unknown acquisition 8/12 (length-7 passive unsupported), H6 false-accept guards 4/12 (invalid-slot false accepts 4, distractors abstain 4); category mastery only H1, overall mastery false; `capability_result=PARTIAL`, provenance `VERIFIED`, promotion `NONE`. Not a code failure; real capabilities gap of frozen R12R1. R169-B real-language matched Transformer arm not run. |
| `NEXUS-169B` | R169-B matched real-language comparison on frozen ASDiv/MAWPS salt=NEXUS-158A dev/sealed + SVAMP observed + exposed-50; historical Transformer 164B/166B and native 167R2 rows read-only; current validated native chain raw-language interface check; structured evidence reference | **`R169B_REAL_LANGUAGE_COMPARISON_COMPLETE`** (`NEXUS-169B/runs/r169b-real-language-v1/REPORT.md`): protocol gates all true, provenance `VERIFIED`, promotion `NONE`; `capability_result=FAIL` for current validated native chain on raw real-language scope (no validated question→answer interface → honest unsupported/abstain 0/N). Matched results: 164B dev ext/e2e 66.09/60.52%, sealed 60.15/51.29%, SVAMP 10.70%, exposed50 0%; 166B dev 67.38/61.80%, sealed 58.30/55.72%, SVAMP 10.30%, exposed50 0%; historical native 167R2 dev 60.09/24.89%, sealed 57.93/20.66%, SVAMP 5.10%, exposed50 0%. Deltas e2e: 166B vs 164B dev +1.29pp/sealed +4.43pp/SVAMP −0.40pp; 167R2 vs 164B dev −35.62pp/sealed −30.63pp/SVAMP −5.60pp; 167R2 vs 166B dev −36.91pp/sealed −35.06pp/SVAMP −5.20pp. Native structured-evidence ref 163AR1 dev/sealed 100% (233/233, 271/271); gap is raw-language extraction/synonyms/paradigms/composition, not arithmetic/VM. No training/Transformer runtime inference/raw question text; frozen chain + R12R1 retention/integrity true. |

### What was learned / what not to repeat

- **Machine/format failures are useful evidence, not baselines.** Preserve
  166A-3, 167, and 167R1 under their original paths; never overwrite them and
  never cite their failed metrics as capability evidence. The corrected
  successors are `166A-3R1` and `167R2`.
- **Native VM limits matter.** `quant086.plan_for` accepts at most 4 distinct
  inventory groups and up to 5 events; probes above that fail natively even when
  model objective parsing is exact (166A-3 root cause).
- **Structured spec vs raw language gap is real** (163AR1/164B); a new
  architecture must reuse validated components and report evidence provenance,
  not hide language weakness behind protocol gates.
- **166B is an isolated architecture pilot, not proof of staged learning.**
  It violated the requested letters→words→phrases→composed order and Academy
  safe-step/replay rules; its result prompted NEXUS-167/167R2.
- **166A-4 is a copy-initialization internalization, not gradient learning.**
  Token-copy arm worked; raw ConceptMemory-prototype-as-token-embedding arm
  failed (3/38 checks), showing the projection interface matters.
- **167R2 showed staged failures are multi-cause, not only "composed phrases".**
  Stage L letters mastery failed (0.2539 < 0.40); Stage W→P transfer was negative
  vs the no-words control (P 0.6447 vs control 0.6842); Stage C safe-history
  floor computed from a 32-row sample triggered 3 rollbacks and LR collapse
  0.0008→0.0001; full dev calibration threshold 0.970 caused 165/233
  abstentions, dragging end-to-end to 0.249 despite extraction 0.601. Composed
  dev subset was weaker and Stage C mastery failed, but simple-phrase retention
  remained true (0.645→0.618 extraction). Do not retry by simply increasing
  composed training or lowering thresholds: fix letter competence, transfer
  validation, safe-history sample/floor, and confidence calibration first.
- **No promotion, no external LLM, no SVAMP/GSM8K training.** Official GSM8K
  test remains sealed; SVAMP/exposed-50 are observed diagnostics only; ASDiv/
  MAWPS use requires license acknowledgement and no raw third-party question
  text in artifacts.
- **Garbage/experimental branches remain in place for provenance.** Use the
  archive table above and versioned reports to distinguish usable successors
  from failed attempts; do not silently delete or rewrite historical runs.

## Provenance and external evaluation record

- Public fixes:
  - `runs/NEXUS-015H-CURRICULUM-DISCOVERY/formal_memory.json` and
    `notation_map.json`;
  - `runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION/formal_memory.json` and
    `notation_map.json`;
  - `NEXUS-086R1/runs/1797858871160117600/operations.jsonl`;
  - `NEXUS-088/runs/1797871399427487700/transformations.jsonl`.
- The six artifacts were restored to their original CRLF byte representation
  in commit `9f7b6c44`; no historical manifest or checkpoint was modified.
- External repository: <https://github.com/tire0011/tril-nexus-evaluation>.
- External reports preserved for review:
  - Phase 1–5 consolidated evaluation;
  - `TASK1-PROVENANCE-INVESTIGATION.md` (earlier root-cause conclusion,
    subsequently corrected by the independent evaluator after the CRLF/LF
    confirmation);
  - Phase 3 dynamic entity binding and language generalization;
  - Phase 4 incremental concept learning;
  - Phase 5 autonomous competency acquisition;
  - Task 3 integrated Engine verification (initialization/integrity only, not
    behavioral competence).

See `DOCS/docs/EXTERNAL_AUDIT_TIRE0011.md` for the read-only audit summary.

## External reference clone

`external/` is intentionally local-only and gitignored. It is not part of the
public version archive and must not be committed.

## How to archive going forward

- Keep `NEXUS-###` and `runs/` paths stable.
- Record new results in a new version folder and new `runs/` directory.
- Use Git tags/releases for milestone snapshots; do not force-push or rewrite
  history.
- Add new entries to this index when a new validated or failed lineage stage
  is completed.
