# NEXUS-142 Step A — read-only inventory and NEXUS-141 attribution audit

- Reuses: `NEXUS-141/inventory141.py -> NEXUS-140 -> NEXUS-139` read-only
- All components present: `True`
- All interface markers found: `True`
- All 16 NEXUS-136R4 checkpoint sidecars unchanged: `True`

## Competence audit

### represented_action_concepts

- **model_parent**: NEXUS-136R4/direct-frozen (NEXUS-136R1 corpus definitions)
- **action_concepts**: ['act:current', 'act:initial', 'act:add', 'act:sub']
- **transitive_action_surfaces**: ['gets', 'receives', 'loses', 'eats']
- **note**: Only quantity-increasing (add: gets/receives) and quantity-decreasing (sub: loses/eats) effects are represented. No native commercial payment/buying/finding concept is present in this model.

### separated_relation_contract

- **source**: NEXUS-132/133 lineage (read-only, not integrated here)
- **relations**: ['ownership', 'keeping', 'contact', 'holding', 'containment', 'storage', 'housing', 'enclosure']
- **note**: Fine-grained possession/containment relations exist in a separate experimental contract lineage but are not integrated into the NEXUS-136R4 direct-frozen model or this induction harness.

### hypotheses_not_mutually_exclusive

- **policy**: Compatible surfaces are retained as an overlapping candidate set; they are not forced into a mutually exclusive choice. Effect class resolves only when all compatible hypotheses agree.

### key_limitation

- Illustrative hypotheses such as buy/find/pay are not represented by the current native model; NEXUS-142 can only test progressive differentiation over the existing action lexicon/effect classes.

## NEXUS-141 attribution audit

- **nexus141_source**: NEXUS-141/induce141.py
- **hypothesis_space_source**: KNOWN_ACTION_SURFACES from frozen NEXUS-136R1/corpus136.py ACTION_BY_WORD (act:add/act:sub)
- **hypothesis_enumeration_owner**: external_python_loop_in_induce141.py
- **native_role_in_141**: frozen model parses substituted utterances; core.try_native / native VM executes and verifies candidate objectives against observations
- **native_hrl_did_hypothesis_enumeration_in_141**: False
- **available_hrl_planner**: nexus021r1.graph + native core composer.paths (contract dependency planning used by NEXUS-078/090/142)
- **nexus142_hrl_planned_arm_role**: schedules probe_candidates -> reconcile_hypotheses -> finalize_stage through frozen HRL composer; hypothesis enumeration/update logic remains external capability code
- **evidence_status**: NEXUS-141/142 observations are structured independent evidence (initial world + action utterance + observed final quantity); autonomous extraction from unconstrained natural conversation is NOT demonstrated.

## Components

| ID | Path | Present | Markers OK | SHA-256 |
|---|---|---:|---:|---|
| direct_frozen_model | `NEXUS-136R4/model136.py` | True | True | `bd129bf35949ef41` |
| model_base | `NEXUS-136R3/model136.py` | True | True | `02aca0cb54c24993` |
| training_helpers | `NEXUS-136/train136.py` | True | True | `7fa5adf981f05b30` |
| corpus_definitions | `NEXUS-136R1/corpus136.py` | True | True | `0cfb01b643e8c9b6` |
| grounded_acquisition_engine | `NEXUS-078/native.py` | True | True | `b0c00077f84fee7a` |
| hrl_access | `NEXUS-090R1/access090r1.py` | True | True | `930427d5834c5f8a` |
| native_access_gates | `NEXUS-090R1/gates090r1.py` | True | True | `9f1c738dbb354260` |
| hrl_runtime | `NEXUS-090R3/runtime090r3.py` | True | True | `142fb6d5dc77719d` |
| hrl_composer | `nexus021r1.py` | True | True | `551d77208c0f7b04` |
| formal_vm_ir | `nexus015ir3.py` | True | True | `caea91d717c06e4e` |
| formal_vm_alt | `nexus015g.py` | True | True | `d1648daa6f7d62cb` |
| epistemic_module | `nexus012r6.py` | True | True | `a2c3efe9226270b8` |
| memory_module | `nexus010.py` | True | True | `99b4b64c12d5778a` |
| reconsideration | `nexus076r2.py` | True | True | `a9a8b653e768c30f` |
| academy_context | `nexus076_e1.py` | True | True | `461fcb23874777a6` |
| synthesis_library | `NEXUS-120/synth120.py` | True | True | `1db8703a6abf804c` |
| acquisition_order_experiment | `NEXUS-121/run.py` | True | True | `b5ea6cc25fc78cb8` |
| whole_root_library_experiment | `NEXUS-122/run.py` | True | True | `f83ea34abbafb8f4` |
| public_web_evidence | `nexus046_public_web.py` | True | True | `2dd45fb427ee0f6a` |
| safe_search_helpers | `nexus045_safe_search.py` | True | True | `65e42771a6bd723f` |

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

