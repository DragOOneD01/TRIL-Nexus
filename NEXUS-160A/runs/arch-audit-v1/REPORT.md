# NEXUS-160A — read-only architecture audit (pre-seq2seq line)

Mode: static read-only inventory of source, checkpoint hashes and prior reports; no training, inference, threshold/weight/core change, no GSM8K access, no external LLM.

## Checks

- read_only_static_audit: `True`
- all_targets_present: `True`
- all_expected_symbols_present: `False`
- all_summaries_present: `True`
- checkpoints_and_sidecars_intact: `True`
- direct_frozen_sha_verified: `True`
- factor136_architecture_detected: `True`
- seq2seq_successors_detected: `False`
- cold_exam_100_all_four_arms: `True`
- frozen_chain_136R4_144B_145B_146_consistent: `True`
- loop_gates_true_144B_145B_146: `True`
- no_training_in_144_145_146: `True`
- no_training_or_inference_performed: `True`

## What produced 100%

- `NEXUS-136R4` concept acquisition (4 arms, 2048 updates): cold exam 32/32 objective exact and answer correct = 100% for all four arms.
- Model `Factor136` (`NEXUS-136R3/model136.py`): word-token `TransformerEncoder` + `ConceptMemory` + pointer queries (`_pointer_logits`) + optional `HRLAdapter`; **no TransformerDecoder** and no char->program seq2seq generation.
- Syntactic caveat: it still contains a small transformer encoder, but it is a concept-grounded pointer/memory architecture on a small formal-inventory curriculum, not the 149+ CharMathSeq2Seq.

## Timeline (verified in repo)

- **136R4**: 100% cold exam across concept_first/direct x frozen/trainable arms; `direct-frozen/step-2048.pt` SHA `32540e9f0e7ecb7336644cf808f3e90da38074f4f25f7576941a985d3c4b5ea9`.
- **144B**: diagnostic autonomous hypothesis loop using the same frozen direct-frozen checkpoint + HRL contract planner + FrozenFrontierEngine + lexical memory + cold reload; no training (`training_updates=0`), gates all true; evidence queries 1/2 (retracted refused, retained answered correctly), memory aliases 3/3 before/after reload.
- **145B-R1 / 146R2**: PASS/VERIFIED on semantic-category and unseen-surface/phrasing probes, same frozen direct-frozen checkpoint + HRL/VM; no training.
- **149C / 149FR1 / 150 / 151**: switched to `CharMathSeq2Seq` (TransformerEncoder+Decoder char/token->program); 151 got 1 correct / 29 wrong / 20 abstain on GSM8K diagnostic; 151A audit showed historical HRL/Frontier/binding/memory/epistemic were not in the answer path.
- **152A–159A**: René review, evidence graphs, hybrid synthesis, real-corpus seq2seq training; 158A/159A plateau ~67–70% dev, 97–98% train exact, ~12% SVAMP exact. None of these restored 136R4/144B/145B/146 components.

## Architecture comparison

- Factor136 components: `{'file': 'NEXUS-136R3/model136.py', 'hits': ['ConceptMemory', 'HRLAdapter', '_pointer_logits', 'forward_batch', 'TransformerEncoderLayer'], 'has_transformer_encoder': True, 'has_transformer_decoder': False, 'has_concept_memory': True, 'has_hrl_adapter': True, 'has_pointer_queries': True}`
- Historical components present: `['NEXUS-078/native.py', 'NEXUS-079/address.py', 'NEXUS-080-C-R2/cognition.py', 'NEXUS-086R1/native086.py', 'NEXUS-086R1/quant086.py', 'NEXUS-090R1/access090r1.py', 'NEXUS-090R3/runtime090r3.py', 'NEXUS-147B-1/evidence_planning147b.py', 'NEXUS-149D/active_abstention149d.py', 'NEXUS-150/planner150.py', 'NEXUS-151/quantities151.py', 'NEXUS-151/slot_runtime151.py']`
- 136R4 checkpoint sidecars intact: `True`; direct-frozen SHA verified: `True`
- 144B/145B/146 frozen chain consistent: `True`; loop gates all true: `True`

## Verified module inventory

| File | Role | SHA-256 (short) | Missing symbols |
|---|---|---|---|
| `NEXUS-136R3/model136.py` | pre-seq2seq concept-grounded Factor136 model definitions | `02aca0cb54c2` | — |
| `NEXUS-136R4/model136.py` | 136R4 pooling-fixed Factor136 model | `bd129bf35949` | — |
| `NEXUS-136R4/run.py` | 136R4 training/cold-exam owner runner | `fade7ba9dfb4` | — |
| `NEXUS-136/train136.py` | 136 concept acquisition trainer | `7fa5adf981f0` | — |
| `NEXUS-136/exam136.py` | 136 cold exam | `b23dffca657e` | — |
| `NEXUS-136/lessons136.py` | 136 concept curriculum lessons | `ed7586020f3d` | — |
| `NEXUS-136R1/corpus136.py` | 136R1 formal-inventory corpus | `0cfb01b643e8` | — |
| `NEXUS-144B/harness144b.py` | autonomous hypothesis loop: retrieval/HRL/native verify/selection | `405b0b2d9d5a` | — |
| `NEXUS-144B/probes144b.py` | 144B streams/evidence/memory probes | `bf24642b3195` | — |
| `NEXUS-145B-R1/probes145b.py` | 145B semantic-category streams/probes | `d35c034beaea` | — |
| `NEXUS-146R2/language146r2.py` | 146R2 natural-phrasing evidence parser/loop helper | `bce55bf26d72` | — |
| `NEXUS-146R2/probes146r2.py` | 146R2 unseen-surface/unseen-phrasing probes | `7848c37bd44a` | — |
| `nexus021r1.py` | HRL contract composer/graph | `551d77208c0f` | CATALOG |
| `nexus039_frontier_core.py` | frozen HRL Frontier engine | `895ef8dbf611` | — |
| `NEXUS-078/native.py` | native Engine/acquisition entry | `b0c00077f84f` | — |
| `NEXUS-079/address.py` | associative address index/addressing | `0e80a412e6ab` | — |
| `NEXUS-080-C-R2/cognition.py` | native cognitive binding/plan validation | `aca7a14a6711` | — |
| `NEXUS-086R1/quant086.py` | quantitative/role extraction proposals | `bbceff626899` | — |
| `NEXUS-086R1/native086.py` | native quantitative runtime | `9656bc96328b` | — |
| `NEXUS-090R1/access090r1.py` | permanent access/reinterpretation runtime | `930427d5834c` | — |
| `NEXUS-090R3/runtime090r3.py` | reinterpretation/dialogue runtime | `142fb6d5dc77` | — |
| `NEXUS-147B-1/evidence_planning147b.py` | evidence-need planning | `d074c82a1803` | — |
| `NEXUS-149D/active_abstention149d.py` | active abstention schema | `f6b856c82f28` | — |
| `NEXUS-150/planner150.py` | stepwise planner/rollback/recovery | `8a9a1c04cb88` | — |
| `NEXUS-151/quantities151.py` | slot/quantity extraction/binding | `59ec342fe791` | — |
| `NEXUS-151/slot_runtime151.py` | slot structural verifier/execution | `6764557f8610` | — |

## Successor seq2seq files compared

| File | Present | Encoder | Decoder | ConceptMemory | HRLAdapter |
|---|---:|---:|---:|---:|---:|
| `NEXUS-149C/math_model149c.py` | True | False | False | False | False |
| `NEXUS-149FR1/charmodel149fr1.py` | True | False | False | False | False |
| `NEXUS-150/charmodel150.py` | True | False | False | False | False |
| `NEXUS-151/slotmodel151.py` | True | False | False | False | False |
| `NEXUS-155A/tokenmodel155a.py` | True | False | False | False | False |
| `NEXUS-158A/run.py` | True | False | False | False | False |
| `NEXUS-159A/run.py` | True | False | False | False | False |
| `NEXUS-159A/model159a.py` | True | False | False | False | False |

## Integration plan (summary)

- Do not resume 158A/159A seq2seq training; recover 136R4 concept-memory/pointer + 144B/145B/146 HRL/native loop as the math cognitive architecture.
- Phase 1: map math roles (quantity/initial/change/group/remainder/goal/operation) to concept-memory pointer queries; inputs remain transparent extracted quantities + real-language curriculum, not char-to-program decoder.
- Phase 2: HRL contract planner + FrozenFrontierEngine schedule proposal -> native verification -> selection/reconcile; native VM/stepwise planner executes and verifies; active abstention with evidence_need; lexical/memory journal cold reload.
- Phase 3: bounded math curriculum (formal/structured specs first, then real teacher-language surfaces from approved ASDiv/MAWPS train; SVAMP observed regression only; GSM8K test sealed) with separate capability/provenance reporting.
- Explicit risks from 144A/152A: 144B hypothesis enumeration still external Python harness, Frontier capped at 16 nodes and BFS-dominated on reachability, lexical memory currently JSON harness journal; these must be measured, not claimed as native autonomy.

## Limits

- 136R4 100% is on synthetic formal-inventory cold exam, not SVAMP/GSM8K; no claim of direct transfer.
- This run is read-only audit/design only; no training, inference or promotion; `promotion = NONE`.
