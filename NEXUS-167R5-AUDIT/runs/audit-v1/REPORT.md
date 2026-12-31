# NEXUS-167R5-AUDIT — AUDIT_PARTIAL

Production promotion — none. Read-only audit only; no training, inference, new architecture or downstream Stage W/P/C.

protocol_gates_all_true — `False`
capability_result — `INVENTORY_ONLY`
provenance_status — `UNKNOWN`
promotion — `NONE`.

## Audit verdict

- direct 166A->character reuse established: `False`
- reason: 166A probes are lexical surface words; 136 ConceptMemory has no letter-like concepts; binding140 expects a known model target/alias and calibration; native VM verifies inventory quantities, not spelling; 166A-4 internalizes vocabulary rows but has no character encoder.
- concept vocabulary: `14` concepts, letter-like concepts `0`
- 166A-1 character/letter probes present: `False`
- native VM orthographic verifier present: `False`
- binding140 position binding present: `False`
- 166A-4 character encoder present: `False`
- R3/R4 concept memory / verify-repair exams present: `False` / `False` / `False`

## Completed-line summaries read (no raw text)

| summary | status | capability | provenance | promotion | gates |
|---|---|---|---|---|---:|
| `NEXUS-166A/runs/arch-audit-v1/summary.json` | `None` | `None` | `None` | `NONE` | `None` |
| `NEXUS-166A-1/runs/grounding-v1/summary.json` | `NATIVE_LANGUAGE_GROUNDING_PILOT` | `PARTIAL` | `VERIFIED` | `NONE` | `True` |
| `NEXUS-166A-2/runs/grounding-stage46-v1/summary.json` | `NATIVE_LANGUAGE_GROUNDING_STAGE46` | `PARTIAL` | `VERIFIED` | `NONE` | `True` |
| `NEXUS-166A-3/runs/grounding-generalization-v1/summary.json` | `PARTIAL_OR_FAILED` | `PARTIAL` | `UNKNOWN` | `NONE` | `False` |
| `NEXUS-166A-3R1/runs/grounding-generalization-r1-v1/summary.json` | `NATIVE_LANGUAGE_GROUNDING_GENERALIZATION` | `PARTIAL` | `VERIFIED` | `NONE` | `True` |
| `NEXUS-166A-4/runs/conceptmemory-internalization-v1/summary.json` | `NATIVE_LANGUAGE_GROUNDING_CONCEPTMEMORY_INTERNALIZED` | `PARTIAL` | `VERIFIED` | `NONE` | `True` |
| `NEXUS-166B/runs/conceptmemory-real-v1/summary.json` | `REAL_LANGUAGE_CONCEPTMEMORY_PILOT_COMPLETE` | `PARTIAL` | `VERIFIED` | `NONE` | `True` |
| `NEXUS-167R1/runs/staged-real-r1-v1/summary.json` | `FAIL` | `FAIL` | `UNKNOWN` | `NONE` | `None` |
| `NEXUS-167R2/runs/staged-real-r2-v1/summary.json` | `PARTIAL_OR_FAILED` | `PARTIAL` | `UNKNOWN` | `NONE` | `False` |
| `NEXUS-167R3R2/runs/stage-l-diagnostic-r2-v1/summary.json` | `STAGE_L_MASTERY_NOT_REACHED_DIAGNOSTIC_COMPLETE` | `FAIL` | `VERIFIED` | `NONE` | `True` |

## Feasibility by orthographic competency

| competency | direct reuse? | verdict | reusable | missing |
|---|---|---|---|---|
| L1 letter identity/discrimination | `False` | NO_DIRECT_PATH_FOUND_AS_IS | journal/conflict/retraction schema pattern, cold-reload pattern, ablation pattern | character/letter concept targets in ConceptMemory, explicit letter-form identity data/equivalence, proof that 166A binding works on single-character surfaces |
| L2 position/order binding | `False` | PATTERN_REUSE_ONLY; ADAPTER_OR_NEW_EVIDENCE_REQUIRED | typed slot binding idea, HRL planner scheduling pattern, association persistence | positional character slots as typed records, binding verification on character sequences, independent position/order exam |
| L3 composition/order discrimination | `False` | NO_NATIVE_ORTHOGRAPHIC_VERIFIER_WITHOUT_NEW_ORACLE | compositional probe style, contrast/negative probe style, causal lesion style | string-sequence semantics/verifier, ordered sequence composition target, novel sequence exam separated from real words |
| L4 orthographic memory/reconstruction | `False` | MEMORY_PATTERN_REUSABLE; NEW EVIDENCE-SUFFICIENCY DESIGN NEEDED | persistent journal + cold reload, retract/rollback + causal ablation, Academy-style replay/safe-step pattern | separation of memorized reconstruction vs masked-letter prediction under ambiguity, evidence-sufficient reconstruction and verify/repair exams, mastery thresholds declared independently of 0.40 masked benchmark |

## Independent exam design (proposed; floors need owner approval)

- **L1_letter_identity_discrimination** — letter identity and form discrimination: Present letter forms/symbols and same/different or identity queries over the controlled alphabet; include upper/lower or equivalent-form pairs only if an explicit form map is declared. Metrics `['identity_accuracy', 'discrimination_accuracy', 'false_accept_rate']`; proposed floor `0.95`; threshold status `proposed; owner must approve before first run`
- **L2_position_binding** — letter-to-position binding and order: Given a sequence and a letter, identify its position(s); or given sequence and position, identify the letter. Include repeated letters, unseen sequences and real-word heldout sequences. Metrics `['binding_exact', 'order_exact', 'abstention_on_ambiguity']`; proposed floor `0.9`; threshold status `proposed; owner must approve before first run`
- **L3_composition_order_discrimination** — sequence composition and order discrimination: Construct/copy/reverse/rotate/permutation outputs; discriminate CAT vs ACT/TAC/ATC and novel sequences with same letters; no requirement that sequence be a word. Metrics `['compose_exact', 'order_discrimination_accuracy', 'false_accept_rate']`; proposed floor `0.9`; threshold status `proposed; owner must approve before first run`
- **L4_orthographic_memory_reconstruction** — orthographic memory, evidence-sufficient reconstruction, verify/repair: (a) recall previously taught sequences after cold reload; (b) reconstruct only with sufficient evidence (explicit candidate set/cue); (c) detect and repair corruption when evidence suffices; otherwise abstain. Masked-character benchmark remains a separate historical diagnostic. Metrics `['memory_recall_exact', 'reconstruction_exact', 'repair_exact', 'false_accept_rate', 'abstention_on_insufficient_evidence']`; proposed floor `0.9`; threshold status `proposed; owner must approve before first run`
- **MASKED_CHARACTER_HISTORICAL_BENCHMARK** — joint orthographic prediction under ambiguity (diagnostic): Keep 167R3/R4 all-position single-mask benchmark and threshold 0.40 for historical comparison; never use it as the sole proof of learned letters or as the only Stage-L gate. Metrics `['stable_all_position_accuracy', 'CI95', 'strata']`; proposed floor `0.4`; threshold status `fixed historical threshold 0.40 (unchanged)`

## Policy retained

- masked-character benchmark keeps historical threshold `0.40`; it is a joint prediction-under-ambiguity diagnostic, not sole proof of letter mastery;
- no Stage W/P/C; no threshold relaxation; no new LetterConceptMemory/encoder architecture implemented before this audit;
- no raw third-party text read/stored; no LLM/Colab/cloud; official GSM8K untouched; promotion NONE.

## Checks

- selfcheck: `True`
- required_files_present: `True`
- expected_symbols_present: `False`
- source_summaries_present: `True`
- checkpoint_anchors_intact: `True`
- no_training_or_inference: `True`
- no_network_or_external_llm: `True`
- no_raw_third_party_text_read: `True`
- no_new_architecture_implemented: `True`
- masked_benchmark_kept_at_0_40: `True`
- downstream_stages_not_run: `True`
- no_promotion: `True`

## Owner decision required before next version

- approve or amend independent L1-L4 + verify/repair exam specs and their proposed floors
- decide whether to reuse binding/journal/HRL patterns through a minimal adapter or provide an explicit letter-concept target space
- define native/explicit orthographic verifier boundaries before any training; no fake semantic authority
- keep masked-character benchmark 0.40 historical and not sole gate

## Missing symbols

- `{'file': 'NEXUS-167R2/curriculum167.py', 'missing': ['concept_vector', 'stage_subsets', 'word_type_split']}`
