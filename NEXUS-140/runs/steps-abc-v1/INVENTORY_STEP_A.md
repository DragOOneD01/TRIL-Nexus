# NEXUS-140 Step A — read-only component inventory

- Reuses: `NEXUS-139/inventory139.py` read-only
- Fit dir: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136R4\runs\concept-acquisition-v1`
- All components present: `True`
- All interface markers found: `True`
- All 16 NEXUS-136R4 checkpoint sidecars unchanged: `True`
- Direct-frozen step-2048 unchanged: `True`

## Components

| ID | Path | Present | Markers OK | SHA-256 | Role |
|---|---|---:|---:|---|---|
| direct_frozen_model | `NEXUS-136R4/model136.py` | True | True | `bd129bf35949ef41` | winning concept-grounded Transformer + concept memory + lexical association + copy pointers (read-only) |
| model_base | `NEXUS-136R3/model136.py` | True | True | `02aca0cb54c24993` | base concept-grounded model definitions reused read-only by NEXUS-136R4 |
| training_helpers | `NEXUS-136/train136.py` | True | True | `7fa5adf981f05b30` | checkpoint restore, frozen objective selection, native trial evaluation helpers |
| corpus_definitions | `NEXUS-136R1/corpus136.py` | True | True | `0cfb01b643e8c9b6` | seen concepts/templates and held-out object-attribute composition definitions |
| grounded_acquisition_engine | `NEXUS-078/native.py` | True | True | `b0c00077f84fee7a` | frozen Engine acquire/apply/recall/investigate/trial with isolated journal and abstention |
| hrl_access | `NEXUS-090R1/access090r1.py` | True | True | `930427d5834c5f8a` | HRL/Frontier evidence access and revisable linguistic hypotheses |
| native_access_gates | `NEXUS-090R1/gates090r1.py` | True | True | `9f1c738dbb354260` | eleven permanent native access regressions with linguistic-boundary faults only |
| hrl_runtime | `NEXUS-090R3/runtime090r3.py` | True | True | `142fb6d5dc77719d` | compositional lexical evidence and transactional Frontier verification |
| hrl_composer | `nexus021r1.py` | True | True | `551d77208c0f7b04` | native HRL graph/composer over cognitive operations |
| formal_vm_ir | `nexus015ir3.py` | True | True | `caea91d717c06e4e` | native formal VM/IR execution and verification foundation |
| formal_vm_alt | `nexus015g.py` | True | True | `d1648daa6f7d62cb` | native formal VM used by NEXUS-120 bounded synthesis (no Python answer oracle) |
| epistemic_module | `nexus012r6.py` | True | True | `a2c3efe9226270b8` | epistemic scoring, consensus and abstention primitives |
| memory_module | `nexus010.py` | True | True | `99b4b64c12d5778a` | associative/scoped memory and journal primitives |
| reconsideration | `nexus076r2.py` | True | True | `a9a8b653e768c30f` | frozen reconsideration/verification/rollback helpers |
| academy_context | `nexus076_e1.py` | True | True | `461fcb23874777a6` | Academy contextual observation interface preserved by NEXUS-078 |
| synthesis_library | `NEXUS-120/synth120.py` | True | True | `1db8703a6abf804c` | bounded typed synthesis + procedure library over native formal VM (synthetic, not general synthesis) |
| acquisition_order_experiment | `NEXUS-121/run.py` | True | True | `b5ea6cc25fc78cb8` | acquisition-order experiment with whole-root verified procedure library |
| whole_root_library_experiment | `NEXUS-122/run.py` | True | True | `f83ea34abbafb8f4` | 16-task whole-root procedure-library experiment; not shared-subexpression abstractions |
| public_web_evidence | `nexus046_public_web.py` | True | True | `2dd45fb427ee0f6a` | historical public web evidence provider; not used by NEXUS-139 and not an oracle |
| safe_search_helpers | `nexus045_safe_search.py` | True | True | `65e42771a6bd723f` | safe public URL/provider helpers for historical evidence acquisition |

## Competency map

| Competency | Components | Use in NEXUS-140 |
|---|---|---|
| HRL/Frontier cognitive authority and native execution | hrl_access, native_access_gates, hrl_runtime, hrl_composer, formal_vm_ir | native trial execution/verification of candidate objectives; core.unchanged() gate |
| Verification, error recovery and abstention | grounded_acquisition_engine, epistemic_module, reconsideration, native_access_gates | calibration must execute natively; ambiguous/unresolved candidates are not committed |
| Associative/contextual memory and persistent journals | memory_module, grounded_acquisition_engine, academy_context | isolated NEXUS-139 lexical binding journal, cold-reload persistence |
| Concept-grounded language model on direct-frozen | direct_frozen_model, model_base, training_helpers, corpus_definitions | frozen model parses expanded calibration/held-out utterances; no weight updates |
| Prior bounded library/abstraction research | synthesis_library, acquisition_order_experiment, whole_root_library_experiment | design reference only; NEXUS-139 Step C is a bounded lexical alias library, not DreamCoder-scale synthesis |
| Public evidence acquisition (historical, not oracle) | public_web_evidence, safe_search_helpers | not invoked in NEXUS-139; available for future controlled evidence acquisition with provenance |

## NEXUS-136R4 checkpoints

| Arm | Step | Unchanged | SHA-256 |
|---|---:|---:|---|
| concept_first-frozen | 256 | True | `56840b66cd95a242` |
| concept_first-frozen | 512 | True | `24fa0543d2571bfe` |
| concept_first-frozen | 1024 | True | `5cba7a2a39dc68f5` |
| concept_first-frozen | 2048 | True | `987e0ca0e3509a74` |
| concept_first-trainable | 256 | True | `cc3da68cac10fbac` |
| concept_first-trainable | 512 | True | `3d536b40bd2193a5` |
| concept_first-trainable | 1024 | True | `56ca250b92295e07` |
| concept_first-trainable | 2048 | True | `477dacbd3a08138d` |
| direct-frozen | 256 | True | `7dff7d26c6f94b3b` |
| direct-frozen | 512 | True | `03ad7b26f0e3f1cf` |
| direct-frozen | 1024 | True | `dedefabd2ff875ac` |
| direct-frozen | 2048 | True | `32540e9f0e7ecb73` |
| direct-trainable | 256 | True | `3bb693184eab4205` |
| direct-trainable | 512 | True | `92beec510ad52ee9` |
| direct-trainable | 1024 | True | `23d5b069ab2f931c` |
| direct-trainable | 2048 | True | `d20bf83fc2ea8025` |

