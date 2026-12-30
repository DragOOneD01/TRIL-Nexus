"""NEXUS-144A read-only inventory and design-input generator.

No model inference, no training, no network, no checkpoint modification.
Scans existing reusable mechanisms relevant to autonomous hypothesis
generation, verifies interface markers and 16 NEXUS-136R4 checkpoint sidecars,
and writes JSON/Markdown inventory plus an explicit flow map of capabilities
and gaps.
"""

import hashlib
import json
from pathlib import Path


VERSION = 'NEXUS-144A'


COMPONENTS = (
    # Concept-grounded language model and corpus definitions
    dict(id='direct_frozen_model', category='language_model',
         path='NEXUS-136R4/model136.py',
         role='frozen direct-frozen concept-grounded model (Factor136 pooling override)',
         markers=('class Factor136', 'def _pool')),
    dict(id='model_base', category='language_model',
         path='NEXUS-136R3/model136.py',
         role='concept memory, lexical association, action/item/attribute heads, copy pointers, top_candidates',
         markers=('class ConceptMemory', 'class Factor136', 'def tokenize',
                  'def top_candidates', 'def candidate_features')),
    dict(id='training_helpers', category='language_model',
         path='NEXUS-136/train136.py',
         role='restore, select_objective, _native_evaluate helpers',
         markers=('def restore', 'def select_objective', 'def _native_evaluate')),
    dict(id='corpus_definitions', category='language_model',
         path='NEXUS-136R1/corpus136.py',
         role='frozen concept/surface lexicons and held-out pair definitions',
         markers=('OBJECTS =', 'ATTRIBUTES =', 'ACTIONS =', 'HELD_OUT_PAIRS =')),
    # Binding / lexical addressing / associative memory
    dict(id='binding139', category='binding_and_memory',
         path='NEXUS-139/binding139.py',
         role='contextual lexical binding, transitive alias resolution, persistent journal',
         markers=('def acquire_binding', 'def resolve_alias', 'def expand_text')),
    dict(id='binding140', category='binding_and_memory',
         path='NEXUS-140/binding140.py',
         role='means-anchored definition extraction, multi-definition, conflict/fail-closed binding',
         markers=('def acquire_binding', 'def _definition_entries',
                  'conflict', 'ambiguous')),
    dict(id='dynamic_entity_binding', category='binding_and_memory',
         path='NEXUS-118R1/run.py',
         role='dynamic entity binding with OOV predicate preservation (hybrid structural parse)',
         markers=()),
    dict(id='semantic_addressing', category='binding_and_memory',
         path='NEXUS-079/address.py',
         role='frozen associative cue addressing over 010/078 memory; associative_recall/authorize/resolve/apply',
         markers=('class AddressIndex', 'def retrieve', 'def authorized',
                  'associative_recall')),
    dict(id='episodic_memory', category='binding_and_memory',
         path='nexus010.py',
         role='versioned content-addressed episodic memory: Record, Journal, Index, rank/choose/hybrid',
         markers=('class Record', 'class Journal', 'class Index',
                  'def rank', 'def choose', 'def hybrid')),
    dict(id='grounded_engine', category='binding_and_memory',
         path='NEXUS-078/native.py',
         role='frozen acquisition Engine: acquire/apply/recall/investigate/trial, scoped journal, abstention',
         markers=('class Engine', 'def acquire', 'def apply', 'def recall',
                  'def investigate', 'def trial')),
    dict(id='progressive142', category='binding_and_memory',
         path='NEXUS-142/progressive142.py',
         role='progressive cumulative evidence reconcile/retract; HRL-planned operation arm',
         markers=('def reconcile_probes', 'def run_external_stage',
                  'def run_hrl_planned_stage')),
    dict(id='progressive143', category='binding_and_memory',
         path='NEXUS-143/induce143.py',
         role='role-aware progressive differentiation, journal entries, query consensus',
         markers=('def induce_stage', 'def journal_entry',
                  'def evaluate_query_probes')),
    dict(id='consequence141', category='binding_and_memory',
         path='NEXUS-141/induce141.py',
         role='consequence-based action-effect induction and journal schema',
         markers=('KNOWN_ACTION_SURFACES', 'def induce_action',
                  'def journal_entry')),
    # Neural Cartography / geometry
    dict(id='cartography_b', category='cartography',
         path='NEXUS-083R2-B/cartography.py',
         role='native paired displacement/rectangle geometry and context geometry diagnostics',
         markers=('def compare_delta', 'def rectangle_geometry',
                  'def displacements', 'def context_geometry')),
    dict(id='geometry019', category='cartography',
         path='nexus019r1.py',
         role='geometry module used by cartography rectangle/behavior encoding',
         markers=()),
    # HRL / Frontier / planning
    dict(id='hrl_composer', category='hrl_planning',
         path='nexus021r1.py',
         role='contract catalog graph and Composer.paths/rollout planning over cognitive operations',
         markers=('def graph', 'class Composer', 'def paths')),
    dict(id='frontier_selector', category='hrl_planning',
         path='NEXUS-126/frontier126.py',
         role='FrontierEvidenceSelector wrapping frozen FrozenFrontierEngine; no Python fallback',
         markers=('class FrontierEvidenceSelector', 'FrozenFrontierEngine',
                  'def evaluate')),
    dict(id='local_relational128', category='hrl_planning',
         path='NEXUS-128/relational128.py',
         role='LocalRelationalSelector: candidate-local anchors/goals/relations over frozen HRL Frontier',
         markers=('class LocalRelationalSelector', 'def build_local_graph',
                  'def evaluate_candidate', 'def select')),
    dict(id='frontier_core', category='hrl_planning',
         path='nexus039_frontier_core.py',
         role='frozen FrozenFrontierEngine (R7/R006 reachability) and SYMS',
         markers=('class FrozenFrontierEngine',)),
    dict(id='selector128r1', category='hrl_planning',
         path='NEXUS-128R1/selector128r1.py',
         role='alternative selection readout mapping progressive evidence to candidate-local HRL graph',
         markers=('def evaluate_hrl_stage',)),
    # Competency acquisition / library learning
    dict(id='synthesis120', category='competency_acquisition',
         path='NEXUS-120/synth120.py',
         role='bounded typed synthesis + whole-root procedure library over native 015G VM',
         markers=('def base_memory', 'def _eval_expr')),
    dict(id='library122', category='competency_acquisition',
         path='NEXUS-122/run.py',
         role='16-task whole-root procedure-library acquisition-order experiment',
         markers=()),
    dict(id='deferred123', category='competency_acquisition',
         path='NEXUS-123/run.py',
         role='deferred competency acquisition/recovery sweeps using accumulated library',
         markers=()),
    dict(id='discovery124', category='competency_acquisition',
         path='NEXUS-124/run.py',
         role='evidence-grounded intermediate competency discovery (utility/ablation/transfer/abstain)',
         markers=()),
    dict(id='utility125', category='competency_acquisition',
         path='NEXUS-125/frontier125.py',
         role='competency utility selection via frozen HRL Frontier reachability',
         markers=()),
    dict(id='relational127', category='competency_acquisition',
         path='NEXUS-127/relational127.py',
         role='multi-hop relational compression utility over frozen HRL Frontier',
         markers=()),
    # Native VM / epistemic / recovery
    dict(id='formal_vm_g', category='native_vm_epistemic',
         path='nexus015g.py',
         role='native formal VM execution and verification',
         markers=('class VM',)),
    dict(id='formal_vm_ir3', category='native_vm_epistemic',
         path='nexus015ir3.py',
         role='native formal IR/VM execution and verification foundation',
         markers=()),
    dict(id='epistemic012r6', category='native_vm_epistemic',
         path='nexus012r6.py',
         role='epistemic allowed/consensus/choose and abstention primitives',
         markers=('def allowed', 'def consensus', 'def choose', 'ABSTAIN')),
    dict(id='reconsideration076', category='native_vm_epistemic',
         path='nexus076r2.py',
         role='frozen reconsideration/verification/rollback helpers',
         markers=()),
    dict(id='academy076e1', category='native_vm_epistemic',
         path='nexus076_e1.py',
         role='Academy contextual observation interface preserved by NEXUS-078',
         markers=()),
    dict(id='hrl_access090r1', category='native_vm_epistemic',
         path='NEXUS-090R1/access090r1.py',
         role='HRL/Frontier evidence access, revisable linguistic hypotheses, 11 access regressions source',
         markers=('def request_access', 'def snapshot', 'def run_plan')),
    dict(id='native_access_gates', category='native_vm_epistemic',
         path='NEXUS-090R1/gates090r1.py',
         role='eleven permanent native access regressions with linguistic-boundary faults only',
         markers=('def run(', "gate('unique_incorrect'")),
    dict(id='runtime090r3', category='native_vm_epistemic',
         path='NEXUS-090R3/runtime090r3.py',
         role='compositional lexical evidence and transactional Frontier verification',
         markers=('class Runtime', 'def adjudicate')),
    # Evidence streams and recent reports
    dict(id='streams142', category='evidence_streams',
         path='NEXUS-142R2/probes142.py',
         role='progressive action streams: maves/vorns/zaps + action query probes',
         markers=('build_streams', 'build_query_probes')),
    dict(id='streams143', category='evidence_streams',
         path='NEXUS-143R1/probes143.py',
         role='role-aware progressive streams: zorb/quill/blims + attr/item query probes',
         markers=('build_streams', 'build_query_probes')),
    dict(id='probes140', category='evidence_streams',
         path='NEXUS-140/probes140.py',
         role='noisy/multi-definition binding and fail-closed negative probes',
         markers=('build_base_episodes', 'build_negative_episodes')),
    dict(id='report_136r4', category='evidence_reports',
         path='NEXUS-136R4/runs/concept-acquisition-v1/REPORT.md',
         role='concept-grounded reference results (saturated exam; direct-frozen arms)',
         markers=()),
    dict(id='report_142r2', category='evidence_reports',
         path='NEXUS-142R2/runs/progressive-v1/REPORT.md',
         role='progressive cumulative evidence + external vs HRL-planned attribution results',
         markers=()),
    dict(id='report_143r1', category='evidence_reports',
         path='NEXUS-143R1/runs/roles-v1/REPORT.md',
         role='role-aware progressive differentiation results',
         markers=()),
    dict(id='report_128r3', category='evidence_reports',
         path='NEXUS-128R3/runs/hrl-selection-v1/REPORT.md',
         role='revision of 128: HRL Frontier selection reproduces external baseline on 20 stages',
         markers=()),
    dict(id='report_117r2', category='evidence_reports',
         path='NEXUS-117R2/runs/hierarchy-v1/REPORT.md',
         role='separate open training-method/curriculum result (not this line)',
         markers=()),
)


FLOW_MAP = (
    dict(
        stage='unknown_observation',
        label='Unknown observation / language input',
        existing=('direct_frozen_model', 'model_base', 'training_helpers',
                  'corpus_definitions', 'streams142', 'streams143',
                  'grounded_engine'),
        current_capability=('frozen direct-frozen model parses substituted '
                            'queries/action utterances and produces candidate '
                            'objectives; progressive streams provide '
                            'structured observations'),
        gap=('no integrated extraction from unconstrained natural conversation; '
             'current observations are structured worlds + utterances + '
             'observed answers/finals'),
    ),
    dict(
        stage='retrieve_concepts',
        label='Retrieve relevant concepts / lexical anchors',
        existing=('binding139', 'binding140', 'dynamic_entity_binding',
                  'semantic_addressing', 'episodic_memory',
                  'grounded_engine', 'cartography_b', 'geometry019',
                  'model_base'),
        current_capability=('contextual lexical binding and alias journals; '
                            'associative cue retrieval over 010/078 memory; '
                            'ConceptMemory prototypes; neural cartography '
                            'displacement/geometry diagnostics'),
        gap=('no integrated native retrieval that supplies hypothesis candidates '
             'from an unknown observation; current hypothesis spaces are '
             'predefined role surface lexicons enumerated by external Python'),
    ),
    dict(
        stage='generate_hypotheses',
        label='Generate hypotheses via HRL / existing competency mechanisms',
        existing=('hrl_composer', 'frontier_selector', 'local_relational128',
                  'frontier_core', 'selector128r1', 'synthesis120',
                  'library122', 'deferred123', 'discovery124', 'utility125',
                  'relational127', 'streams142', 'streams143'),
        current_capability=('frozen HRL contract planner schedules capability '
                            'operations; NEXUS-125-128 select candidate '
                            'procedures through HRL Frontier reachability; '
                            'NEXUS-128R3 reproduces external selection on 20 '
                            'progressive stages; NEXUS-120-124 synthesize and '
                            'discover intermediate procedures in bounded VM'),
        gap=('hypothesis generation/enumeration in NEXUS-139-143 remains external '
             'Python harness code; graph relations in NEXUS-128R3 are built by '
             'harness from candidate/observation match evidence; no native '
             'hypothesis generator yet'),
    ),
    dict(
        stage='plan_verification',
        label='Plan verification',
        existing=('hrl_composer', 'hrl_access090r1', 'grounded_engine',
                  'formal_vm_g', 'runtime090r3'),
        current_capability=('NEXUS-078 acquisitions use HRL catalog over '
                            'recall/predict/investigate/trial/commit; NEXUS-090R1 '
                            'request_access builds evidence-access contracts; '
                            'NEXUS-142R2 HRL-planned arm schedules probe -> '
                            'reconcile -> finalize'),
        gap=('no automatic native verification-plan generator for semantic '
             'hypotheses drawn from arbitrary retrieval results; current stage '
             'plans are fixed by experiment harness'),
    ),
    dict(
        stage='native_execute',
        label='Native execution / verification',
        existing=('formal_vm_g', 'formal_vm_ir3', 'grounded_engine',
                  'epistemic012r6', 'reconsideration076',
                  'native_access_gates', 'runtime090r3'),
        current_capability=('native VM executes inventory transitions and '
                            'verifies candidate objectives; 11 access '
                            'regressions, retention and core.unchanged() pass'),
        gap=('execution works on structured objectives; converting an unknown '
             'observation into a complete objective still depends on external '
             'hypothesis construction in the recent line'),
    ),
    dict(
        stage='select_via_hrl_frontier',
        label='Select/reconcile via HRL Frontier',
        existing=('frontier_core', 'frontier_selector', 'local_relational128',
                  'selector128r1', 'hrl_composer'),
        current_capability=('frozen FrozenFrontierEngine R7/R006 predicts '
                            'reachability; NEXUS-128R3 shows candidate-local '
                            'graph selection matches external all-match on all '
                            '20 progressive stages with 290 Frontier calls and '
                            'zero new parameters/weights'),
        gap=('reproduction != superiority; causal audit needed to test whether '
             'HRL discovers relations versus reading a graph where harness '
             'already encoded candidate-evidence matches; ties/relations '
             'currently constructed by harness'),
    ),
    dict(
        stage='acquire_revise_abstain',
        label='Acquire / revise / abstain',
        existing=('binding139', 'binding140', 'consequence141',
                  'progressive142', 'progressive143',
                  'epistemic012r6', 'grounded_engine'),
        current_capability=('concurrent hypotheses retained non-exclusively; '
                            'narrowing, confirmation, contradiction retraction '
                            'and no-commitment / abstention validated on '
                            'progressive streams; fail-closed negative binding '
                            'cases pass'),
        gap=('these are pipeline-level behaviours; native core ownership of '
             'hypothesis generation/revision is not yet demonstrated; general '
             'abstention at language inference remains limited'),
    ),
    dict(
        stage='persistent_memory',
        label='Persistent memory / cold reload',
        existing=('episodic_memory', 'grounded_engine', 'semantic_addressing',
                  'binding139', 'binding140', 'progressive142',
                  'progressive143'),
        current_capability=('010 Record/Journal/Index content-addressed memory; '
                            '078 scoped recall/journal; 079 AddressIndex; '
                            'isolated lexical/progressive JSON journals persist '
                            'across cold reload'),
        gap=('journals in recent language line are harness JSON files, not '
             'unified with native 010/078 memory or native retrieval; no '
             'autonomous memory-writing policy yet'),
    ),
)


def sha_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def check_checkpoints(root, fit_dir):
    arms = ('concept_first-frozen', 'concept_first-trainable',
            'direct-frozen', 'direct-trainable')
    steps = (256, 512, 1024, 2048)
    rows = []
    for arm in arms:
        for step in steps:
            path = (fit_dir / 'arms' / arm / f'step-{step:04d}.pt').resolve()
            sidecar = path.with_suffix('.sha256')
            exists = path.is_file()
            digest = sha_file(path) if exists else None
            receipt = (sidecar.read_text(encoding='ascii').strip()
                       if sidecar.is_file() else None)
            rows.append(dict(arm=arm, step=step, path=str(path),
                             exists=exists, sha256=digest,
                             unchanged=bool(exists and digest == receipt)))
    return rows


def build_inventory(root, fit_dir):
    root = Path(root).resolve()
    fit_dir = Path(fit_dir).resolve()
    components = []
    for item in COMPONENTS:
        path = root / item['path']
        exists = path.is_file()
        digest = sha_file(path) if exists else None
        found = {}
        if exists:
            text = path.read_text(encoding='utf-8', errors='ignore')
            for marker in item['markers']:
                found[marker] = marker in text
        components.append(dict(
            id=item['id'], category=item['category'], path=item['path'],
            role=item['role'], exists=exists, sha256=digest,
            markers=found,
            markers_ok=all(found.values()) if found else True))
    checkpoints = check_checkpoints(root, fit_dir)
    by_id = {item['id']: item for item in components}
    flow = []
    requested_ids = set()
    for stage in FLOW_MAP:
        ids = [name for name in stage['existing'] if name in by_id]
        requested_ids.update(ids)
        flow.append(dict(
            stage=stage['stage'], label=stage['label'],
            existing_ids=ids, existing_paths=[by_id[name]['path'] for name in ids],
            current_capability=stage['current_capability'],
            gap=stage['gap']))
    return dict(
        version=VERSION,
        mode='read-only inventory + design input; no inference/training/network',
        root=str(root),
        fit_dir=str(fit_dir),
        components=components,
        flow_map=flow,
        checkpoints=checkpoints,
        all_components_present=all(item['exists'] for item in components),
        all_markers_ok=all(item['markers_ok'] for item in components),
        all_checkpoints_unchanged=all(item['unchanged'] for item in checkpoints),
        component_count=len(components),
    )


def write_inventory_markdown(path, inventory):
    lines = [
        '# NEXUS-144A — read-only inventory for autonomous hypothesis generation',
        '',
        f"- Version: `{VERSION}`",
        f"- Mode: {inventory['mode']}",
        f"- All components present: `{inventory['all_components_present']}`",
        f"- All interface markers found: `{inventory['all_markers_ok']}`",
        f"- All 16 NEXUS-136R4 checkpoint sidecars unchanged: `{inventory['all_checkpoints_unchanged']}`",
        f"- Component count: `{inventory['component_count']}`",
        '',
        '## Cognitive flow mapping (existing mechanisms vs gaps)',
        '',
        '| Stage | Existing components | Current capability | Gap |',
        '|---|---|---|---|',
    ]
    for row in inventory['flow_map']:
        lines.append(
            f"| {row['label']} (`{row['stage']}`) | "
            f"{', '.join('`' + name + '`' for name in row['existing_ids'])} | "
            f"{row['current_capability']} | {row['gap']} |")
    lines += ['', '## Component inventory', '',
              '| ID | Category | Path | Present | Markers OK | SHA-256 | Role |',
              '|---|---|---|---:|---:|---|---|']
    for item in inventory['components']:
        digest = (item['sha256'] or 'n/a')[:16]
        lines.append(
            f"| `{item['id']}` | {item['category']} | `{item['path']}` | "
            f"{item['exists']} | {item['markers_ok']} | `{digest}` | "
            f"{item['role']} |")
    lines += ['', '## NEXUS-136R4 checkpoints', '',
              '| Arm | Step | Unchanged | SHA-256 |', '|---|---:|---:|---|']
    for row in inventory['checkpoints']:
        digest = (row['sha256'] or 'n/a')[:16]
        lines.append(
            f"| {row['arm']} | {row['step']} | {row['unchanged']} | `{digest}` |")
    lines.append('')
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        stream.write('\n'.join(lines) + '\n')
