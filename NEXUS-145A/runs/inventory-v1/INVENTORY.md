# NEXUS-145A — read-only inventory for semantic-category discovery

- Version: `NEXUS-145A`
- Mode: read-only inventory + design input for category discovery; no inference/training/network
- All components present: `True`
- All interface markers found: `True`
- All 16 NEXUS-136R4 checkpoint sidecars unchanged: `True`
- Component count: `31`

## Category audit

| Category | Direct-frozen represented | Proposer | Native verifier | Gap |
|---|---:|---|---|---|
| attribute | True | model attribute head / observation-world attribute values (NEXUS-144B, role supplied) | yes (attribute query objective on world counts) | role was supplied by harness; no automatic category selection |
| object/item | True | model item head / observation-world item values (NEXUS-144B, role supplied) | yes (item query objective on world counts) | role was supplied by harness; no automatic category selection |
| action | True | model action head / consequence induction (NEXUS-141/142/143) | yes (add/sub transition on initial world) | action role/effect hypothesis space externally bounded; no category discovery |
| relation | False | separate NEXUS-132 contract-v3 model only; not integrated into direct-frozen | no in current direct-frozen/NEXUS-144B pipeline | relation category cannot be verified by current native path; must remain UNKNOWN/abstain if proposed |
| unknown_concept | False | none (residual category for no-supported-category) | no | no open-ended concept induction; abstention required when no supported category explains evidence |

## Cognitive flow map (category discovery)

| Stage | Existing mechanisms | Current capability | Gap |
|---|---|---|---|
| Unknown surface -> candidate semantic categories (`category_hypotheses`) | `direct_frozen_model`, `model_role_heads`, `corpus_definitions`, `binding139`, `binding140`, `dynamic_entity_binding`, `semantic_addressing`, `episodic_memory`, `cartography` | model has role heads for action/item/attribute and lexical association; binding/memory/cartography can retrieve contextual cues and diagnostics | NEXUS-144B received role from harness; candidate category generation across {attribute,item,action,relation,unknown} is not implemented; no specialized classifier is intended |
| Retrieve relevant knowledge per category (`retrieve_knowledge`) | `binding139`, `binding140`, `semantic_addressing`, `episodic_memory`, `cartography`, `corpus_definitions` | observation-world retrieval of attribute/item values and explicit-definition alias retrieval work for a supplied role/category | retrieval must be attempted per candidate category without a supplied role; relation knowledge not represented in direct-frozen |
| Formulate hypotheses and verify natively (`formulate_verify`) | `hrl_composer`, `loop144b`, `progressive142`, `progressive143`, `formal_vm_g`, `formal_vm_ir3`, `epistemic012r6` | native VM verifies candidate objectives; progressive evidence narrows/retracts; HRL planner schedules operations | verification strategies per category must be selected without role input; relation/unknown categories need explicit unsupported/abstain handling |
| HRL Frontier selection / reconcile (`select_reconcile`) | `frontier_core`, `frontier_selector`, `local_relational128`, `selector128r1`, `hrl_composer` | frozen HRL Frontier candidate-local selection reproduces external full-goal selection on 20 stages and 144B 6 stages | candidate category graph construction and relation edges remain harness-provided; causal audit of graph encoding deferred |
| Persistent memory / cold reload (`memory`) | `episodic_memory`, `grounded_engine`, `semantic_addressing`, `binding139`, `binding140`, `loop144b` | isolated lexical/progressive journals persist aliases and hypotheses across cold reload | recent journals are harness JSON, not unified with native 010/078 memory; no policy for storing category hypotheses |

## Component inventory

| ID | Category | Path | Present | Markers OK | SHA-256 | Role |
|---|---|---|---:|---:|---|---|
| `direct_frozen_model` | language_model | `NEXUS-136R4/model136.py` | True | True | `bd129bf35949ef41` | frozen concept-grounded model (Factor136 pooling) |
| `model_role_heads` | language_model | `NEXUS-136R3/model136.py` | True | True | `02aca0cb54c24993` | action/item/attribute heads, owner/quantity pointers, lexical association, top_candidates/analyse_text |
| `training_helpers` | language_model | `NEXUS-136/train136.py` | True | True | `7fa5adf981f05b30` | restore/select_objective/_native_evaluate |
| `corpus_definitions` | language_model | `NEXUS-136R1/corpus136.py` | True | True | `0cfb01b643e8c9b6` | frozen object/attribute/action/target concept-surface lexicons |
| `binding139` | binding_memory | `NEXUS-139/binding139.py` | True | True | `0b5b657c50cafc6b` | contextual lexical alias binding and transitive resolution (no semantic category label) |
| `binding140` | binding_memory | `NEXUS-140/binding140.py` | True | True | `42e49e286afb7b1e` | means-anchored bindings, multi-definition, conflict/fail-closed; no category discovery |
| `dynamic_entity_binding` | binding_memory | `NEXUS-118R1/run.py` | True | True | `173d7cbcd0cac1bc` | dynamic entity binding with OOV predicate preservation via structural mask |
| `semantic_addressing` | binding_memory | `NEXUS-079/address.py` | True | True | `0e80a412e6ab79d8` | associative cue addressing/retrieval over 010/078 verified records |
| `episodic_memory` | binding_memory | `nexus010.py` | True | True | `99b4b64c12d5778a` | episodic Record/Journal/Index content-addressed memory and cues |
| `grounded_engine` | binding_memory | `NEXUS-078/native.py` | True | True | `b0c00077f84fee7a` | frozen Engine acquire/apply/recall/investigate/trial, scoped journal, abstention |
| `cartography` | cartography | `NEXUS-083R2-B/cartography.py` | True | True | `2e6b69c068bd220c` | native paired displacement/rectangle/context geometry diagnostics (not category generator) |
| `geometry019` | cartography | `nexus019r1.py` | True | True | `556c007ea5ae65b7` | geometry encoding used by cartography diagnostics |
| `hrl_composer` | hrl_relational | `nexus021r1.py` | True | True | `551d77208c0f7b04` | contract graph + composer paths over cognitive operations |
| `frontier_selector` | hrl_relational | `NEXUS-126/frontier126.py` | True | True | `1b60320fe04f17d8` | FrontierEvidenceSelector wrapping frozen FrozenFrontierEngine |
| `local_relational128` | hrl_relational | `NEXUS-128/relational128.py` | True | True | `8386461331cf8b7b` | candidate-local anchor/goal/relation selection via frozen HRL Frontier |
| `frontier_core` | hrl_relational | `nexus039_frontier_core.py` | True | True | `895ef8dbf611653c` | frozen FrozenFrontierEngine (R7/R006 reachability) and SYMS |
| `selector128r1` | hrl_relational | `NEXUS-128R1/selector128r1.py` | True | True | `34b62f226dbfe6ff` | candidate-local HRL selection readout over progressive evidence |
| `relation_model132` | hrl_relational | `NEXUS-132/model132.py` | True | True | `8f2e9534afdd7602` | separate Semantic Contract v3 fine-relation transducer (not integrated with direct-frozen) |
| `relation_probes132` | hrl_relational | `NEXUS-132/probes132.py` | True | True | `872d0955b0f5e1f7` | contract v3 relation contrast probes (separate lineage) |
| `consequence141` | evidence_logic | `NEXUS-141/induce141.py` | True | True | `9443f01e8e4c0b64` | consequence-based action-effect induction and journal entries |
| `progressive142` | evidence_logic | `NEXUS-142/progressive142.py` | True | True | `911ce72640172228` | progressive cumulative reconcile/retraction and HRL-planned operations |
| `progressive143` | evidence_logic | `NEXUS-143/induce143.py` | True | True | `342e6334a07cb769` | role-aware progressive differentiation (role still supplied by stream) |
| `loop144b` | evidence_logic | `NEXUS-144B/harness144b.py` | True | True | `405b0b2d9d5a8fc9` | retrieval-driven candidate loop + memory acquisition + HRL selection (role supplied by harness) |
| `formal_vm_g` | native_substrate | `nexus015g.py` | True | True | `d1648daa6f7d62cb` | native formal VM execution/verification |
| `formal_vm_ir3` | native_substrate | `nexus015ir3.py` | True | True | `caea91d717c06e4e` | native formal IR/VM execution foundation |
| `epistemic012r6` | native_substrate | `nexus012r6.py` | True | True | `a2c3efe9226270b8` | epistemic allowed/consensus/choose/abstention primitives |
| `hrl_access090r1` | native_substrate | `NEXUS-090R1/access090r1.py` | True | True | `930427d5834c5f8a` | HRL/Frontier evidence access and revisable linguistic hypotheses |
| `native_access_gates` | native_substrate | `NEXUS-090R1/gates090r1.py` | True | True | `9f1c738dbb354260` | eleven native access regressions with linguistic-boundary faults only |
| `runtime090r3` | native_substrate | `NEXUS-090R3/runtime090r3.py` | True | True | `142fb6d5dc77719d` | compositional lexical evidence + transactional Frontier verification |
| `report144a` | reports | `NEXUS-144A/runs/inventory-v1/REPORT.md` | True | True | `3dfd801a91725281` | inventory of 42 mechanisms and cognitive-flow gaps |
| `report144b` | reports | `NEXUS-144B/runs/loop-v1/REPORT.md` | True | True | `3240e2fadeb39c60` | bounded loop result: retrieval-driven candidates, HRL planner/Frontier, memory/cold reload |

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

