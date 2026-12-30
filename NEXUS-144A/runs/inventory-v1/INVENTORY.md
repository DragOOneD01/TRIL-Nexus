# NEXUS-144A — read-only inventory for autonomous hypothesis generation

- Version: `NEXUS-144A`
- Mode: read-only inventory + design input; no inference/training/network
- All components present: `True`
- All interface markers found: `True`
- All 16 NEXUS-136R4 checkpoint sidecars unchanged: `True`
- Component count: `42`

## Cognitive flow mapping (existing mechanisms vs gaps)

| Stage | Existing components | Current capability | Gap |
|---|---|---|---|
| Unknown observation / language input (`unknown_observation`) | `direct_frozen_model`, `model_base`, `training_helpers`, `corpus_definitions`, `streams142`, `streams143`, `grounded_engine` | frozen direct-frozen model parses substituted queries/action utterances and produces candidate objectives; progressive streams provide structured observations | no integrated extraction from unconstrained natural conversation; current observations are structured worlds + utterances + observed answers/finals |
| Retrieve relevant concepts / lexical anchors (`retrieve_concepts`) | `binding139`, `binding140`, `dynamic_entity_binding`, `semantic_addressing`, `episodic_memory`, `grounded_engine`, `cartography_b`, `geometry019`, `model_base` | contextual lexical binding and alias journals; associative cue retrieval over 010/078 memory; ConceptMemory prototypes; neural cartography displacement/geometry diagnostics | no integrated native retrieval that supplies hypothesis candidates from an unknown observation; current hypothesis spaces are predefined role surface lexicons enumerated by external Python |
| Generate hypotheses via HRL / existing competency mechanisms (`generate_hypotheses`) | `hrl_composer`, `frontier_selector`, `local_relational128`, `frontier_core`, `selector128r1`, `synthesis120`, `library122`, `deferred123`, `discovery124`, `utility125`, `relational127`, `streams142`, `streams143` | frozen HRL contract planner schedules capability operations; NEXUS-125-128 select candidate procedures through HRL Frontier reachability; NEXUS-128R3 reproduces external selection on 20 progressive stages; NEXUS-120-124 synthesize and discover intermediate procedures in bounded VM | hypothesis generation/enumeration in NEXUS-139-143 remains external Python harness code; graph relations in NEXUS-128R3 are built by harness from candidate/observation match evidence; no native hypothesis generator yet |
| Plan verification (`plan_verification`) | `hrl_composer`, `hrl_access090r1`, `grounded_engine`, `formal_vm_g`, `runtime090r3` | NEXUS-078 acquisitions use HRL catalog over recall/predict/investigate/trial/commit; NEXUS-090R1 request_access builds evidence-access contracts; NEXUS-142R2 HRL-planned arm schedules probe -> reconcile -> finalize | no automatic native verification-plan generator for semantic hypotheses drawn from arbitrary retrieval results; current stage plans are fixed by experiment harness |
| Native execution / verification (`native_execute`) | `formal_vm_g`, `formal_vm_ir3`, `grounded_engine`, `epistemic012r6`, `reconsideration076`, `native_access_gates`, `runtime090r3` | native VM executes inventory transitions and verifies candidate objectives; 11 access regressions, retention and core.unchanged() pass | execution works on structured objectives; converting an unknown observation into a complete objective still depends on external hypothesis construction in the recent line |
| Select/reconcile via HRL Frontier (`select_via_hrl_frontier`) | `frontier_core`, `frontier_selector`, `local_relational128`, `selector128r1`, `hrl_composer` | frozen FrozenFrontierEngine R7/R006 predicts reachability; NEXUS-128R3 shows candidate-local graph selection matches external all-match on all 20 progressive stages with 290 Frontier calls and zero new parameters/weights | reproduction != superiority; causal audit needed to test whether HRL discovers relations versus reading a graph where harness already encoded candidate-evidence matches; ties/relations currently constructed by harness |
| Acquire / revise / abstain (`acquire_revise_abstain`) | `binding139`, `binding140`, `consequence141`, `progressive142`, `progressive143`, `epistemic012r6`, `grounded_engine` | concurrent hypotheses retained non-exclusively; narrowing, confirmation, contradiction retraction and no-commitment / abstention validated on progressive streams; fail-closed negative binding cases pass | these are pipeline-level behaviours; native core ownership of hypothesis generation/revision is not yet demonstrated; general abstention at language inference remains limited |
| Persistent memory / cold reload (`persistent_memory`) | `episodic_memory`, `grounded_engine`, `semantic_addressing`, `binding139`, `binding140`, `progressive142`, `progressive143` | 010 Record/Journal/Index content-addressed memory; 078 scoped recall/journal; 079 AddressIndex; isolated lexical/progressive JSON journals persist across cold reload | journals in recent language line are harness JSON files, not unified with native 010/078 memory or native retrieval; no autonomous memory-writing policy yet |

## Component inventory

| ID | Category | Path | Present | Markers OK | SHA-256 | Role |
|---|---|---|---:|---:|---|---|
| `direct_frozen_model` | language_model | `NEXUS-136R4/model136.py` | True | True | `bd129bf35949ef41` | frozen direct-frozen concept-grounded model (Factor136 pooling override) |
| `model_base` | language_model | `NEXUS-136R3/model136.py` | True | True | `02aca0cb54c24993` | concept memory, lexical association, action/item/attribute heads, copy pointers, top_candidates |
| `training_helpers` | language_model | `NEXUS-136/train136.py` | True | True | `7fa5adf981f05b30` | restore, select_objective, _native_evaluate helpers |
| `corpus_definitions` | language_model | `NEXUS-136R1/corpus136.py` | True | True | `0cfb01b643e8c9b6` | frozen concept/surface lexicons and held-out pair definitions |
| `binding139` | binding_and_memory | `NEXUS-139/binding139.py` | True | True | `0b5b657c50cafc6b` | contextual lexical binding, transitive alias resolution, persistent journal |
| `binding140` | binding_and_memory | `NEXUS-140/binding140.py` | True | True | `42e49e286afb7b1e` | means-anchored definition extraction, multi-definition, conflict/fail-closed binding |
| `dynamic_entity_binding` | binding_and_memory | `NEXUS-118R1/run.py` | True | True | `173d7cbcd0cac1bc` | dynamic entity binding with OOV predicate preservation (hybrid structural parse) |
| `semantic_addressing` | binding_and_memory | `NEXUS-079/address.py` | True | True | `0e80a412e6ab79d8` | frozen associative cue addressing over 010/078 memory; associative_recall/authorize/resolve/apply |
| `episodic_memory` | binding_and_memory | `nexus010.py` | True | True | `99b4b64c12d5778a` | versioned content-addressed episodic memory: Record, Journal, Index, rank/choose/hybrid |
| `grounded_engine` | binding_and_memory | `NEXUS-078/native.py` | True | True | `b0c00077f84fee7a` | frozen acquisition Engine: acquire/apply/recall/investigate/trial, scoped journal, abstention |
| `progressive142` | binding_and_memory | `NEXUS-142/progressive142.py` | True | True | `911ce72640172228` | progressive cumulative evidence reconcile/retract; HRL-planned operation arm |
| `progressive143` | binding_and_memory | `NEXUS-143/induce143.py` | True | True | `342e6334a07cb769` | role-aware progressive differentiation, journal entries, query consensus |
| `consequence141` | binding_and_memory | `NEXUS-141/induce141.py` | True | True | `9443f01e8e4c0b64` | consequence-based action-effect induction and journal schema |
| `cartography_b` | cartography | `NEXUS-083R2-B/cartography.py` | True | True | `2e6b69c068bd220c` | native paired displacement/rectangle geometry and context geometry diagnostics |
| `geometry019` | cartography | `nexus019r1.py` | True | True | `556c007ea5ae65b7` | geometry module used by cartography rectangle/behavior encoding |
| `hrl_composer` | hrl_planning | `nexus021r1.py` | True | True | `551d77208c0f7b04` | contract catalog graph and Composer.paths/rollout planning over cognitive operations |
| `frontier_selector` | hrl_planning | `NEXUS-126/frontier126.py` | True | True | `1b60320fe04f17d8` | FrontierEvidenceSelector wrapping frozen FrozenFrontierEngine; no Python fallback |
| `local_relational128` | hrl_planning | `NEXUS-128/relational128.py` | True | True | `8386461331cf8b7b` | LocalRelationalSelector: candidate-local anchors/goals/relations over frozen HRL Frontier |
| `frontier_core` | hrl_planning | `nexus039_frontier_core.py` | True | True | `895ef8dbf611653c` | frozen FrozenFrontierEngine (R7/R006 reachability) and SYMS |
| `selector128r1` | hrl_planning | `NEXUS-128R1/selector128r1.py` | True | True | `34b62f226dbfe6ff` | alternative selection readout mapping progressive evidence to candidate-local HRL graph |
| `synthesis120` | competency_acquisition | `NEXUS-120/synth120.py` | True | True | `1db8703a6abf804c` | bounded typed synthesis + whole-root procedure library over native 015G VM |
| `library122` | competency_acquisition | `NEXUS-122/run.py` | True | True | `f83ea34abbafb8f4` | 16-task whole-root procedure-library acquisition-order experiment |
| `deferred123` | competency_acquisition | `NEXUS-123/run.py` | True | True | `53802360bf71d52e` | deferred competency acquisition/recovery sweeps using accumulated library |
| `discovery124` | competency_acquisition | `NEXUS-124/run.py` | True | True | `e13d2e18512e5f39` | evidence-grounded intermediate competency discovery (utility/ablation/transfer/abstain) |
| `utility125` | competency_acquisition | `NEXUS-125/frontier125.py` | True | True | `aef3fe3413653499` | competency utility selection via frozen HRL Frontier reachability |
| `relational127` | competency_acquisition | `NEXUS-127/relational127.py` | True | True | `ea9e21f6fbe0d0c7` | multi-hop relational compression utility over frozen HRL Frontier |
| `formal_vm_g` | native_vm_epistemic | `nexus015g.py` | True | True | `d1648daa6f7d62cb` | native formal VM execution and verification |
| `formal_vm_ir3` | native_vm_epistemic | `nexus015ir3.py` | True | True | `caea91d717c06e4e` | native formal IR/VM execution and verification foundation |
| `epistemic012r6` | native_vm_epistemic | `nexus012r6.py` | True | True | `a2c3efe9226270b8` | epistemic allowed/consensus/choose and abstention primitives |
| `reconsideration076` | native_vm_epistemic | `nexus076r2.py` | True | True | `a9a8b653e768c30f` | frozen reconsideration/verification/rollback helpers |
| `academy076e1` | native_vm_epistemic | `nexus076_e1.py` | True | True | `461fcb23874777a6` | Academy contextual observation interface preserved by NEXUS-078 |
| `hrl_access090r1` | native_vm_epistemic | `NEXUS-090R1/access090r1.py` | True | True | `930427d5834c5f8a` | HRL/Frontier evidence access, revisable linguistic hypotheses, 11 access regressions source |
| `native_access_gates` | native_vm_epistemic | `NEXUS-090R1/gates090r1.py` | True | True | `9f1c738dbb354260` | eleven permanent native access regressions with linguistic-boundary faults only |
| `runtime090r3` | native_vm_epistemic | `NEXUS-090R3/runtime090r3.py` | True | True | `142fb6d5dc77719d` | compositional lexical evidence and transactional Frontier verification |
| `streams142` | evidence_streams | `NEXUS-142R2/probes142.py` | True | True | `6fc1c105a33451b6` | progressive action streams: maves/vorns/zaps + action query probes |
| `streams143` | evidence_streams | `NEXUS-143R1/probes143.py` | True | True | `6e36f880890440f2` | role-aware progressive streams: zorb/quill/blims + attr/item query probes |
| `probes140` | evidence_streams | `NEXUS-140/probes140.py` | True | True | `66f476c96b0f560d` | noisy/multi-definition binding and fail-closed negative probes |
| `report_136r4` | evidence_reports | `NEXUS-136R4/runs/concept-acquisition-v1/REPORT.md` | True | True | `9c87352d734cb4d3` | concept-grounded reference results (saturated exam; direct-frozen arms) |
| `report_142r2` | evidence_reports | `NEXUS-142R2/runs/progressive-v1/REPORT.md` | True | True | `43da06d176923235` | progressive cumulative evidence + external vs HRL-planned attribution results |
| `report_143r1` | evidence_reports | `NEXUS-143R1/runs/roles-v1/REPORT.md` | True | True | `4aa2730236125549` | role-aware progressive differentiation results |
| `report_128r3` | evidence_reports | `NEXUS-128R3/runs/hrl-selection-v1/REPORT.md` | True | True | `bcdee1f57eecb51c` | revision of 128: HRL Frontier selection reproduces external baseline on 20 stages |
| `report_117r2` | evidence_reports | `NEXUS-117R2/runs/hierarchy-v1/REPORT.md` | True | True | `04384dbe14d3574d` | separate open training-method/curriculum result (not this line) |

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

